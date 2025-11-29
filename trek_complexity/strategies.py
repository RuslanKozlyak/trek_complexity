# strategies.py
# -*- coding: utf-8 -*-
"""
Стратегии расчета локальных препятствий (паттерн Strategy)
ИСПРАВЛЕНО: учёт max_count, сортировка по сложности
"""

from abc import ABC, abstractmethod
from typing import List, Dict, Optional, Tuple
import pandas as pd
import geopandas as gpd

from .models import LPCalculationResult, ObstacleDetail
from .constants import TABLE_2_LP


class ObstacleStrategy(ABC):
    """Базовый класс для стратегий расчета препятствий"""

    @abstractmethod
    def get_obstacle_type(self) -> str:
        pass

    def calculate_balls(self, 
                       obstacles: gpd.GeoDataFrame,
                       preliminary_category: int,
                       track_points: Optional[List[Dict]] = None) -> LPCalculationResult:
        """
        Расчёт баллов с учётом max_count из Таблицы 2
        
        ВАЖНО: выбираем наиболее сложные препятствия в пределах лимита!
        """
        if obstacles is None or obstacles.empty:
            return LPCalculationResult(
                obstacle_type=self.get_obstacle_type(),
                total_balls=0,
                counted_count=0,
                total_found=0,
                max_allowed=0,
                details=[],
                skipped_details=[]
            )
        
        # Группируем по категориям
        by_category = self._group_by_category(obstacles)
        
        details = []
        skipped = []
        total_balls = 0
        total_found = len(obstacles)
        total_counted = 0
        total_max_allowed = 0
        
        # Обрабатываем от сложной категории к простой
        for cat in self._get_categories_sorted():
            if cat not in by_category:
                continue
            
            obstacle_list = by_category[cat]
            
            if cat not in TABLE_2_LP.get(self.get_obstacle_type(), {}):
                continue
            
            table_entry = TABLE_2_LP[self.get_obstacle_type()][cat]
            max_count = table_entry['max_count'].get(preliminary_category, 0)
            ball = table_entry['ball']
            
            total_max_allowed += max_count
            
            # Сортируем по сложности (высота, длина и т.д.)
            sorted_obstacles = self._sort_by_difficulty(obstacle_list, track_points)
            
            # Берём только max_count лучших
            counted = sorted_obstacles[:max_count]
            not_counted = sorted_obstacles[max_count:]
            
            for obs in counted:
                detail = self._create_detail(obs, cat, ball)
                detail.is_counted = True
                detail.categorization_reason = f"Зачтено: {cat}, {ball} баллов (лимит {max_count})"
                details.append(detail)
                total_balls += ball
                total_counted += 1
            
            for obs in not_counted:
                detail = self._create_detail(obs, cat, ball)
                detail.is_counted = False
                detail.categorization_reason = f"НЕ зачтено: превышен лимит {max_count} для {cat}"
                detail.balls = 0
                skipped.append(detail)
        
        return LPCalculationResult(
            obstacle_type=self.get_obstacle_type(),
            total_balls=total_balls,
            counted_count=total_counted,
            total_found=total_found,
            max_allowed=total_max_allowed,
            details=details,
            skipped_details=skipped
        )

    def _group_by_category(self, obstacles: gpd.GeoDataFrame) -> Dict[str, List]:
        """Группировка по категориям"""
        by_category = {}
        
        for idx, row in obstacles.iterrows():
            raw_cat = row.get('category')
            
            if pd.isna(raw_cat) or raw_cat is None:
                raw_cat = (
                    row.get('cat') or
                    row.get('difficulty') or
                    row.get('climbing:grade') or
                    row.get('sac_scale') or
                    'н/к'
                )
            
            cat = self._normalize_category(str(raw_cat))
            by_category.setdefault(cat, []).append(row)
        
        return by_category

    def _normalize_category(self, cat: str) -> str:
        """Нормализация категории"""
        cat_upper = str(cat).upper().strip()
        
        if cat_upper in ['Н/К', 'НК', 'N/K', 'NC', '']:
            return 'н/к'
        
        # Преобразуем кириллицу/латиницу
        replacements = {
            'А': 'А', 'A': 'А',
            'Б': 'Б', 'B': 'Б',
        }
        for old, new in replacements.items():
            cat_upper = cat_upper.replace(old, new)
        
        # Проверяем формат
        if cat_upper in ['1А', '1Б', '2А', '2Б', '3А', '3Б']:
            return cat_upper
        
        return 'н/к'

    def _get_categories_sorted(self) -> List[str]:
        """Категории от сложной к простой"""
        return ['3Б', '3А', '2Б', '2А', '1Б', '1А', 'н/к']

    @abstractmethod
    def _get_categories(self) -> List[str]:
        pass

    @abstractmethod
    def _sort_by_difficulty(self, obstacles: List, track_points: Optional[List[Dict]]) -> List:
        """Сортировка по сложности (для выбора лучших)"""
        pass

    @abstractmethod
    def _create_detail(self, obs: Dict, cat: str, ball: float) -> ObstacleDetail:
        pass


