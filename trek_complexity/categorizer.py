# categorizer.py
# -*- coding: utf-8 -*-
"""
Категоризация участков трека по Таблице 4 методики
"""

import numpy as np
from typing import List, Dict, Optional
from shapely.geometry import LineString
import geopandas as gpd
from .models import TrackSegmentCategory
from .utils import haversine_distance


class TrackSegmentCategorizer:
    """
    Категорирование участков трека по Таблице 4

    КРИТИЧНО: Для категорий ≥2А ОБЯЗАТЕЛЬНО наличие terrain данных!
    """

    # Таблица 4 из методики с ИСПРАВЛЕНИЯМИ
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
            'allow_unknown_terrain': True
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

    def __init__(self, track_points: List[Dict], terrain_gdf: Dict = None):
        self.track_points = track_points
        self.terrain_gdf = terrain_gdf or {}

    def categorize_segments(self,
                          min_segment_length_m: float = 100,
                          include_noncategorized: bool = True) -> List[TrackSegmentCategory]:
        """Категоризация участков трека"""
        segments = []
        i = 0

        while i < len(self.track_points) - 1:
            segment_end = self._find_segment_boundary(i, min_segment_length_m)

            if segment_end > i:
                category_data = self._categorize_segment(i, segment_end)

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

            if current_length > 1000:
                return i

        return len(self.track_points) - 1

    def _categorize_segment(self, start_idx: int, end_idx: int) -> Optional[TrackSegmentCategory]:
        """Определение категории сегмента"""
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

        category = self._match_category(avg_slope, ascent, length, time_hours, terrain_type)

        if category:
            return TrackSegmentCategory(
                start_idx=start_idx,
                end_idx=end_idx,
                category=category,
                ascent_m=ascent,
                length_m=length,
                estimated_time_hours=time_hours,
                slope_degrees=avg_slope,
                terrain_type=terrain_type
            )

        return None

    def _naismith_time(self, distance_m: float, ascent_m: float) -> float:
        """Формула Найсмита"""
        horizontal_time = distance_m / 5000.0
        vertical_time = ascent_m / 600.0
        return horizontal_time + vertical_time

    def _match_category(self, slope: float, ascent: float, length: float,
                       time: float, terrain: str) -> Optional[str]:
        """
        Сопоставление с категориями из Таблицы 4
        
        КРИТИЧНО: Для категорий ≥2А terrain='unknown' ЗАПРЕЩЕН!
        """
        matched_categories = []

        for cat in ['3Б', '3А', '2Б', '2А', '1Б', '1А', 'н/к']:
            criteria = self.CATEGORY_CRITERIA[cat]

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

            # 4. КРИТИЧНО: Проверка terrain для ≥2А
            if terrain == 'unknown':
                if cat in ['2А', '2Б', '3А', '3Б']:
                    # ❌ Для сложных категорий без terrain — автоматический отказ
                    continue  # пропускаем эту категорию
                else:
                    terrain_match = None  # для простых категорий не учитываем
            else:
                terrain_match = terrain in criteria['terrain']

            # 5. Подсчет совпадений
            matches_list = [m for m in [slope_match, ascent_match, time_match, terrain_match]
                          if m is not None]

            matches = sum(matches_list)
            total_criteria = len(matches_list)

            # 6. Требования к совпадениям
            if cat == 'н/к':
                required_ratio = 0.5
            elif cat in ['1А', '1Б']:
                required_ratio = 0.66
            else:
                required_ratio = 0.75

            match_ratio = matches / total_criteria if total_criteria > 0 else 0

            if match_ratio >= required_ratio:
                matched_categories.append((cat, matches, match_ratio))

        if matched_categories:
            matched_categories.sort(key=lambda x: (x[1], x[2]), reverse=True)
            return matched_categories[0][0]

        return 'н/к' if length >= 50 else None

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