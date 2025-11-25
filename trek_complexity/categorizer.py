# categorizer.py
# -*- coding: utf-8 -*-

import numpy as np
from typing import List, Dict, Optional, Tuple
from shapely.geometry import LineString
import geopandas as gpd
from .models import TrackSegmentCategory
from .utils import haversine_distance

CATEGORY_CRITERIA = {
    'н/к': {
        'slope_range': (0, 20),
        'min_ascent': 0,
        'max_ascent': 100,
        'time_hours': (0, 999),
        'terrain': ['trail', 'grass', 'path', 'unknown'],
        'description': 'Тропы, дороги, простые склоны до 20°',
        'is_obstacle': False,
        'allow_unknown_terrain': True
    },
    '1А': {
        'slope_range': (15, 30),
        'min_ascent': 100,
        'max_ascent': 999999,
        'time_hours': (0, 4),
        'terrain': ['scree_light', 'snow_light', 'rock_easy', 'trail'],
        'description': 'Простые осыпные/снежные склоны 15-30°, взлёт ≥100м',
        'is_obstacle': True,
        'allow_unknown_terrain': True
    },
    '1Б': {
        'slope_range': (20, 45),
        'min_ascent': 100,
        'max_ascent': 999999,
        'time_hours': (0, 8),
        'terrain': ['rock_easy', 'scree', 'snow', 'glacier_closed'],
        'description': 'Несложные скалы, осыпи 20-45°, закрытые ледники',
        'is_obstacle': True,
        'allow_unknown_terrain': False
    },
    '2А': {
        'slope_range': (20, 45),
        'min_ascent': 200,
        'max_ascent': 999999,
        'time_hours': (0, 24),
        'terrain': ['rock', 'snow', 'ice', 'glacier'],
        'description': 'Скалы/снег/лед 20-45°, набор ≥200м',
        'is_obstacle': True,
        'allow_unknown_terrain': False  # ← ОБЯЗАТЕЛЬНО terrain!
    },
    '2Б': {
        'slope_range': (45, 70),
        'min_ascent': 300,
        'max_ascent': 999999,
        'time_hours': (24, 999),
        'terrain': ['rock_steep', 'ice_steep', 'snow_steep'],
        'description': 'Крутые склоны >45°, стенные участки, набор ≥300м',
        'is_obstacle': True,
        'allow_unknown_terrain': False  # ← ОБЯЗАТЕЛЬНО terrain!
    },
    '3А': {
        'slope_range': (45, 65),
        'min_ascent': 500,
        'max_ascent': 999999,
        'time_hours': (24, 999),
        'terrain': ['rock_wall', 'ice_complex'],
        'description': 'Крутые склоны 45-65°, стенные участки до 2 веревок',
        'is_obstacle': True,
        'allow_unknown_terrain': False  # ← ОБЯЗАТЕЛЬНО terrain!
    },
    '3Б': {
        'slope_range': (60, 90),
        'min_ascent': 500,
        'max_ascent': 999999,
        'time_hours': (48, 999),
        'terrain': ['rock_wall_complex', 'ice_extreme'],
        'description': 'Стены 60°+, большая протяженность',
        'is_obstacle': True,
        'allow_unknown_terrain': False  # ← ОБЯЗАТЕЛЬНО terrain!
    }
}

# Требования для траверсов гребней (из методики)
TRAVERSE_CRITERIA = {
    'н/к': {
        'min_length_km': 3.0,
        'max_slope': 20,  # "уклон вдоль гребня 15-20 град"
        'terrain': ['trail', 'grass', 'scree_light', 'snow_light'],
        'description': 'Лесистый, осыпной, снежный. Уклон 15-20°, длина ≥3 км'
    },
    '1А': {
        'min_length_km': 3.0,
        'max_slope': 30,
        'terrain': ['scree', 'snow', 'rock_easy'],
        'description': 'Простые скалы/осыпи, уклон до 30°'
    },
    '1Б': {
        'min_length_km': 3.0,
        'max_slope': 45,
        'terrain': ['rock', 'scree', 'snow'],
        'description': 'Скалы средней сложности, уклон до 45°'
    },
    '2А': {
        'min_length_km': 3.0,
        'max_slope': 50,
        'terrain': ['rock', 'ice', 'snow'],
        'description': 'Сложные скалы/снег/лед'
    }
}