class PassStrategy(ObstacleStrategy):
    """Стратегия для перевалов"""

    def get_obstacle_type(self) -> str:
        return 'pass'

    def _get_categories(self) -> List[str]:
        return ['н/к', '1А', '1Б', '2А', '2Б', '3А', '3Б']

    def _sort_by_difficulty(self, obstacles: List, track_points=None) -> List:
        """Сортируем по высоте (выше = сложнее)"""
        def get_ele(obs):
            ele = obs.get('ele')
            return float(ele) if ele and not pd.isna(ele) else 0
        
        return sorted(obstacles, key=get_ele, reverse=True)

    def _create_detail(self, obs, cat: str, ball: float) -> ObstacleDetail:
        ele = obs.get('ele')
        return ObstacleDetail(
            type='pass',
            name=obs.get('name', 'Перевал'),
            category=cat,
            ele=float(ele) if ele and not pd.isna(ele) else None,
            balls=ball,
            geometry=obs.get('geometry'),
            source='osm'
        )


class PeakStrategy(ObstacleStrategy):
    """Стратегия для вершин"""

    def get_obstacle_type(self) -> str:
        return 'peak'

    def _get_categories(self) -> List[str]:
        return ['н/к', '1А', '1Б', '2А', '2Б']

    def _sort_by_difficulty(self, obstacles: List, track_points=None) -> List:
        """Сортируем по высоте И превышению над треком"""
        min_track_ele = 0
        if track_points:
            min_track_ele = min(p['ele'] for p in track_points)
        
        def get_difficulty(obs):
            ele = obs.get('ele')
            if ele and not pd.isna(ele):
                ele = float(ele)
                # Превышение над минимумом трека
                gain = ele - min_track_ele
                return gain
            return 0
        
        return sorted(obstacles, key=get_difficulty, reverse=True)

    def _create_detail(self, obs, cat: str, ball: float) -> ObstacleDetail:
        ele = obs.get('ele')
        return ObstacleDetail(
            type='peak',
            name=obs.get('name', 'Вершина'),
            category=cat,
            ele=float(ele) if ele and not pd.isna(ele) else None,
            balls=ball,
            geometry=obs.get('geometry'),
            source='osm'
        )


class CrossingStrategy(ObstacleStrategy):
    """Стратегия для переправ с автокатегоризацией по ширине"""

    def get_obstacle_type(self) -> str:
        return 'crossing'

    def _get_categories(self) -> List[str]:
        return ['н/к', '1А', '1Б', '2А', '2Б']

    def _group_by_category(self, obstacles: gpd.GeoDataFrame) -> Dict[str, List]:
        """Переопределяем с автокатегоризацией по ширине"""
        by_category = {}
        
        for idx, row in obstacles.iterrows():
            raw_cat = row.get('category') or row.get('difficulty') or row.get('ford')
            
            if raw_cat and not pd.isna(raw_cat):
                cat = self._normalize_category(str(raw_cat))
            else:
                # Автокатегоризация по ширине
                width_str = row.get('width')
                intermittent = row.get('intermittent') == 'yes'
                waterway = row.get('waterway', '')
                
                try:
                    width = float(width_str) if width_str else None
                except (ValueError, TypeError):
                    width = None
                
                if intermittent or waterway in ['ditch', 'drain']:
                    cat = 'н/к'
                elif width is None:
                    cat = '1А'  # консервативно
                elif width < 5:
                    cat = 'н/к'
                elif width < 10:
                    cat = '1А'
                elif width < 25:
                    cat = '1Б'
                elif width < 50:
                    cat = '2А'
                else:
                    cat = '2Б'
            
            by_category.setdefault(cat, []).append(row)
        
        return by_category

    def _sort_by_difficulty(self, obstacles: List, track_points=None) -> List:
        """Сортируем по ширине реки"""
        def get_width(obs):
            width = obs.get('width')
            try:
                return float(width) if width else 0
            except:
                return 0
        
        return sorted(obstacles, key=get_width, reverse=True)

    def _create_detail(self, obs, cat: str, ball: float) -> ObstacleDetail:
        name = obs.get('name', 'Река')
        return ObstacleDetail(
            type='crossing',
            name=f"Переправа через {name}",
            category=cat,
            balls=ball,
            geometry=obs.get('geometry'),
            source='osm'
        )


