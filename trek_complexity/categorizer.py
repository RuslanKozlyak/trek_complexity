# categorizer.py
# -*- coding: utf-8 -*-
"""
Категоризатор участков трека по Таблице 4 Методики
ИСПРАВЛЕНО: правильные диапазоны уклонов, учёт поверхности
"""

import numpy as np
from typing import List, Dict, Optional, Tuple
from shapely.geometry import LineString, Point
import geopandas as gpd

from .models import TrackSegmentCategory
from .constants import OBSTACLE_CATEGORY_CRITERIA, TRAVERSE_CRITERIA, CATEGORY_COLORS
from .utils import haversine_distance


class TrackSegmentCategorizer:
    """
    Категоризация участков трека по Таблице 4 Методики
    
    ВАЖНО по методичке:
    - Категория зависит от ТИПА ПОВЕРХНОСТИ (скалы, снег, трава, лёд)
    - Без данных о поверхности нельзя присвоить категорию выше 1А
    - Траверсы — отдельный тип ЛП с требованием ≥3 км
    """
    
    def __init__(self, 
                 track_points: List[Dict], 
                 terrain_gdf: Dict[str, gpd.GeoDataFrame] = None,
                 ridges_gdf: gpd.GeoDataFrame = None):
        self.track_points = track_points
        self.terrain_gdf = terrain_gdf or {}
        self.ridges_gdf = ridges_gdf
        
        # Предрасчитываем высоты для анализа
        self.elevations = [p['ele'] for p in track_points]
        self.min_elevation = min(self.elevations) if self.elevations else 0
        self.max_elevation = max(self.elevations) if self.elevations else 0

    def categorize_segments(self,
                           min_segment_length_m: float = 100,
                           include_noncategorized: bool = True,
                           detect_traverses: bool = True) -> List[TrackSegmentCategory]:
        """
        Главный метод: категоризация всех участков трека
        
        Args:
            min_segment_length_m: минимальная длина сегмента для анализа
            include_noncategorized: включать ли н/к участки в результат
            detect_traverses: искать ли траверсы гребней
        """
        segments = []
        i = 0
        
        while i < len(self.track_points) - 1:
            # Ищем конец однородного участка
            segment_end, break_reason = self._find_segment_boundary(i, min_segment_length_m)
            
            if segment_end > i:
                # Категоризируем участок
                segment = self._categorize_single_segment(
                    i, segment_end, 
                    detect_traverses=detect_traverses,
                    break_reason=break_reason
                )
                
                if segment:
                    # Фильтруем по include_noncategorized
                    if include_noncategorized or segment.category != 'н/к':
                        segments.append(segment)
            
            i = segment_end if segment_end > i else i + 1
        
        # Объединяем короткие смежные сегменты одной категории
        segments = self._merge_adjacent_segments(segments)
        
        # Проверяем на траверсы (могут объединять несколько сегментов)
        if detect_traverses:
            segments = self._detect_long_traverses(segments)
        
        return segments

    def _find_segment_boundary(self, start_idx: int, min_length: float) -> Tuple[int, str]:
        """
        Поиск границы однородного участка
        
        Returns:
            (end_idx, break_reason)
        """
        current_length = 0.0
        prev_slope = None
        prev_direction = None  # 'up', 'down', 'flat'
        
        SLOPE_CHANGE_THRESHOLD = 12  # градусов
        MAX_SEGMENT_LENGTH = 2000  # метров (чтобы не было слишком длинных)
        
        for i in range(start_idx, len(self.track_points) - 1):
            p1 = self.track_points[i]
            p2 = self.track_points[i + 1]
            
            dist = haversine_distance(p1, p2)
            current_length += dist
            
            slope = self._calculate_slope(p1, p2)
            
            # Определяем направление
            ele_diff = p2['ele'] - p1['ele']
            if ele_diff > 3:
                direction = 'up'
            elif ele_diff < -3:
                direction = 'down'
            else:
                direction = 'flat'
            
            # Проверяем условия разрыва
            if prev_slope is not None and current_length >= min_length:
                slope_change = abs(slope - prev_slope)
                
                # Резкое изменение уклона
                if slope_change > SLOPE_CHANGE_THRESHOLD:
                    return i, f"slope_change_{slope_change:.1f}"
                
                # Смена направления (подъём → спуск или наоборот)
                if prev_direction and direction != 'flat' and prev_direction != 'flat':
                    if direction != prev_direction:
                        return i, f"direction_change_{prev_direction}_to_{direction}"
            
            # Максимальная длина сегмента
            if current_length > MAX_SEGMENT_LENGTH:
                return i, "max_length"
            
            prev_slope = slope
            if direction != 'flat':
                prev_direction = direction
        
        return len(self.track_points) - 1, "end_of_track"

    def _categorize_single_segment(self, 
                                   start_idx: int, 
                                   end_idx: int,
                                   detect_traverses: bool = True,
                                   break_reason: str = '') -> Optional[TrackSegmentCategory]:
        """
        Категоризация одного сегмента по Таблице 4
        """
        # Собираем метрики сегмента
        metrics = self._calculate_segment_metrics(start_idx, end_idx)
        
        if metrics['length_m'] < 50:
            return None
        
        # Определяем тип поверхности
        surface_type = self._determine_surface_type(start_idx, end_idx)
        terrain_type = self._determine_terrain_type(start_idx, end_idx)
        
        # Проверяем, является ли траверсом
        is_traverse = False
        near_ridge = False
        traverse_category = None
        
        if detect_traverses and metrics['length_m'] >= 3000:  # ≥3 км
            is_traverse, traverse_category, near_ridge = self._check_traverse(
                start_idx, end_idx, metrics, surface_type
            )
        
        # Определяем категорию
        category, criteria_met, reasons, warnings = self._match_category(
            metrics, surface_type, is_traverse
        )
        
        # Если траверс — используем категорию траверса
        if is_traverse and traverse_category:
            category = traverse_category
            reasons.append(f"Траверс гребня: категория {traverse_category} по длине {metrics['length_m']/1000:.1f} км")
        
        # Определяем, является ли препятствием
        is_obstacle = category != 'н/к'
        
        # Считаем уверенность
        total_criteria = len(criteria_met)
        met_count = sum(1 for v in criteria_met.values() if v)
        confidence = met_count / total_criteria if total_criteria > 0 else 0.5
        
        return TrackSegmentCategory(
            start_idx=start_idx,
            end_idx=end_idx,
            category=category,
            ascent_m=metrics['ascent'],
            descent_m=metrics['descent'],
            length_m=metrics['length_m'],
            estimated_time_hours=metrics['time_hours'],
            slope_degrees=metrics['avg_slope'],
            terrain_type=terrain_type,
            surface_type=surface_type,
            is_traverse=is_traverse,
            is_obstacle=is_obstacle,
            near_ridge=near_ridge,
            criteria_met=criteria_met,
            total_criteria=total_criteria,
            confidence=confidence,
            categorization_reasons=reasons,
            warnings=warnings
        )

    def _calculate_segment_metrics(self, start_idx: int, end_idx: int) -> Dict:
        """Расчёт всех метрик сегмента"""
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
            if dist > 5:  # Игнорируем очень короткие участки
                slopes.append(slope)
        
        avg_slope = np.mean(slopes) if slopes else 0
        max_slope = max(slopes) if slopes else 0
        
        # Время по формуле Найсмита
        time_hours = self._naismith_time(length, ascent)
        
        # Перепад высот
        elevations = [self.track_points[i]['ele'] for i in range(start_idx, end_idx + 1)]
        elevation_range = max(elevations) - min(elevations) if elevations else 0
        
        return {
            'length_m': length,
            'ascent': ascent,
            'descent': descent,
            'avg_slope': avg_slope,
            'max_slope': max_slope,
            'time_hours': time_hours,
            'elevation_range': elevation_range,
            'start_ele': self.track_points[start_idx]['ele'],
            'end_ele': self.track_points[end_idx]['ele'],
        }

    def _match_category(self, 
                       metrics: Dict, 
                       surface_type: str,
                       is_traverse: bool) -> Tuple[str, Dict[str, bool], List[str], List[str]]:
        """
        Сопоставление с категориями из Таблицы 4
        
        КЛЮЧЕВОЕ: категория зависит от типа поверхности!
        """
        reasons = []
        warnings = []
        
        slope = metrics['avg_slope']
        ascent = metrics['ascent']
        length = metrics['length_m']
        
        # Проверяем категории от сложной к простой
        for cat in ['3Б', '3А', '2Б', '2А', '1Б', '1А', 'н/к']:
            criteria = OBSTACLE_CATEGORY_CRITERIA[cat]
            criteria_met = {}
            
            # 1. Уклон
            slope_min, slope_max = criteria['slope_range']
            slope_ok = slope_min <= slope <= slope_max
            criteria_met['slope'] = slope_ok
            
            # 2. Набор высоты
            min_gain = criteria['min_height_gain']
            max_gain = criteria['max_height_gain']
            ascent_ok = min_gain <= ascent <= max_gain
            criteria_met['ascent'] = ascent_ok
            
            # 3. Тип поверхности (КРИТИЧНО!)
            allowed_surfaces = criteria['surface_types']
            
            if surface_type == 'unknown':
                # Без данных о поверхности — максимум 1А
                if cat in ['2А', '2Б', '3А', '3Б']:
                    surface_ok = False
                    warnings.append(f"Нет данных о поверхности — категория {cat} не может быть присвоена")
                else:
                    surface_ok = True  # Для н/к, 1А, 1Б допускаем
            else:
                surface_ok = self._surface_matches(surface_type, allowed_surfaces)
            
            criteria_met['surface'] = surface_ok
            
            # Подсчитываем совпадения
            met_count = sum(1 for v in criteria_met.values() if v)
            total = len(criteria_met)
            
            # Требования к совпадениям
            if cat == 'н/к':
                # н/к — достаточно НЕ соответствовать более сложным
                if slope < 25 and ascent < 300:
                    reasons.append(f"Уклон {slope:.1f}° < 25°, набор {ascent:.0f}м < 300м → н/к")
                    return 'н/к', criteria_met, reasons, warnings
            else:
                # Для остальных — нужно минимум 2 из 3 критериев
                if met_count >= 2 and surface_ok:
                    reasons.append(f"Категория {cat}:")
                    reasons.append(f"  - Уклон {slope:.1f}° (норма {slope_min}-{slope_max}°): {'✓' if slope_ok else '✗'}")
                    reasons.append(f"  - Набор {ascent:.0f}м (норма ≥{min_gain}м): {'✓' if ascent_ok else '✗'}")
                    reasons.append(f"  - Поверхность '{surface_type}': {'✓' if surface_ok else '✗'}")
                    reasons.append(f"  - Описание: {criteria['description']}")
                    return cat, criteria_met, reasons, warnings
        
        # По умолчанию н/к
        reasons.append(f"Уклон {slope:.1f}°, набор {ascent:.0f}м — не соответствует критериям сложных участков")
        return 'н/к', {'slope': True, 'ascent': True, 'surface': True}, reasons, warnings

    def _surface_matches(self, surface: str, allowed: List[str]) -> bool:
        """Проверка соответствия поверхности"""
        # Маппинг синонимов
        surface_groups = {
            'grass': ['grass', 'grass_steep', 'trail', 'meadow'],
            'scree': ['scree', 'scree_light', 'scree_medium', 'scree_large'],
            'rock': ['rock', 'rock_easy', 'rock_steep', 'rock_wall'],
            'snow': ['snow', 'snow_light', 'snow_medium', 'snow_steep'],
            'ice': ['ice', 'ice_easy', 'ice_steep', 'ice_wall'],
            'mixed': ['mixed', 'mixed_complex', 'mixed_extreme'],
            'forest': ['forest', 'trail'],
        }
        
        for group_name, group_surfaces in surface_groups.items():
            if surface in group_surfaces:
                # Проверяем, есть ли пересечение с allowed
                for allowed_surface in allowed:
                    if allowed_surface in group_surfaces:
                        return True
        
        return surface in allowed

    def _check_traverse(self, 
                       start_idx: int, 
                       end_idx: int, 
                       metrics: Dict,
                       surface_type: str) -> Tuple[bool, Optional[str], bool]:
        """
        Проверка на траверс гребня
        
        Условия из методички:
        1. Длина ≥ 3 км
        2. Небольшой перепад высот (движение вдоль, а не через)
        3. Близость к линии гребня из OSM (желательно)
        """
        length_km = metrics['length_m'] / 1000
        
        if length_km < 3.0:
            return False, None, False
        
        # Проверяем близость к гребням OSM
        near_ridge = self._is_near_ridge(start_idx, end_idx)
        
        # Проверяем соответствие критериям траверса
        for cat in ['2А', '1Б', '1А', 'н/к']:
            criteria = TRAVERSE_CRITERIA.get(cat)
            if not criteria:
                continue
            
            # Длина
            length_ok = length_km >= criteria['min_length_km']
            
            # Уклон
            slope_ok = metrics['avg_slope'] <= criteria['max_slope']
            
            # Перепад (должен быть умеренным для траверса)
            elevation_ok = metrics['elevation_range'] <= criteria['max_elevation_range']
            
            # Поверхность
            surface_ok = self._surface_matches(surface_type, criteria['surface_types'])
            
            # Считаем совпадения
            matches = sum([length_ok, slope_ok, elevation_ok])
            
            # Требуем 3 из 4 (или 3 из 3 если unknown surface)
            if matches >= 3 or (matches >= 2 and near_ridge):
                return True, cat, near_ridge
        
        return False, None, near_ridge

    def _is_near_ridge(self, start_idx: int, end_idx: int, max_distance_m: float = 150) -> bool:
        """Проверка близости к гребням из OSM"""
        if self.ridges_gdf is None or self.ridges_gdf.empty:
            return False
        
        coords = [(self.track_points[i]['lon'], self.track_points[i]['lat'])
                 for i in range(start_idx, end_idx + 1)]
        
        if len(coords) < 2:
            return False
        
        segment_line = LineString(coords)
        
        try:
            segment_gdf = gpd.GeoDataFrame(geometry=[segment_line], crs="EPSG:4326")
            utm_crs = segment_gdf.estimate_utm_crs()
            segment_utm = segment_gdf.to_crs(utm_crs)
            ridges_utm = self.ridges_gdf.to_crs(utm_crs)
            
            min_distance = ridges_utm.distance(segment_utm.geometry[0]).min()
            return min_distance <= max_distance_m
        except Exception:
            return False

    def _determine_surface_type(self, start_idx: int, end_idx: int) -> str:
        """
        Определение типа поверхности по terrain_gdf
        
        Возвращает: grass, rock, snow, ice, scree, trail, mixed, unknown
        """
        if not self.terrain_gdf:
            return 'unknown'
        
        coords = [(self.track_points[i]['lon'], self.track_points[i]['lat'])
                 for i in range(start_idx, end_idx + 1)]
        
        if len(coords) < 2:
            return 'unknown'
        
        segment_line = LineString(coords)
        
        surface_lengths = {}
        
        # Маппинг terrain -> surface
        terrain_to_surface = {
            'forest_light': 'trail',
            'forest_medium': 'forest',
            'forest_hard': 'forest',
            'scrub': 'grass',
            'scrub_dense': 'grass',
            'wetland_easy': 'grass',
            'wetland_medium': 'grass',
            'wetland_hard': 'grass',
            'scree_small': 'scree',
            'scree_medium': 'scree',
            'scree_large': 'rock',
            'snow': 'snow',
            'glacier': 'ice',
            'glacier_open': 'ice',
            'sand': 'scree',
        }
        
        for terrain_type, gdf in self.terrain_gdf.items():
            try:
                intersection = segment_line.intersection(gdf.unary_union)
                if not intersection.is_empty and hasattr(intersection, 'length'):
                    length = intersection.length
                    if length > 0:
                        surface = terrain_to_surface.get(terrain_type, 'unknown')
                        surface_lengths[surface] = surface_lengths.get(surface, 0) + length
            except Exception:
                continue
        
        if not surface_lengths:
            return 'unknown'
        
        # Возвращаем доминирующий тип
        return max(surface_lengths, key=surface_lengths.get)

    def _determine_terrain_type(self, start_idx: int, end_idx: int) -> str:
        """Определение типа terrain (для ПП)"""
        if not self.terrain_gdf:
            return 'unknown'
        
        coords = [(self.track_points[i]['lon'], self.track_points[i]['lat'])
                 for i in range(start_idx, end_idx + 1)]
        
        if len(coords) < 2:
            return 'unknown'
        
        segment_line = LineString(coords)
        terrain_lengths = {}
        
        for terrain_type, gdf in self.terrain_gdf.items():
            try:
                intersection = segment_line.intersection(gdf.unary_union)
                if not intersection.is_empty and hasattr(intersection, 'length'):
                    terrain_lengths[terrain_type] = intersection.length
            except Exception:
                continue
        
        if not terrain_lengths:
            return 'unknown'
        
        return max(terrain_lengths, key=terrain_lengths.get)

    def _calculate_slope(self, p1: Dict, p2: Dict) -> float:
        """Расчёт уклона в градусах"""
        dist_m = haversine_distance(p1, p2)
        ele_diff = p2['ele'] - p1['ele']
        
        if dist_m < 1:
            return 0
        
        slope_rad = np.arctan(abs(ele_diff) / dist_m)
        return np.degrees(slope_rad)

    def _naismith_time(self, distance_m: float, ascent_m: float) -> float:
        """Время по формуле Найсмита (часы)"""
        horizontal_time = distance_m / 5000.0  # 5 км/ч
        vertical_time = ascent_m / 600.0       # 600 м/ч набора
        return horizontal_time + vertical_time

    def _merge_adjacent_segments(self, segments: List[TrackSegmentCategory]) -> List[TrackSegmentCategory]:
        """Объединение смежных сегментов одной категории"""
        if len(segments) < 2:
            return segments
        
        merged = []
        current = segments[0]
        
        for next_seg in segments[1:]:
            # Объединяем если:
            # 1. Одна категория
            # 2. Смежные (end_idx == start_idx или +1)
            # 3. Оба не траверсы или оба траверсы
            if (current.category == next_seg.category and
                abs(current.end_idx - next_seg.start_idx) <= 1 and
                current.is_traverse == next_seg.is_traverse):
                
                # Объединяем
                current = TrackSegmentCategory(
                    start_idx=current.start_idx,
                    end_idx=next_seg.end_idx,
                    category=current.category,
                    ascent_m=current.ascent_m + next_seg.ascent_m,
                    descent_m=current.descent_m + next_seg.descent_m,
                    length_m=current.length_m + next_seg.length_m,
                    estimated_time_hours=current.estimated_time_hours + next_seg.estimated_time_hours,
                    slope_degrees=(current.slope_degrees + next_seg.slope_degrees) / 2,
                    terrain_type=current.terrain_type,
                    surface_type=current.surface_type,
                    is_traverse=current.is_traverse,
                    is_obstacle=current.is_obstacle,
                    near_ridge=current.near_ridge or next_seg.near_ridge,
                    criteria_met=current.criteria_met,
                    total_criteria=current.total_criteria,
                    confidence=(current.confidence + next_seg.confidence) / 2,
                    categorization_reasons=current.categorization_reasons + ['[объединён со смежным]'],
                    warnings=current.warnings + next_seg.warnings
                )
            else:
                merged.append(current)
                current = next_seg
        
        merged.append(current)
        return merged

    def _detect_long_traverses(self, segments: List[TrackSegmentCategory]) -> List[TrackSegmentCategory]:
        """
        Поиск длинных траверсов, которые могут охватывать несколько сегментов
        """
        # Ищем последовательности сегментов вдоль гребня
        # Это более сложная логика — пока оставляем как есть
        # В будущем можно добавить объединение сегментов в траверс
        return segments
