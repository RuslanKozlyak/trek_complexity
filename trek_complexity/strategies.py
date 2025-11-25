# strategies.py
# -*- coding: utf-8 -*-
"""
Стратегии расчета локальных препятствий (паттерн Strategy)
"""

from abc import ABC, abstractmethod
import pandas as pd
import geopandas as gpd
from .models import LPCalculationResult, ObstacleDetail
from .constants import TABLE_2_LP
from typing import List, Dict, Optional
from .utils import extract_category


class ObstacleStrategy(ABC):
    """Базовый класс для стратегий расчета препятствий"""

    @abstractmethod
    def get_obstacle_type(self) -> str:
        """Тип препятствия"""
        pass

    def calculate_balls(self, obstacles: gpd.GeoDataFrame,
                        preliminary_category: int,
                        track_points: Optional[List[Dict]] = None) -> LPCalculationResult:
        """Базовый расчет баллов с группировкой по категориям"""
        if obstacles.empty:
            return LPCalculationResult(0, [])

        by_category = self._group_by_category(obstacles)

        details = []
        total_balls = 0

        for cat in self._get_categories():
            if cat not in by_category:
                continue

            obstacle_list = by_category[cat]
            if cat not in TABLE_2_LP[self.get_obstacle_type()]:
                continue

            max_count = TABLE_2_LP[self.get_obstacle_type()][cat]['max_count'].get(preliminary_category, 0)
            ball = TABLE_2_LP[self.get_obstacle_type()][cat]['ball']

            counted = self._filter_and_count(obstacle_list, cat, max_count, track_points)

            for obs in counted:
                detail = self._create_detail(obs, cat, ball)
                details.append(detail)
                total_balls += detail.balls

        return LPCalculationResult(total_balls, details)

    # strategies.py — финальная версия БЕЗ логгера, только print()
    def _group_by_category(self, obstacles: gpd.GeoDataFrame) -> Dict[str, List]:
        """Группировка по категориям + вывод в консоль препятствий без категории"""
        if obstacles.empty:
            return {}

        by_category = {}
        missing_category_objects = []

        for idx, row in obstacles.iterrows():
            raw_cat = row.get('category')

            # Если нет категории — пробуем другие теги
            if pd.isna(raw_cat) or raw_cat is None:
                raw_cat = (
                    row.get('cat') or
                    row.get('difficulty') or
                    row.get('climbing:grade') or
                    row.get('sac_scale')
                )

                # Формируем понятное сообщение
                name = row.get('name', f"Без имени (id={idx})")
                ele = row.get('ele', '—')
                if pd.notna(ele) and ele != '—':
                    ele_str = f"{float(ele):.0f} м"
                else:
                    ele_str = "—"
                missing_category_objects.append(f" • {name} (высота: {ele_str})")

            # Нормализуем категорию
            cat = self._normalize_category(str(raw_cat) if raw_cat else 'н/к')
            by_category.setdefault(cat, []).append(row)

        # === КРАСИВЫЙ ВЫВОД В КОНСОЛЬ ===
        if missing_category_objects:
            total = len(obstacles)
            missed = len(missing_category_objects)

            type_names = {
                'pass': 'перевалов',
                'peak': 'вершин',
                'canyon': 'каньонов',
                'traverse': 'траверсов',
                'crossing': 'переправ',
                'water_route': 'водных участков'
            }
            obj_name = type_names.get(self.get_obstacle_type(), 'препятствий')

            print(f"\nВнимание: У {missed}/{total} {obj_name} НЕТ категории сложности!")
            print("   Эти объекты получили «н/к»:")
            for item in missing_category_objects[:15]:
                print(f"   {item}")
            if len(missing_category_objects) > 15:
                print(f"   ... и ещё {len(missing_category_objects) - 15} объектов")
            print()  # пустая строка

        return by_category

    def _normalize_category(self, cat: str) -> str:
        """Нормализация категории"""
        cat_upper = str(cat).upper().strip()
        if cat_upper in ['Н/К', 'НК', 'N/K']:
            return 'н/к'
        return cat_upper

    @abstractmethod
    def _get_categories(self) -> List[str]:
        """Список категорий для типа"""
        pass

    @abstractmethod
    def _filter_and_count(self, obstacle_list: List, cat: str, max_count: int,
                          track_points: Optional[List[Dict]] = None) -> List:
        """Фильтрация и подсчет с учетом специфики типа"""
        pass

    @abstractmethod
    def _create_detail(self, obs: Dict, cat: str, ball: float) -> ObstacleDetail:
        """Создание детали для типа"""
        pass