class TraverseStrategy(ObstacleStrategy):
    """Стратегия для траверсов гребней"""

    def get_obstacle_type(self) -> str:
        return 'traverse'

    def _get_categories(self) -> List[str]:
        return ['н/к', '1А', '1Б', '2А', '2Б']

    def _sort_by_difficulty(self, obstacles: List, track_points=None) -> List:
        """Сортируем по длине и перепаду высот"""
        def get_difficulty(obs):
            length = obs.get('length_km', 0) or 0
            elevation = obs.get('elevation_change', 0) or 0
            return length * 10 + elevation / 100
        
        return sorted(obstacles, key=get_difficulty, reverse=True)

    def _create_detail(self, obs, cat: str, ball: float) -> ObstacleDetail:
        return ObstacleDetail(
            type='traverse',
            name=obs.get('name', 'Траверс гребня'),
            category=cat,
            length_km=obs.get('length_km'),
            elevation_change=obs.get('elevation_change'),
            balls=ball,
            is_traverse=True,
            geometry=obs.get('geometry'),
            source='gpx_analysis'
        )


class CanyonStrategy(ObstacleStrategy):
    """Стратегия для каньонов"""

    def get_obstacle_type(self) -> str:
        return 'canyon'

    def _get_categories(self) -> List[str]:
        return ['н/к', '1А', '1Б', '2А', '2Б']

    def _sort_by_difficulty(self, obstacles: List, track_points=None) -> List:
        """Сортируем по длине"""
        def get_length(obs):
            if hasattr(obs, 'geometry') and hasattr(obs.geometry, 'length'):
                return obs.geometry.length * 111000
            return 0
        
        return sorted(obstacles, key=get_length, reverse=True)

    def _create_detail(self, obs, cat: str, ball: float) -> ObstacleDetail:
        length_m = None
        if hasattr(obs, 'geometry') and hasattr(obs.geometry, 'length'):
            length_m = obs.geometry.length * 111000
        
        return ObstacleDetail(
            type='canyon',
            name=obs.get('name', 'Каньон'),
            category=cat,
            length_m=length_m,
            balls=ball,
            geometry=obs.get('geometry'),
            source='osm'
        )


class WaterRouteStrategy(ObstacleStrategy):
    """Стратегия для водных участков (сплав)"""

    def get_obstacle_type(self) -> str:
        return 'water_route'

    def _get_categories(self) -> List[str]:
        return ['н/к', '1 к.т.', '2 к.т.', '3 к.т.', '4 к.т.']

    def _sort_by_difficulty(self, obstacles: List, track_points=None) -> List:
        category_order = {'н/к': 0, '1 к.т.': 1, '2 к.т.': 2, '3 к.т.': 3, '4 к.т.': 4}
        
        def get_difficulty(obs):
            cat = self._normalize_category_water(obs.get('category', 'н/к'))
            return category_order.get(cat, 0)
        
        return sorted(obstacles, key=get_difficulty, reverse=True)

    def _normalize_category_water(self, cat: str) -> str:
        cat_str = str(cat).strip().lower()
        if 'н/к' in cat_str or 'nc' in cat_str:
            return 'н/к'
        elif '1' in cat_str:
            return '1 к.т.'
        elif '2' in cat_str:
            return '2 к.т.'
        elif '3' in cat_str:
            return '3 к.т.'
        elif '4' in cat_str:
            return '4 к.т.'
        return 'н/к'

    def _create_detail(self, obs, cat: str, ball: float) -> ObstacleDetail:
        balls_map = {'н/к': 4, '1 к.т.': 8, '2 к.т.': 16, '3 к.т.': 28, '4 к.т.': 40}
        actual_ball = balls_map.get(cat, 0)
        
        return ObstacleDetail(
            type='water_route',
            name=obs.get('name', 'Водный участок'),
            category=cat,
            length_km=obs.get('length_km'),
            balls=actual_ball,
            geometry=obs.get('geometry'),
            source='osm'
        )
