# analyzer.py
# -*- coding: utf-8 -*-
"""
Основной анализатор сложности пешеходных маршрутов
Часть 1: Загрузка данных и проверка препятствий
"""

import warnings
warnings.filterwarnings('ignore')

import gpxpy
import requests
import numpy as np
import pandas as pd
import geopandas as gpd
from shapely.geometry import LineString, Point, MultiLineString
from typing import List, Optional, Dict, Tuple
import requests
import time
from requests.exceptions import HTTPError, RequestException

from .constants import *
from .models import RouteScore, CalculationResults, LPCalculationResult, PPCalculationResult, ObstacleDetail
from .logger import Logger
from .strategies import *
from .categorizer import TrackSegmentCategorizer
from .utils import *

import numpy as np
from shapely.geometry import LineString, Point
import geopandas as gpd
from typing import List, Dict



class HikingComplexityAnalyzer:
    """Анализатор сложности пешеходных маршрутов по Методике 2023"""

    def __init__(self, gpx_path: str, region_code: int = 27,
                 autonomy_level: int = 1,
                 counted_passes: Optional[List[str]] = None,
                 counted_peaks: Optional[List[str]] = None,
                 counted_crossings: Optional[List[str]] = None,
                 osm_buffer_km: float = 10.0,
                 zachet_radius_km: float = 0.3,
                 display_radius_km: float = 1.0):

        self.gpx_path = gpx_path
        self.region_code = region_code
        self.autonomy_level = autonomy_level
        self.counted_passes = counted_passes
        self.counted_peaks = counted_peaks
        self.counted_crossings = counted_crossings
        self.osm_buffer_km = osm_buffer_km
        self.zachet_radius_km = zachet_radius_km
        self.display_radius_km = display_radius_km

        # Данные
        self.track_points: List[Dict] = []
        self.track_line: LineString = None
        self.terrain_gdf: Dict[str, gpd.GeoDataFrame] = {}
        self.peaks_gdf: Optional[gpd.GeoDataFrame] = None
        self.passes_gdf: Optional[gpd.GeoDataFrame] = None
        self.rivers_gdf: Optional[gpd.GeoDataFrame] = None

        # === ЗАГРУЖАЕМЫЕ ИЗ OSM (сырые данные) ===
        self.passes_gdf: Optional[gpd.GeoDataFrame] = None      # перевалы + седловины
        self.peaks_gdf: Optional[gpd.GeoDataFrame] = None       # вершины
        self.canyons_gdf: Optional[gpd.GeoDataFrame] = None     # каньоны
        self.rivers_gdf: Optional[gpd.GeoDataFrame] = None      # реки и ручьи (для переправ)
        self.ridges_gdf: Optional[gpd.GeoDataFrame] = None      # гребни (ridge/arete) — для траверсов

        # === ЗАЧТЁННЫЕ ЛП (в радиусе zachet_radius_km = 0.3 км) ===
        self.visited_passes: pd.DataFrame = pd.DataFrame()
        self.visited_peaks: pd.DataFrame = pd.DataFrame()
        self.visited_canyons: pd.DataFrame = pd.DataFrame()
        self.visited_crossings: pd.DataFrame = pd.DataFrame()   # точки пересечения трека с реками
        self.visited_traverses: List[Dict] = []                 # автообнаруженные траверсы (список словарей)

        # === БЛИЗКИЕ, но НЕ зачтённые (в радиусе display_radius_km) ===
        self.nearby_passes: pd.DataFrame = pd.DataFrame()
        self.nearby_peaks: pd.DataFrame = pd.DataFrame()
        self.nearby_canyons: pd.DataFrame = pd.DataFrame()

        # === ВСПОМОГАТЕЛЬНЫЕ ===
        self.crossing_points_gdf: Optional[gpd.GeoDataFrame] = None   # GeoDataFrame с точками переправ
        self.traverse_sections: List[Dict] = []                       # сырые найденные участки (до фильтрации)
        self.intersections_gdf: Optional[gpd.GeoDataFrame] = None     # устарело — можно удалить

        # Логгер и результаты
        self.logger = Logger()
        self.scores: RouteScore = None

        # Стратегии для ЛП
        self.strategies = {
            'pass': PassStrategy(),
            'peak': PeakStrategy(),
            'crossing': CrossingStrategy(),
            'traverse': TraverseStrategy(),
            'canyon': CanyonStrategy(),
            'water_route': WaterRouteStrategy(),
        }

    # ========================================================================
    # ЗАГРУЗКА GPX
    # ========================================================================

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

        # ← ВОТ ГЛАВНОЕ ИСПРАВЛЕНИЕ: всегда LineString, даже если несколько сегментов
        coords = [(p['lon'], p['lat']) for p in points]
        self.track_line = LineString(coords)  # ← LineString, а не MultiLineString!

        # Также создаём общий трек как GeoDataFrame для надёжности
        self.track_gdf = gpd.GeoDataFrame(
            geometry=[self.track_line],
            crs="EPSG:4326"
        )

        total_dist = calculate_total_distance(points)
        ascent, descent = calculate_elevation_gain(points)
        print(f"GPX загружен: {len(points)} точек, {total_dist:.1f} км, +{ascent:.0f}/-{descent:.0f} м")

    # ========================================================================
    # ЗАГРУЗКА OSM
    # ========================================================================

    def load_osm(self):
        """Полная загрузка всех ЛП по Методике 2023"""
        if self.track_line is None:
            raise ValueError("Сначала загрузите GPX")

        bbox = bbox_buffer(self.track_line, self.osm_buffer_km)

        overpass_query = f"""
[out:json][timeout:300][bbox:{bbox}];
(
  node["mountain_pass"="yes"];
  node["natural"="saddle"];
  node["natural"="peak"];
  way["natural"="canyon"]; relation["natural"="canyon"];
  way["waterway"="canyon"];
  way["waterway"~"river|stream|canyon"];
  way["natural"~"ridge|arete"]["name"];
  way["natural"="ridge"];
    way["natural"="arete"];
);
out geom;
"""

        SERVERS = [
            "https://overpass.private.coffee/api/interpreter",
            "https://maps.mail.ru/osm/tools/overpass/api/interpreter",
            "https://overpass.kumi.systems/api/interpreter",
            "https://overpass.osm.jp/api/interpreter",
        ]

        print(f"\nЗагрузка всех ЛП (буфер {self.osm_buffer_km} км)...")
        osm_data = None
        for i, url in enumerate(SERVERS, 1):
            try:
                print(f"  Попытка {i}: {url.split('/')[2]}")
                r = requests.post(url, data={"data": overpass_query}, timeout=300)
                r.raise_for_status()
                osm_data = r.json()
                print(f"  Успешно! {len(osm_data['elements'])} объектов")
                break
            except Exception as e:
                print(f"  Ошибка: {e}")
                if i == len(SERVERS): raise
                time.sleep(3)

        self._process_osm(osm_data)

    def _safe_float(self, value, default=None):
        """Безопасное преобразование в float (особенно для ele из OSM)"""
        if value is None:
            return default
        try:
            return float(str(value).strip())
        except (ValueError, TypeError):
            return default

    def _process_osm(self, osm_data: dict):
        from shapely.geometry import LineString, Point

        # Инициализация пустых GeoDataFrame с правильной структурой
        empty_point_gdf = gpd.GeoDataFrame(
            columns=['name', 'ele', 'category', 'geometry'], crs="EPSG:4326"
        )
        empty_line_gdf = gpd.GeoDataFrame(
            columns=['name', 'geometry'], crs="EPSG:4326"
        )

        self.passes_gdf = empty_point_gdf.copy()
        self.peaks_gdf = empty_point_gdf.copy()
        self.canyons_gdf = empty_line_gdf.copy()
        self.rivers_gdf = empty_line_gdf.copy()

        passes, peaks, canyons, rivers = [], [], [], []

        for el in osm_data.get('elements', []):
            if 'tags' not in el:
                continue

            tags = el['tags']
            name = tags.get('name', 'Без имени')
            ele = self._safe_float(tags.get('ele'))

            # === НОДЫ (точки) ===
            if el['type'] == 'node' and 'lon' in el and 'lat' in el:
                point = Point(el['lon'], el['lat'])

                # Перевалы и седловины
                if tags.get('mountain_pass') == 'yes' or tags.get('natural') == 'saddle':
                    passes.append({
                        'name': name,
                        'ele': ele,
                        'category': tags.get('category', 'н/к'),
                        'geometry': point
                    })

                # Вершины
                elif tags.get('natural') == 'peak':
                    peaks.append({
                        'name': name,
                        'ele': ele,
                        'category': tags.get('category', 'н/к'),
                        'geometry': point
                    })

            # === ВЕЙСЫ (линии) ===
            elif el['type'] == 'way' and 'geometry' in el:
                coords = [(p['lon'], p['lat']) for p in el['geometry'] if 'lon' in p and 'lat' in p]
                if len(coords) < 2:
                    continue
                line = LineString(coords)

                # Каньоны
                if tags.get('natural') == 'canyon' or tags.get('waterway') == 'canyon':
                    canyons.append({'name': name, 'geometry': line})

                # Реки и ручьи — для переправ
                elif tags.get('waterway') in ('river', 'stream', 'canal', 'ditch'):
                    # Фильтр: только значимые реки (длина > 200 м в градусах)
                    if line.length > 0.002:  # ~200–300 м
                        rivers.append({'name': name or 'Река', 'geometry': line})

        # Заполняем GeoDataFrame только если есть данные
        if passes:
            self.passes_gdf = gpd.GeoDataFrame(passes, crs="EPSG:4326")
        if peaks:
            self.peaks_gdf = gpd.GeoDataFrame(peaks, crs="EPSG:4326")
        if canyons:
            self.canyons_gdf = gpd.GeoDataFrame(canyons, crs="EPSG:4326")
        if rivers:
            self.rivers_gdf = gpd.GeoDataFrame(rivers, crs="EPSG:4326")

        print(f"OSM загружено:")
        print(f"  Перевалы: {len(passes)}")
        print(f"  Вершины:  {len(peaks)}")
        print(f"  Каньоны:  {len(canyons)}")
        print(f"  Реки:     {len(rivers)} (для переправ)")


    # В классе HikingComplexityAnalyzer
    def _detect_traverses(self, min_length_km=1.0, max_ele_change=300.0):
        """
        Простое и правильное обнаружение траверсов по Методике 2023
        Без привязки к ridge — только по профилю трека
        """
        traverses = []
        i = 0
        n = len(self.track_points)
        
        while i < n:
            start_i = i
            ele_values = []
            segment_length = 0.0
            
            # Собираем точки пока не выйдем за пределы перепада
            while i < n:
                p = self.track_points[i]
                ele_values.append(p['ele'])
                
                if i > start_i:
                    prev_p = self.track_points[i-1]
                    segment_length += haversine_distance(prev_p, p)
                
                i += 1
                
                # Проверяем перепад высоты на текущем участке
                if len(ele_values) > 10:  # минимум 10 точек
                    ele_diff = max(ele_values) - min(ele_values)
                    if ele_diff > max_ele_change:
                        i -= 1  # откатываем последнюю точку
                        break
            
            length_km = segment_length / 1000.0
            
            if length_km >= min_length_km:
                ele_change = max(ele_values) - min(ele_values)
                category = self._categorize_traverse(length_km, ele_change)
                
                if category != 'н/к':
                    name = f"Траверс гребня ({length_km:.1f} км, перепад {ele_change:.0f} м)"
                    print(f"Найден траверс: {name} → {category}")
                    
                    traverses.append({
                        'name': name,
                        'length_km': length_km,
                        'elevation_change': ele_change,
                        'category': category,
                        'start_idx': start_i,
                        'end_idx': i-1
                    })
            
            # Сдвигаемся вперёд хотя бы на 10 точек, чтобы не застревать
            i = max(i, start_i + 10)

        print(f"Всего найдено траверсов: {len(traverses)}")
        return traverses

    def _categorize_traverse(self, length_km: float, elevation_change: float) -> str:
        """Категоризация траверса по TABLE_2_LP['traverse']"""
        if length_km < 3 and elevation_change < 100:  # Мин для н/к
            return None
        # Логика по TABLE_2_LP: н/к (длина>=3km), 1А (перепад>=100), etc.
        if length_km >= 3 and elevation_change < 100:
            return 'н/к'
        elif elevation_change >= 100 and elevation_change < 200:
            return '1А'
        elif elevation_change >= 200 and elevation_change < 300:
            return '1Б'
        elif elevation_change >= 300 and elevation_change < 400:
            return '2А'
        elif elevation_change >= 400 and elevation_change < 500:
            return '2Б'
        elif elevation_change >= 500:
            return '3А' if elevation_change < 600 else '3Б'
        return None

    def _element_to_geometry(self, element):
        """Вспомогательная функция — безопасно превращает way/relation → LineString/Polygon"""
        if element['type'] == 'way' and 'geometry' in element:
            coords = [(p['lon'], p['lat']) for p in element['geometry']]
            if len(coords) >= 2:
                return LineString(coords)
        return None

    def _map_osm_to_terrain(self, tags: dict) -> Optional[str]:
        """Маппинг OSM тегов на типы terrain"""
        if tags.get("landuse") == "forest" or tags.get("natural") == "wood":
            return "forest"  # Дальше классифицировать по density если есть
        elif tags.get("natural") == "scrub":
            return "scrub"
        elif tags.get("natural") == "wetland":
            return "wetland"
        elif tags.get("natural") in ["scree", "bare_rock"]:
            return "scree"
        elif tags.get("natural") == "sand":
            return "sand"
        elif tags.get("natural") == "glacier":
            return "glacier"
        return None

    # ========================================================================
    # ПРОВЕРКА ПРЕПЯТСТВИЙ
    # ========================================================================
    def check_obstacles(self):
        """
        Единая точка обработки ВСЕХ локальных препятствий (ЛП) по Методике 2023.
        Все ЛП зачтённые — в радиусе 300 м (zachet_radius_km).
        """
        print("=== Проверка локальных препятствий (ЛП) ===")

        # === 1. Точечные и линейные ЛП из OSM (перевалы, вершины, каньоны) ===
        for obj_type, gdf_attr in [
            ('pass',   'passes_gdf'),
            ('peak',   'peaks_gdf'),
            ('canyon', 'canyons_gdf'),
        ]:
            gdf = getattr(self, gdf_attr, None)
            if gdf is not None and not gdf.empty:
                visited, nearby = find_closest_obstacles(
                    self.track_line,
                    gdf,
                    self.zachet_radius_km,
                    self.display_radius_km
                )
                setattr(self, f"visited_{obj_type}s", visited)
                setattr(self, f"nearby_{obj_type}s",  nearby)
                print(f"{obj_type.capitalize()}s: {len(visited)} зачтено, {len(nearby)} рядом")

        # === 2. Переправы (пересечения с реками) ===
        if self.rivers_gdf is not None and not self.rivers_gdf.empty:
            intersections = []
            for _, river in self.rivers_gdf.iterrows():
                if self.track_line.intersects(river.geometry):
                    inter = self.track_line.intersection(river.geometry)
                    if not inter.is_empty:
                        if inter.geom_type == 'Point':
                            intersections.append({'geometry': inter, 'name': river.get('name', 'Река')})
                        elif hasattr(inter, 'geoms'):
                            for pt in inter.geoms:
                                if pt.geom_type == 'Point':
                                    intersections.append({'geometry': pt, 'name': river.get('name', 'Река')})

            self.visited_crossings = gpd.GeoDataFrame(
                intersections, crs="EPSG:4326"
            ) if intersections else gpd.GeoDataFrame(columns=['geometry', 'name'], crs="EPSG:4326")

            print(f"Переправы: {len(self.visited_crossings)} зачтено")
        else:
            self.visited_crossings = gpd.GeoDataFrame(columns=['geometry', 'name'], crs="EPSG:4326")

        # === 3. Траверсы хребта (автообнаружение) ===
        print("\nАвтообнаружение траверсов хребта...")
        self._detect_traverses()

        # Фильтруем только те, что соответствуют Методике 2023
        self.visited_traverses = [
            t for t in self.traverse_sections
            if t['length_km'] >= 3.0 and t['elevation_change'] >= 300
        ]

        print(f"Зачтено траверсов: {len(self.visited_traverses)}")
        for i, t in enumerate(self.visited_traverses, 1):
            ridge = " (вдоль гребня OSM)" if t.get('near_ridge') else ""
            print(f"  {i}. {t['name']}: {t['length_km']:.2f} км, ±{t['elevation_change']} м{ridge}")

        print("=== Проверка ЛП завершена ===\n")
    # ========================================================================
    # РАСЧЕТ СЛОЖНОСТИ
    # ========================================================================

    def calculate_complexity(self) -> CalculationResults:
        """Расчет категории сложности без логирования"""
        if not self.track_line:
            raise ValueError("GPX не загружен")

        L_mar = calculate_total_distance(self.track_points)
        ascent, descent = calculate_elevation_gain(self.track_points)

        # ШАГ 1: Предварительная категория
        preliminary_category = self._determine_preliminary_category(L_mar)

        # ШАГ 2: Локальные препятствия
        lp_results = {}
        lp_details = []
        LP_b = 0.0
        lp_results = {}

        for obstacle_type, strategy in self.strategies.items():
            obstacles_gdf = self._get_obstacles_for_type(obstacle_type)
            
            if obstacles_gdf is not None and len(obstacles_gdf) > 0:
                print(f"Обрабатываем {obstacle_type}: {len(obstacles_gdf)} шт.")
                
                # Для вершин передаём track_points (для перепада высот)
                extra_arg = self.track_points if obstacle_type == 'peak' else None
                
                result = strategy.calculate_balls(obstacles_gdf, preliminary_category, extra_arg)
                lp_results[obstacle_type] = result
                LP_b += result.total_balls

        print(f"Итого баллов за ЛП: {LP_b:.1f}")

        # ШАГ 3: Протяженные препятствия
        pp_results = self._calculate_pp_details()

        # ШАГ 4: Географический район
        region_data = TABLE_3_REGIONS.get(self.region_code, {'K_t': 1.0, 'G': 1, 'name': 'Неизвестный'})
        K_t = region_data['K_t']
        G = region_data['G']

        # ШАГ 5: ПП_б
        PP_or = pp_results.total_score if pp_results else 0.0
        L = TABLE_1_REQUIREMENTS[preliminary_category]['min_km']
        PP_b = K_t * PP_or * (L_mar / L)

        # ШАГ 6: Набор высоты
        delta_H_km = ascent / 1000.0
        K_v = 1 + (delta_H_km / 12)

        # ШАГ 7: Автономность
        autonomy_data = TABLE_4_AUTONOMY[self.autonomy_level]
        A = autonomy_data['A']

        # ШАГ 8: Район
        R_b = G * K_v * A

        # ШАГ 9: Итого
        KS_b = LP_b + PP_b + R_b

        # ШАГ 10: Категория
        final_category = self._determine_category(L_mar, KS_b)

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
            lp_details=lp_details,
            pp_details=pp_results.details if pp_results else []
        )

        return CalculationResults(
            route_score=scores,
            visited_passes=self.visited_passes,
            visited_peaks=self.visited_peaks,
            visited_crossings=self.visited_crossings,
            nearby_passes=self.nearby_passes,
            nearby_peaks=self.nearby_peaks,
            intersections_gdf=self.intersections_gdf,
            lp_results=lp_results,
            pp_results=pp_results,
            total_distance=L_mar,
            elevation_gain=(ascent, descent)
        )

    def generate_report(self, results: CalculationResults) -> str:
        """Генерация отчета из результатов"""
        self.logger.clear()
        scores = results.route_score

        self.logger.section("【ШАГ 1】 ПРЕДВАРИТЕЛЬНАЯ КАТЕГОРИЯ")
        self.logger.log(f"L_мар = {scores.L_mar:.2f} км")
        self.logger.log(f"➜ Предварительная категория: {scores.preliminary_category} к.с.")

        self.logger.section("【ШАГ 2】 ЛОКАЛЬНЫЕ ПРЕПЯТСТВИЯ")
        for obstacle_type, lp_result in results.lp_results.items():
            # Логирование деталей из стратегий (они уже в result, но для отчета можно перелогировать)
            self.logger.log(f"Тип: {obstacle_type}, Баллы: {lp_result.total_balls}")

        self.logger.log(f"➜ ЛП_б = {scores.LP_b} баллов")

        self.logger.section("【ШАГ 3】 ПРОТЯЖЕННЫЕ ПРЕПЯТСТВИЯ")
        if results.pp_results:
            for detail in results.pp_results.details:
                self.logger.log(f"{detail.name}: {detail.length_km:.3f} км × {detail.ball_per_100m} = {detail.score:.2f} баллов")
            self.logger.log(f"➜ ПП_ор = {results.pp_results.total_score:.2f} баллов")

        self.logger.section("【ШАГ 4】 ГЕОГРАФИЧЕСКИЙ РАЙОН")
        self.logger.log(f"Район: {scores.region_name}")
        self.logger.log(f"К_т = {scores.K_t}")
        self.logger.log(f"Г = {scores.G}")

        self.logger.section("【ШАГ 5】 ПП_б")
        L = TABLE_1_REQUIREMENTS[scores.preliminary_category]['min_km']
        self.logger.log(f"ПП_ор (оригинал) = {results.pp_results.total_score if results.pp_results else 0:.2f} баллов")
        self.logger.log(f"L (норматив) = {L} км")
        self.logger.log(f"L_мар (факт) = {scores.L_mar:.2f} км")
        self.logger.log(f"Соотношение: {scores.L_mar:.2f} / {L} = {scores.L_mar / L:.3f}")
        self.logger.log(f"ПП_б = {scores.K_t} × {results.pp_results.total_score if results.pp_results else 0} × ({scores.L_mar:.2f} / {L})")
        self.logger.log(f"➜ ПП_б = {scores.PP_b:.2f} баллов")

        self.logger.section("【ШАГ 6】 НАБОР ВЫСОТЫ")
        self.logger.log(f"Набор: {scores.ascent:.0f} м = {scores.ascent / 1000.0:.3f} км")
        self.logger.log(f"Сброс: {scores.descent:.0f} м")
        self.logger.log(f"К_в = 1 + {scores.ascent / 1000.0:.3f} / 12 = {scores.K_v:.3f}")

        self.logger.section("【ШАГ 7】 АВТОНОМНОСТЬ")
        autonomy_data = TABLE_4_AUTONOMY[self.autonomy_level]
        self.logger.log(f"{autonomy_data['name']}: А = {scores.A}")

        self.logger.section("【ШАГ 8】 ИНТЕГРАЛЬНАЯ ОЦЕНКА РАЙОНА")
        self.logger.log("Формула (3): Р_б = Г × К_в × А")
        self.logger.log(f"Р_б = {scores.G} × {scores.K_v:.3f} × {scores.A} = {scores.R_b:.2f}")

        self.logger.section("【ШАГ 9】 ИТОГОВАЯ ОЦЕНКА")
        self.logger.log("Формула (4): КС_б = ЛП_б + ПП_б + Р_б")
        self.logger.log(f"КС_б = {scores.LP_b} + {scores.PP_b:.2f} + {scores.R_b:.2f} = {scores.KS_b:.2f}")

        self.logger.section(f"ИТОГОВАЯ КАТЕГОРИЯ: {scores.category} к.с.")
        self.logger.log(f"Протяженность: {scores.L_mar:.2f} км")
        self.logger.log(f"Баллы: {scores.KS_b:.2f}")

        return self.logger.get_log()

    # analyzer.py — правильная версия _get_obstacles_for_type
    def _get_obstacles_for_type(self, obstacle_type: str) -> Optional[gpd.GeoDataFrame]:
        """
        Возвращает зачтённые ЛП в виде GeoDataFrame.
        Работает с DataFrame, list[dict] и None.
        Полностью безопасно.
        """
        mapping = {
            'pass':      self.visited_passes,
            'peak':      self.visited_peaks,
            'canyon':    self.visited_canyons,
            'crossing':  self.visited_crossings,
            'traverse':  self.visited_traverses,   # ← это список!
        }

        raw_obstacles = mapping.get(obstacle_type)

        # === Проверка на пустоту ===
        if raw_obstacles is None:
            return None

        # Если это список (например, траверсы)
        if isinstance(raw_obstacles, list):
            if len(raw_obstacles) == 0:
                return None
            # Превращаем список словарей в GeoDataFrame
            try:
                return gpd.GeoDataFrame(raw_obstacles, crs="EPSG:4326")
            except Exception as e:
                print(f"Ошибка при создании GDF из списка ({obstacle_type}): {e}")
                return None

        # Если это DataFrame / GeoDataFrame
        if hasattr(raw_obstacles, 'empty'):
            if raw_obstacles.empty:
                return None
            # Приводим к GeoDataFrame, если ещё не
            if not isinstance(raw_obstacles, gpd.GeoDataFrame):
                try:
                    return gpd.GeoDataFrame(raw_obstacles, crs="EPSG:4326")
                except:
                    return None
            return raw_obstacles

        return None

    def _determine_preliminary_category(self, L_mar: float) -> int:
        """Определение предварительной категории"""
        for cat in range(6, 0, -1):
            if L_mar >= TABLE_1_REQUIREMENTS[cat]['min_km']:
                return cat
        return 1
    

    def _calculate_pp_details(self) -> PPCalculationResult:
        """
        ДЕТАЛЬНЫЙ РАСЧЕТ ПЕРЕСЕЧЕНИЙ С TERRAIN
        """
        if not self.terrain_gdf:
            return PPCalculationResult(0.0, [])

        intersections = []
        
        for terrain_type, gdf in self.terrain_gdf.items():
            try:
                intersection = self.track_line.intersection(gdf.unary_union)
                
                if not intersection.is_empty:
                    # Длина в метрах
                    gdf_utm = gdf.to_crs(gdf.estimate_utm_crs())
                    track_utm = gpd.GeoDataFrame(
                        geometry=[self.track_line],
                        crs="EPSG:4326"
                    ).to_crs(gdf_utm.crs)
                    
                    intersection_utm = track_utm.geometry[0].intersection(gdf_utm.unary_union)
                    
                    if hasattr(intersection_utm, 'length'):
                        length_m = intersection_utm.length
                    else:
                        length_m = 0
                    
                    if length_m > 0:
                        terrain_info = TERRAIN_MAPPING[terrain_type]
                        length_km = length_m / 1000
                        score = (length_m / 100) * terrain_info['ball_per_100m']
                        
                        intersections.append(ObstacleDetail(
                            type=terrain_type,
                            name=terrain_info['name'],
                            category=terrain_info['category'],
                            length_km=length_km,
                            ball_per_100m=terrain_info['ball_per_100m'],
                            score=score,
                            geometry=intersection
                        ))
            
            except Exception as e:
                pass
        
        if intersections:
            total_score = sum(i.score for i in intersections)
            self.intersections_gdf = gpd.GeoDataFrame([i.__dict__ for i in intersections], crs="EPSG:4326")
            return PPCalculationResult(total_score, intersections)
        else:
            return PPCalculationResult(0.0, [])

    def _determine_category(self, L: float, score: float) -> int:
        """Определение категории по баллам и протяженности"""
        for cat in range(6, 0, -1):
            req = TABLE_1_REQUIREMENTS[cat]
            if score >= req['sum_min'] and L >= req['min_km']:
                return cat
        return 1

    # ========================================================================
    # ЭКСПОРТ ОТЧЕТА
    # ========================================================================

    def export_report(self, filename: str = "report.txt"):
        """Экспорт отчета в текстовый файл"""
        with open(filename, 'w', encoding='utf-8') as f:
            f.write(self.logger.get_log())
        print(f"✓ Отчет сохранен: {filename}")