class PassStrategy(ObstacleStrategy):
    """Стратегия для перевалов (Таблица 2, раздел 2)"""

    def get_obstacle_type(self) -> str:
        return 'pass'

    def _get_categories(self) -> List[str]:
        return ['н/к', '1А', '1Б', '2А', '2Б']

    def _filter_and_count(self, obstacle_list: List, cat: str, max_count: int,
                          track_points: Optional[List[Dict]] = None) -> List:
        return obstacle_list[:max_count]

    def _create_detail(self, obs: Dict, cat: str, ball: float) -> ObstacleDetail:
        return ObstacleDetail(
            type='pass',
            name=obs['name'],
            category=cat,
            ele=obs['ele'],
            balls=ball
        )


class PeakStrategy(ObstacleStrategy):
    """Стратегия для вершин (Таблица 2, раздел 3)"""

    def get_obstacle_type(self) -> str:
        return 'peak'

    def _get_categories(self) -> List[str]:
        return ['н/к', '1А', '1Б', '2А']

    def _filter_and_count(self, obstacle_list: List, cat: str, max_count: int,
                          track_points: Optional[List[Dict]] = None) -> List:
        filtered = []
        if cat in ['н/к', '1А'] and track_points:
            min_track_ele = min(p['ele'] for p in track_points)
            for peak in obstacle_list:
                elevation_gain = peak['ele'] - min_track_ele
                if elevation_gain >= 300:
                    filtered.append(peak)
        else:
            filtered = obstacle_list
        return filtered[:max_count]

    def _create_detail(self, obs: Dict, cat: str, ball: float) -> ObstacleDetail:
        return ObstacleDetail(
            type='peak',
            name=obs['name'],
            category=cat,
            ele=obs['ele'],
            balls=ball
        )


class WaterRouteStrategy(ObstacleStrategy):
    """Стратегия для водных участков (Таблица 2, раздел 6)"""

    def get_obstacle_type(self) -> str:
        return 'water_route'

    def _get_categories(self) -> List[str]:
        return ['н/к', '1 к.т.', '2 к.т.', '3 к.т.', '4 к.т.']

    def _filter_and_count(self, obstacle_list: List, cat: str, max_count: int,
                          track_points: Optional[List[Dict]] = None) -> List:
        # Берем только самый сложный
        category_order = {'н/к': 0, '1 к.т.': 1, '2 к.т.': 2, '3 к.т.': 3, '4 к.т.': 4}
        
        max_obstacle = None
        max_category_value = 0

        for obs in obstacle_list:
            obs_cat = self._normalize_category_water(obs['category'])
            cat_value = category_order.get(obs_cat, 0)

            if cat_value > max_category_value:
                max_category_value = cat_value
                max_obstacle = obs

        if max_obstacle:
            length_km = max_obstacle.get('length_km', 0)
            if length_km >= 50:
                return [max_obstacle]
        return []

    def _create_detail(self, obs: Dict, cat: str, ball: float) -> ObstacleDetail:
        balls_map = {'н/к': 4, '1 к.т.': 8, '2 к.т.': 16, '3 к.т.': 28, '4 к.т.': 40}
        ball = balls_map.get(cat, 0)
        return ObstacleDetail(
            type='water_route',
            name=obs['name'],
            category=cat,
            length_km=obs.get('length_km'),
            balls=ball
        )

    def _normalize_category_water(self, cat: str) -> str:
        """Нормализация категории водных участков"""
        cat_str = str(cat).strip()
        if 'н/к' in cat_str.lower():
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
    
# strategies.py — добавь эти классы