class TrackSegmentCategorizer:
    """
    Категорирование участков трека по Таблице 4
    
    ВАЖНО: 
    - Для категорий ≥2А ОБЯЗАТЕЛЬНО наличие terrain данных!
    - Траверсы — это подтип сегмента с дополнительными условиями
    """

    def __init__(self, track_points: List[Dict], terrain_gdf: Dict = None, ridges_gdf: gpd.GeoDataFrame = None):
        self.track_points = track_points
        self.terrain_gdf = terrain_gdf or {}
        self.ridges_gdf = ridges_gdf  # GeoDataFrame с гребнями из OSM

    def categorize_segments(self,
                          min_segment_length_m: float = 100,
                          include_noncategorized: bool = True,
                          detect_traverses: bool = True) -> List[TrackSegmentCategory]:
        """
        Категоризация участков трека с автоматическим определением траверсов
        
        Args:
            min_segment_length_m: минимальная длина сегмента
            include_noncategorized: включать ли н/к участки
            detect_traverses: проверять ли сегменты на траверсы
        """
        segments = []
        i = 0

        while i < len(self.track_points) - 1:
            segment_end = self._find_segment_boundary(i, min_segment_length_m)

            if segment_end > i:
                category_data = self._categorize_segment(i, segment_end, detect_traverses)

                if category_data:
                    if include_noncategorized or category_data.category != 'н/к':
                        segments.append(category_data)

            i = segment_end if segment_end > i else i + 1

        return segments

    def _find_segment_boundary(self, start_idx: int, min_length: float) -> int:
        """Поиск границы однородного участка"""
        current_length = 0
        last_slope = None
        ascent_direction = None

        for i in range(start_idx, len(self.track_points) - 1):
            p1 = self.track_points[i]
            p2 = self.track_points[i + 1]

            dist = haversine_distance(p1, p2)
            current_length += dist

            slope = self._calculate_slope(p1, p2)

            if p2['ele'] - p1['ele'] > 1:
                direction = 'up'
            elif p2['ele'] - p1['ele'] < -1:
                direction = 'down'
            else:
                direction = 'flat'

            if last_slope is not None:
                slope_change = abs(slope - last_slope)

                if slope_change > 10 or (ascent_direction and direction != ascent_direction and direction != 'flat'):
                    if current_length >= min_length:
                        return i

            last_slope = slope
            if direction != 'flat':
                ascent_direction = direction

            # if current_length > 1000:
            #     return i

        return len(self.track_points) - 1

    def _categorize_segment(self, start_idx: int, end_idx: int, 
                           detect_traverses: bool = True) -> Optional[TrackSegmentCategory]:
        """
        Определение категории сегмента с fuzzy matching и проверкой на траверс
        """
        ascent = 0.0
        descent = 0.0
        length = 0.0
        slopes = []

        for i in range(start_idx, end_idx):
            p1 = self.track_points[i]
            p2 = self.track_points[i + 1]

            dist = haversine_distance(p1, p2)
            length += dist

            ele_diff = p2['ele'] - p1['ele']
            if ele_diff > 0:
                ascent += ele_diff
            else:
                descent += abs(ele_diff)

            slope = self._calculate_slope(p1, p2)
            slopes.append(slope)

        avg_slope = np.mean(slopes) if slopes else 0
        time_hours = self._naismith_time(length, ascent)
        terrain_type = self._determine_terrain_type(start_idx, end_idx)

        # Проверяем на траверс ДО обычной категоризации
        is_traverse = False
        traverse_category = None
        
        if detect_traverses:
            is_traverse, traverse_category = self._check_if_traverse(
                start_idx, end_idx, length, avg_slope, terrain_type
            )

        # Обычная категоризация
        category, criteria_met, total_criteria = self._match_category_fuzzy(
            avg_slope, ascent, length, time_hours, terrain_type
        )

        if category:
            # Если это траверс — используем категорию траверса
            final_category = traverse_category if is_traverse else category
            
            return TrackSegmentCategory(
                start_idx=start_idx,
                end_idx=end_idx,
                category=final_category,
                ascent_m=ascent,
                length_m=length,
                estimated_time_hours=time_hours,
                slope_degrees=avg_slope,
                terrain_type=terrain_type,
                is_traverse=is_traverse,
                criteria_met=criteria_met,
                total_criteria=total_criteria,
                confidence=criteria_met / total_criteria if total_criteria > 0 else 0
            )

        return None

    def _check_if_traverse(self, start_idx: int, end_idx: int, 
                          length_m: float, avg_slope: float, 
                          terrain: str) -> Tuple[bool, Optional[str]]:
        """
        Проверка, является ли сегмент траверсом гребня
        
        Условия из методики:
        1. Длина ≥ 3 км
        2. Уклон вдоль гребня 15-20° (для н/к)
        3. Близость к линиям гребней (ridge) из OSM
        4. Малый перепад высот (<300м для н/к)
        """
        length_km = length_m / 1000
        
        # Базовое условие: длина ≥ 3 км
        if length_km < 3.0:
            return False, None

        # Проверяем близость к гребням OSM
        near_ridge = self._is_near_ridge(start_idx, end_idx)
        
        # Вычисляем перепад высот
        elevations = [self.track_points[i]['ele'] for i in range(start_idx, end_idx + 1)]
        elevation_range = max(elevations) - min(elevations)

        # Проверяем соответствие критериям траверса
        for cat in ['2А', '1Б', '1А', 'н/к']:
            criteria = TRAVERSE_CRITERIA.get(cat)
            if not criteria:
                continue

            # Длина
            length_ok = length_km >= criteria['min_length_km']
            
            # Уклон
            slope_ok = avg_slope <= criteria['max_slope']
            
            # Terrain
            terrain_ok = terrain in criteria['terrain'] or terrain == 'unknown'
            
            # Перепад (для н/к и 1А)
            if cat in ['н/к', '1А']:
                elevation_ok = elevation_range < 300
            else:
                elevation_ok = True

            # Близость к гребню желательна, но не обязательна
            matches = sum([length_ok, slope_ok, terrain_ok, elevation_ok])
            
            # Требуем 3 из 4 условий
            if matches >= 3:
                return True, cat

        return False, None

    def _is_near_ridge(self, start_idx: int, end_idx: int, max_distance_m: float = 100) -> bool:
        """Проверка близости сегмента к гребням из OSM"""
        if self.ridges_gdf is None or self.ridges_gdf.empty:
            return False

        coords = [(self.track_points[i]['lon'], self.track_points[i]['lat']) 
                 for i in range(start_idx, end_idx + 1)]
        segment_line = LineString(coords)

        try:
            segment_gdf = gpd.GeoDataFrame(geometry=[segment_line], crs="EPSG:4326")
            utm_crs = segment_gdf.estimate_utm_crs()
            segment_utm = segment_gdf.to_crs(utm_crs)
            ridges_utm = self.ridges_gdf.to_crs(utm_crs)

            min_distance = ridges_utm.distance(segment_utm.geometry[0]).min()
            return min_distance <= max_distance_m
        except:
            return False

    def _naismith_time(self, distance_m: float, ascent_m: float) -> float:
        """Формула Найсмита"""
        horizontal_time = distance_m / 5000.0
        vertical_time = ascent_m / 600.0
        return horizontal_time + vertical_time

    def _match_category_fuzzy(self, slope: float, ascent: float, length: float,
                              time: float, terrain: str) -> Tuple[Optional[str], int, int]:
        """
        Сопоставление с категориями из Таблицы 4 с fuzzy matching
        
        Returns:
            (category, criteria_met, total_criteria)
        """
        best_match = None
        best_score = 0
        best_met = 0
        best_total = 0

        for cat in ['3Б', '3А', '2Б', '2А', '1Б', '1А', 'н/к']:
            criteria = CATEGORY_CRITERIA[cat]

            slope_min, slope_max = criteria['slope_range']

            # 1. Уклон
            slope_match = slope_min <= slope <= slope_max

            # 2. Набор высоты
            if cat == 'н/к':
                ascent_match = ascent < criteria.get('max_ascent', 100)
            else:
                ascent_match = (ascent >= criteria['min_ascent'] and
                              ascent <= criteria.get('max_ascent', 999999))

            # 3. Время
            time_match = criteria['time_hours'][0] <= time <= criteria['time_hours'][1]

            # 4. Terrain (критично для ≥2А)
            if terrain == 'unknown':
                if cat in ['2А', '2Б', '3А', '3Б']:
                    continue  # пропускаем — нельзя без terrain
                else:
                    terrain_match = None
            else:
                terrain_match = terrain in criteria['terrain']

            # Подсчет совпадений
            matches_list = [m for m in [slope_match, ascent_match, time_match, terrain_match]
                          if m is not None]

            matches = sum(matches_list)
            total_criteria = len(matches_list)

            # Требования к совпадениям
            if cat == 'н/к':
                required_ratio = 0.5
            elif cat in ['1А', '1Б']:
                required_ratio = 0.66
            else:
                required_ratio = 0.75

            match_ratio = matches / total_criteria if total_criteria > 0 else 0

            if match_ratio >= required_ratio and matches > best_score:
                best_match = cat
                best_score = matches
                best_met = matches
                best_total = total_criteria

        if best_match:
            return best_match, best_met, best_total

        # Если ничего не подошло — н/к при длине ≥50м
        return ('н/к', 0, 0) if length >= 50 else (None, 0, 0)

    def _determine_terrain_type(self, start_idx: int, end_idx: int) -> str:
        """Определение типа местности"""
        if not self.terrain_gdf:
            return 'unknown'

        points = self.track_points[start_idx:end_idx+1]
        coords = [(p['lon'], p['lat']) for p in points]
        segment_line = LineString(coords)

        terrain_lengths = {}

        for terrain_type, gdf in self.terrain_gdf.items():
            try:
                intersection = segment_line.intersection(gdf.unary_union)

                if not intersection.is_empty:
                    if hasattr(intersection, 'length'):
                        length = intersection.length
                    else:
                        length = 0

                    if length > 0:
                        terrain_lengths[terrain_type] = length
            except Exception:
                continue

        if not terrain_lengths:
            return 'unknown'

        dominant_terrain = max(terrain_lengths, key=terrain_lengths.get)

        terrain_mapping = {
            'forest_light': 'trail',
            'forest_medium': 'trail',
            'forest_hard': 'trail',
            'scrub': 'scrub',
            'scrub_dense': 'scrub_dense',
            'wetland_easy': 'trail',
            'wetland_medium': 'wetland',
            'wetland_hard': 'wetland',
            'scree_small': 'scree_light',
            'scree_medium': 'scree',
            'sand': 'sand',
            'glacier': 'ice',
        }

        return terrain_mapping.get(dominant_terrain, 'unknown')

    def _calculate_slope(self, p1: Dict, p2: Dict) -> float:
        """Расчет уклона в градусах"""
        dist_m = haversine_distance(p1, p2)
        ele_diff = p2['ele'] - p1['ele']

        if dist_m == 0:
            return 0

        slope_rad = np.arctan(ele_diff / dist_m)
        slope_deg = np.degrees(slope_rad)

        return abs(slope_deg)