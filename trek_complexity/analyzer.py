# analyzer.py (основной файл — сокращённая версия)
# -*- coding: utf-8 -*-
"""
Основной анализатор сложности пешеходных маршрутов
РЕФАКТОРИНГ: разбит на модули
"""

import warnings
warnings.filterwarnings('ignore')

import gpxpy
import requests
import numpy as np
import pandas as pd
import geopandas as gpd
from shapely.geometry import LineString, Point
from typing import List, Optional, Dict
import time

from .constants import *
from .models import RouteScore, CalculationResults, LPCalculationResult, PPCalculationResult, ObstacleDetail
from .logger import Logger
from .strategies import *
from .categorizer import TrackSegmentCategorizer
from .report_generator import ReportGenerator
from .utils import *


class HikingComplexityAnalyzer:
    """Анализатор сложности пешеходных маршрутов по Методике 2023"""

    def __init__(self, gpx_path: str, region_code: int = 27,
                 autonomy_level: int = 1,
                 osm_buffer_km: float = 10.0,
                 zachet_radius_km: float = 0.3,
                 display_radius_km: float = 1.0):

        self.gpx_path = gpx_path
        self.region_code = region_code
        self.autonomy_level = autonomy_level
        self.osm_buffer_km = osm_buffer_km
        self.zachet_radius_km = zachet_radius_km
        self.display_radius_km = display_radius_km

        # Данные трека
        self.track_points: List[Dict] = []
        self.track_line: LineString = None

        # OSM данные
        self.terrain_gdf: Dict[str, gpd.GeoDataFrame] = {}
        self.passes_gdf: Optional[gpd.GeoDataFrame] = None
        self.peaks_gdf: Optional[gpd.GeoDataFrame] = None
        self.canyons_gdf: Optional[gpd.GeoDataFrame] = None
        self.rivers_gdf: Optional[gpd.GeoDataFrame] = None
        self.ridges_gdf: Optional[gpd.GeoDataFrame] = None

        # Зачтённые ЛП
        self.visited_passes = pd.DataFrame()
        self.visited_peaks = pd.DataFrame()
        self.visited_canyons = pd.DataFrame()
        self.visited_crossings = pd.DataFrame()

        # Близкие, но не зачтённые
        self.nearby_passes = pd.DataFrame()
        self.nearby_peaks = pd.DataFrame()
        self.nearby_canyons = pd.DataFrame()

        # Все найденные (для "показать все")
        self.all_passes = pd.DataFrame()
        self.all_peaks = pd.DataFrame()
        self.all_canyons = pd.DataFrame()

        # Сегменты и результаты
        self.categorized_segments = []
        self.scores: RouteScore = None

        # Стратегии
        self.strategies = {
            'pass': PassStrategy(),
            'peak': PeakStrategy(),
            'crossing': CrossingStrategy(),
            'traverse': TraverseStrategy(),
            'canyon': CanyonStrategy(),
        }

        self.report_generator = ReportGenerator()

    def load_gpx(self):
        """Загрузка GPX трека"""
        with open(self.gpx_path, "r", encoding="utf-8") as f:
            gpx = gpxpy.parse(f)

        points = []
        for track in gpx.tracks:
            for segment in track.segments:
                for point in segment.points:
                    points.append({
                        'lat': point.latitude,
                        'lon': point.longitude,
                        'ele': point.elevation or 0.0
                    })

        if not points:
            raise ValueError("GPX пустой или не содержит точек")

        self.track_points = points
        coords = [(p['lon'], p['lat']) for p in points]
        self.track_line = LineString(coords)

        total_dist = calculate_total_distance(points)
        ascent, descent = calculate_elevation_gain(points)
        print(f"✓ GPX загружен: {len(points)} точек, {total_dist:.1f} км, +{ascent:.0f}/-{descent:.0f} м")

    def load_osm(self):
        """Загрузка данных из OSM"""
        if self.track_line is None:
            raise ValueError("Сначала загрузите GPX")

        bbox = bbox_buffer(self.track_line, self.osm_buffer_km)
        
        # Запрос для ЛП
        lp_query = f"""
[out:json][timeout:300][bbox:{bbox}];
(
  node["mountain_pass"="yes"];
  node["natural"="saddle"];
  node["natural"="peak"];
  way["natural"="canyon"];
  way["waterway"="canyon"];
  way["waterway"~"river|stream"];
  way["natural"~"ridge|arete"];
);
out geom;
"""
        
        # Запрос для terrain (ПП)
        terrain_query = f"""
[out:json][timeout:300][bbox:{bbox}];
(
  way["landuse"="forest"];
  way["natural"="wood"];
  way["natural"="scrub"];
  way["natural"="wetland"];
  way["natural"="scree"];
  way["natural"="sand"];
  way["natural"="glacier"];
  way["natural"="bare_rock"];
  relation["landuse"="forest"];
  relation["natural"="wood"];
  relation["natural"="wetland"];
);
out geom;
"""

        print(f"\n📡 Загрузка OSM (буфер {self.osm_buffer_km} км)...")
        
        # Загружаем ЛП
        lp_data = self._fetch_overpass(lp_query)
        self._process_lp_osm(lp_data)
        
        # Загружаем terrain
        terrain_data = self._fetch_overpass(terrain_query)
        self._process_terrain_osm(terrain_data)

    def _fetch_overpass(self, query: str) -> dict:
        """Запрос к Overpass API"""
        SERVERS = [
            "https://overpass.private.coffee/api/interpreter",
            "https://maps.mail.ru/osm/tools/overpass/api/interpreter",
            "https://overpass.kumi.systems/api/interpreter",
        ]

        for i, url in enumerate(SERVERS, 1):
            try:
                print(f"  Попытка {i}: {url.split('/')[2]}")
                r = requests.post(url, data={"data": query}, timeout=300)
                r.raise_for_status()
                data = r.json()
                print(f"  ✓ Получено {len(data.get('elements', []))} объектов")
                return data
            except Exception as e:
                print(f"  ✗ Ошибка: {e}")
                if i == len(SERVERS):
                    raise
                time.sleep(2)

    def _process_lp_osm(self, osm_data: dict):
        """Обработка ЛП из OSM"""
        passes, peaks, canyons, rivers, ridges = [], [], [], [], []

        for el in osm_data.get('elements', []):
            tags = el.get('tags', {})
            name = tags.get('name', 'Без имени')
            ele = self._safe_float(tags.get('ele'))

            if el['type'] == 'node' and 'lon' in el and 'lat' in el:
                point = Point(el['lon'], el['lat'])

                if tags.get('mountain_pass') == 'yes' or tags.get('natural') == 'saddle':
                    passes.append({
                        'name': name, 'ele': ele,
                        'category': tags.get('category', 'н/к'),
                        'geometry': point
                    })
                elif tags.get('natural') == 'peak':
                    peaks.append({
                        'name': name, 'ele': ele,
                        'category': tags.get('category', 'н/к'),
                        'geometry': point
                    })

            elif el['type'] == 'way' and 'geometry' in el:
                coords = [(p['lon'], p['lat']) for p in el['geometry'] if 'lon' in p]
                if len(coords) < 2:
                    continue
                line = LineString(coords)

                if tags.get('natural') == 'canyon' or tags.get('waterway') == 'canyon':
                    canyons.append({'name': name, 'geometry': line})
                elif tags.get('waterway') in ('river', 'stream'):
                    rivers.append({
                        'name': name or 'Река',
                        'width': tags.get('width'),
                        'intermittent': tags.get('intermittent'),
                        'waterway': tags.get('waterway'),
                        'geometry': line
                    })
                elif tags.get('natural') in ('ridge', 'arete'):
                    ridges.append({'name': name or 'Гребень', 'geometry': line})

        # Создаём GeoDataFrame
        self.passes_gdf = gpd.GeoDataFrame(passes, crs="EPSG:4326") if passes else gpd.GeoDataFrame()
        self.peaks_gdf = gpd.GeoDataFrame(peaks, crs="EPSG:4326") if peaks else gpd.GeoDataFrame()
        self.canyons_gdf = gpd.GeoDataFrame(canyons, crs="EPSG:4326") if canyons else gpd.GeoDataFrame()
        self.rivers_gdf = gpd.GeoDataFrame(rivers, crs="EPSG:4326") if rivers else gpd.GeoDataFrame()
        self.ridges_gdf = gpd.GeoDataFrame(ridges, crs="EPSG:4326") if ridges else gpd.GeoDataFrame()

        print(f"  ЛП: перевалы={len(passes)}, вершины={len(peaks)}, каньоны={len(canyons)}, "
              f"реки={len(rivers)}, гребни={len(ridges)}")

    def _process_terrain_osm(self, osm_data: dict):
        """Обработка terrain для ПП"""
        terrain_collections = {t: [] for t in TERRAIN_MAPPING.keys()}

        for el in osm_data.get('elements', []):
            tags = el.get('tags', {})
            
            if el['type'] != 'way' or 'geometry' not in el:
                continue

            coords = [(p['lon'], p['lat']) for p in el['geometry'] if 'lon' in p]
            if len(coords) < 3:
                continue

            # Замыкаем полигон
            if coords[0] != coords[-1]:
                coords.append(coords[0])

            try:
                from shapely.geometry import Polygon
                poly = Polygon(coords)
                if not poly.is_valid:
                    poly = poly.buffer(0)
            except:
                continue

            # Определяем тип terrain
            terrain_type = self._classify_terrain(tags)
            if terrain_type and terrain_type in terrain_collections:
                terrain_collections[terrain_type].append({
                    'geometry': poly,
                    'name': tags.get('name', terrain_type)
                })

        # Создаём GeoDataFrame для каждого типа
        for terrain_type, features in terrain_collections.items():
            if features:
                self.terrain_gdf[terrain_type] = gpd.GeoDataFrame(features, crs="EPSG:4326")

        total_terrain = sum(len(v) for v in self.terrain_gdf.values())
        print(f"  Terrain: {total_terrain} полигонов ({len(self.terrain_gdf)} типов)")

    def _classify_terrain(self, tags: dict) -> Optional[str]:
        """Классификация terrain по тегам OSM"""
        landuse = tags.get('landuse')
        natural = tags.get('natural')
        wetland = tags.get('wetland')

        if landuse == 'forest' or natural == 'wood':
            leaf_type = tags.get('leaf_type')
            if leaf_type == 'broadleaved':
                return 'forest_light'
            return 'forest_medium'

        if natural == 'scrub':
            scrub_type = tags.get('scrub')
            if scrub_type == 'dwarf_pine':
                return 'forest_hard'
            return 'scrub'

        if natural == 'wetland':
            if wetland == 'marsh':
                return 'wetland_easy'
            elif wetland == 'bog':
                return 'wetland_medium'
            elif wetland == 'swamp':
                return 'wetland_hard'
            return 'wetland_easy'

        if natural == 'scree':
            return 'scree_small'
        if natural == 'bare_rock':
            return 'scree_large'
        if natural == 'sand':
            return 'sand'
        if natural == 'glacier':
            return 'glacier'

        return None

    def _safe_float(self, value, default=None):
        if value is None:
            return default
        try:
            return float(str(value).strip())
        except:
            return default

    def check_obstacles(self):
        """Проверка всех ЛП"""
        print("\n🔍 Проверка локальных препятствий...")

        # Точечные ЛП (перевалы, вершины)
        for obj_type, gdf_attr in [('pass', 'passes_gdf'), ('peak', 'peaks_gdf'), ('canyon', 'canyons_gdf')]:
            gdf = getattr(self, gdf_attr, None)
            if gdf is not None and not gdf.empty:
                visited, nearby = find_closest_obstacles(
                    self.track_line, gdf,
                    self.zachet_radius_km, self.display_radius_km
                )
                setattr(self, f"visited_{obj_type}s", visited)
                setattr(self, f"nearby_{obj_type}s", nearby)
                setattr(self, f"all_{obj_type}s", gdf)
                print(f"  {obj_type}: зачтено={len(visited)}, рядом={len(nearby)}")

        # Переправы (пересечения с реками)
        if self.rivers_gdf is not None and not self.rivers_gdf.empty:
            crossings = self._find_river_crossings()
            self.visited_crossings = crossings
            print(f"  crossings: зачтено={len(crossings)}")

        # Категоризация сегментов
        self._categorize_track_segments()

    def _find_river_crossings(self) -> gpd.GeoDataFrame:
        """Поиск пересечений трека с реками"""
        intersections = []

        for _, river in self.rivers_gdf.iterrows():
            if self.track_line.intersects(river.geometry):
                inter = self.track_line.intersection(river.geometry)
                if not inter.is_empty:
                    points = [inter] if inter.geom_type == 'Point' else list(inter.geoms) if hasattr(inter, 'geoms') else []
                    for pt in points:
                        if pt.geom_type == 'Point':
                            intersections.append({
                                'geometry': pt,
                                'name': river.get('name', 'Река'),
                                'width': river.get('width'),
                                'intermittent': river.get('intermittent'),
                                'waterway': river.get('waterway'),
                            })

        return gpd.GeoDataFrame(intersections, crs="EPSG:4326") if intersections else gpd.GeoDataFrame()

    def _categorize_track_segments(self):
        """Категоризация сегментов трека"""
        print("\n📊 Категоризация участков трека...")

        categorizer = TrackSegmentCategorizer(
            track_points=self.track_points,
            terrain_gdf=self.terrain_gdf,
            ridges_gdf=self.ridges_gdf
        )

        self.categorized_segments = categorizer.categorize_segments(
            min_segment_length_m=100,
            include_noncategorized=True,
            detect_traverses=True
        )

        obstacles = [s for s in self.categorized_segments if s.is_obstacle]
        traverses = [s for s in obstacles if s.is_traverse]

        print(f"  Всего сегментов: {len(self.categorized_segments)}")
        print(f"  Препятствий (ЛП): {len(obstacles)}")
        print(f"  Траверсов: {len(traverses)}")

    def calculate_complexity(self) -> CalculationResults:
        """Полный расчёт сложности"""
        if not self.track_line:
            raise ValueError("GPX не загружен")

        L_mar = calculate_total_distance(self.track_points)
        ascent, descent = calculate_elevation_gain(self.track_points)

        # Шаг 1: Предварительная категория
        preliminary_category = self._determine_preliminary_category(L_mar)

        # Шаг 2: ЛП
        lp_results = {}
        LP_b = 0.0

        for obstacle_type, strategy in self.strategies.items():
            obstacles_gdf = self._get_obstacles_for_type(obstacle_type)
            if obstacles_gdf is not None and len(obstacles_gdf) > 0:
                extra = self.track_points if obstacle_type == 'peak' else None
                result = strategy.calculate_balls(obstacles_gdf, preliminary_category, extra)
                lp_results[obstacle_type] = result
                LP_b += result.total_balls

        # Шаг 3-9: Остальные расчёты
        pp_results = self._calculate_pp()

        region_data = TABLE_3_REGIONS.get(self.region_code, {'K_t': 0.5, 'G': 7, 'name': 'Неизвестный'})
        K_t = region_data['K_t']
        G = region_data['G']

        PP_or = pp_results.total_score if pp_results else 0.0
        L = TABLE_1_REQUIREMENTS[preliminary_category]['min_km']
        PP_b = K_t * PP_or * (L_mar / L)

        delta_H_km = ascent / 1000.0
        K_v = 1 + (delta_H_km / 12)

        A = TABLE_4_AUTONOMY[self.autonomy_level]['A']
        R_b = G * K_v * A

        KS_b = LP_b + PP_b + R_b
        final_category = self._determine_category(L_mar, KS_b)

        # Warnings
        warnings = []
        for cat in range(final_category + 1, 7):
            req = TABLE_1_REQUIREMENTS[cat]
            if KS_b >= req['sum_min']:
                warnings.append(f"Баллов достаточно для {cat} к.с., но не хватает километража")

        scores = RouteScore(
            L_mar=L_mar,
            preliminary_category=preliminary_category,
            LP_b=LP_b,
            PP_b=PP_b,
            R_b=R_b,
            KS_b=KS_b,
            category=final_category,
            ascent=ascent,
            descent=descent,
            K_t=K_t,
            G=G,
            K_v=K_v,
            A=A,
            region_name=region_data['name'],
            lp_details=lp_results,
            pp_details=pp_results,
            warnings=warnings
        )

        self.scores = scores

        return CalculationResults(
            route_score=scores,
            visited_passes=self.visited_passes,
            visited_peaks=self.visited_peaks,
            visited_crossings=self.visited_crossings,
            visited_canyons=self.visited_canyons,
            nearby_passes=self.nearby_passes,
            nearby_peaks=self.nearby_peaks,
            nearby_canyons=self.nearby_canyons,
            all_passes=self.all_passes,
            all_peaks=self.all_peaks,
            all_canyons=self.all_canyons,
            lp_results=lp_results,
            pp_results=pp_results,
            total_distance=L_mar,
            elevation_gain=(ascent, descent),
            categorized_segments=self.categorized_segments
        )

    def _get_obstacles_for_type(self, obstacle_type: str) -> Optional[gpd.GeoDataFrame]:
        """Получение препятствий по типу"""
        if obstacle_type == 'traverse':
            traverses = [s for s in self.categorized_segments if s.is_traverse]
            if not traverses:
                return None

            data = []
            for t in traverses:
                coords = [(self.track_points[i]['lon'], self.track_points[i]['lat'])
                         for i in range(t.start_idx, t.end_idx + 1)]
                data.append({
                    'name': f"Траверс ({t.length_m/1000:.1f} км)",
                    'category': t.category,
                    'length_km': t.length_m / 1000,
                    'elevation_change': t.ascent_m,
                    'geometry': LineString(coords)
                })
            return gpd.GeoDataFrame(data, crs="EPSG:4326")

        mapping = {
            'pass': self.visited_passes,
            'peak': self.visited_peaks,
            'canyon': self.visited_canyons,
            'crossing': self.visited_crossings,
        }

        df = mapping.get(obstacle_type)
        if df is None or (hasattr(df, 'empty') and df.empty):
            return None
        
        if not isinstance(df, gpd.GeoDataFrame):
            return gpd.GeoDataFrame(df, crs="EPSG:4326")
        return df

    def _determine_preliminary_category(self, L_mar: float) -> int:
        for cat in range(6, 0, -1):
            if L_mar >= TABLE_1_REQUIREMENTS[cat]['min_km']:
                return cat
        return 1

    def _determine_category(self, L: float, score: float) -> int:
        for cat in range(6, 0, -1):
            req = TABLE_1_REQUIREMENTS[cat]
            if score >= req['sum_min'] and L >= req['min_km']:
                return cat
        return 1

    def _calculate_pp(self) -> PPCalculationResult:
        """Расчёт ПП"""
        if not self.terrain_gdf:
            return PPCalculationResult(0.0, [])

        details = []
        
        for terrain_type, gdf in self.terrain_gdf.items():
            if terrain_type not in TERRAIN_MAPPING:
                continue

            try:
                intersection = self.track_line.intersection(gdf.unary_union)
                if intersection.is_empty:
                    continue

                # Длина в метрах
                track_gdf = gpd.GeoDataFrame(geometry=[self.track_line], crs="EPSG:4326")
                utm_crs = track_gdf.estimate_utm_crs()
                track_utm = track_gdf.to_crs(utm_crs)
                gdf_utm = gdf.to_crs(utm_crs)

                inter_utm = track_utm.geometry[0].intersection(gdf_utm.unary_union)
                length_m = inter_utm.length if hasattr(inter_utm, 'length') else 0

                if length_m > 0:
                    info = TERRAIN_MAPPING[terrain_type]
                    length_km = length_m / 1000
                    score = (length_m / 100) * info['ball_per_100m']

                    details.append(ObstacleDetail(
                        type='terrain',
                        name=info['name'],
                        category=info['category'],
                        length_km=length_km,
                        ball_per_100m=info['ball_per_100m'],
                        score=score,
                        geometry=intersection
                    ))
            except Exception as e:
                print(f"  Ошибка при обработке {terrain_type}: {e}")

        total = sum(d.score for d in details)
        return PPCalculationResult(total, details)

    def generate_report(self, results: CalculationResults) -> str:
        """Генерация отчёта"""
        return self.report_generator.generate_full_report(results)

    def export_report(self, filename: str = "report.txt"):
        """Экспорт отчёта"""
        if not self.scores:
            raise ValueError("Сначала выполните calculate_complexity()")

        results = CalculationResults(
            route_score=self.scores,
            visited_passes=self.visited_passes,
            visited_peaks=self.visited_peaks,
            visited_crossings=self.visited_crossings,
            visited_canyons=self.visited_canyons,
            nearby_passes=self.nearby_passes,
            nearby_peaks=self.nearby_peaks,
            nearby_canyons=self.nearby_canyons,
            all_passes=self.all_passes,
            all_peaks=self.all_peaks,
            all_canyons=self.all_canyons,
            lp_results=self.scores.lp_details,
            pp_results=self.scores.pp_details,
            total_distance=self.scores.L_mar,
            elevation_gain=(self.scores.ascent, self.scores.descent),
            categorized_segments=self.categorized_segments
        )

        report = self.generate_report(results)
        
        with open(filename, 'w', encoding='utf-8') as f:
            f.write(report)
        print(f"✓ Отчёт сохранён: {filename}")