class CanyonStrategy(ObstacleStrategy):
    def get_obstacle_type(self) -> str:
        return 'canyon'

    def _get_categories(self) -> List[str]:
        return ['н/к', '1А', '1Б', '2А']

    def _filter_and_count(self, obstacle_list: List, cat: str, max_count: int, track_points=None) -> List:
        filtered = []
        for canyon in obstacle_list:
            # Для н/к и 1А — длина > 200 м
            if hasattr(canyon.geometry, 'length'):
                length_m = canyon.geometry.length * 111000  # грубо в метры
                if cat in ['н/к', '1А'] and length_m < 200:
                    continue
            filtered.append(canyon)
        return filtered[:max_count]

    def _create_detail(self, obs: Dict, cat: str, ball: float) -> ObstacleDetail:
        length_m = obs.geometry.length * 111000 if hasattr(obs.geometry, 'length') else None
        return ObstacleDetail(
            type='canyon',
            name=obs.get('name', 'Каньон'),
            category=cat,
            length_m=length_m,
            balls=ball
        )
# strategies.py — НОВАЯ ВЕРСИЯ CrossingStrategy с автокатегоризацией
class CrossingStrategy(ObstacleStrategy):
    def get_obstacle_type(self) -> str:
        return 'crossing'

    def _get_categories(self) -> List[str]:
        return ['н/к', '1А', '1Б', '2А', '2Б']

    def _filter_and_count(self, obstacle_list: List, cat: str, max_count: int, track_points=None) -> List:
        return obstacle_list[:max_count]

    def _create_detail(self, obs: Dict, cat: str, ball: float) -> ObstacleDetail:
        name = obs.get('name', 'Река без названия')
        return ObstacleDetail(
            type='crossing',
            name=f"Переправа через {name}",
            category=cat,
            balls=ball
        )

    # ← ГЛАВНОЕ: ПЕРЕОПРЕДЕЛЯЕМ _group_by_category ДЛЯ ПЕРЕПРАВ
    def _group_by_category(self, obstacles: gpd.GeoDataFrame) -> Dict[str, List]:
        if obstacles.empty:
            return {}

        by_category = {}
        auto_categorized = 0

        for idx, row in obstacles.iterrows():
            # 1. Пытаемся взять явную категорию
            raw_cat = row.get('category') or row.get('difficulty') or row.get('ford')

            if raw_cat and not pd.isna(raw_cat):
                cat = self._normalize_category(str(raw_cat))
            else:
                # 2. АВТОКАТЕГОРИЗАЦИЯ по ширине и характеру
                width_str = row.get('width')
                intermittent = row.get('intermittent') == 'yes'
                waterway = row.get('waterway', '')

                try:
                    width = float(width_str) if width_str else None
                except:
                    width = None

                if intermittent or waterway in ['ditch', 'drain']:
                    cat = 'н/к'  # пересыхающая или канава
                elif width is None:
                    # Нет ширины → консервативно 1А
                    cat = '1А'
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

                auto_categorized += 1

            by_category.setdefault(cat, []).append(row)

        # Выводим статистику
        total = len(obstacles)
        if auto_categorized > 0:
            print(f"\nПереправы: Автоматически категоризировано {auto_categorized}/{total} "
                  f"({auto_categorized/total*100:.1f}%) по ширине реки")
            print(f"   н/к (<5м): {len(by_category.get('н/к', []))}")
            print(f"   1А (5–10м): {len(by_category.get('1А', []))}")
            print(f"   1Б (10–25м): {len(by_category.get('1Б', []))}")
            print(f"   2А (25–50м): {len(by_category.get('2А', []))}")
            print(f"   2Б (>50м): {len(by_category.get('2Б', []))}\n")

        return by_category
    
# strategies.py
class TraverseStrategy(ObstacleStrategy):
    def get_obstacle_type(self): return 'traverse'

    def _get_categories(self): return ['1А', '1Б', '2А', '2Б', '3А', '3Б']

    def _filter_and_count(self, obstacle_list, cat, max_count, track_points=None):
        # Сортируем по сложности (по перепаду высот)
        sorted_list = sorted(obstacle_list, key=lambda x: x['elevation_change'], reverse=True)
        return sorted_list[:max_count]

    def _create_detail(self, obs, cat, ball):
        return ObstacleDetail(
            type='traverse',
            name=obs['name'],
            category=cat,
            length_km=obs['length_km'],
            elevation_change=obs['elevation_change'],
            balls=ball
        )