# models.py
# -*- coding: utf-8 -*-
"""
Модели данных для анализатора маршрутов
"""

from dataclasses import dataclass, field
from typing import List, Optional, Dict
from shapely.geometry import LineString, Point
import pandas as pd
import geopandas as gpd


@dataclass
class TrackSegmentCategory:
    """Категоризированный участок трека"""
    start_idx: int
    end_idx: int
    category: str
    ascent_m: float
    length_m: float
    estimated_time_hours: float
    slope_degrees: float
    terrain_type: str
    
    # Новые поля для траверсов и fuzzy matching
    is_traverse: bool = False  # Является ли траверсом гребня
    criteria_met: int = 0  # Сколько критериев выполнено
    total_criteria: int = 0  # Всего критериев проверялось
    confidence: float = 0.0  # Уверенность в категории (0-1)
    near_ridge: bool = False  # Близость к гребню OSM
    
    def is_obstacle(self) -> bool:
        """Является ли локальным препятствием"""
        return self.category != 'н/к' and (self.is_traverse or self.length_m >= 100)
    
    def get_confidence_label(self) -> str:
        """Текстовая метка уверенности"""
        if self.confidence >= 0.9:
            return "высокая"
        elif self.confidence >= 0.75:
            return "средняя"
        elif self.confidence >= 0.5:
            return "низкая"
        else:
            return "очень низкая"


@dataclass
class ObstacleDetail:
    """Детализация препятствия"""
    type: str  # 'pass', 'peak', 'crossing', 'traverse', etc.
    name: str
    category: str
    balls: float = 0
    
    # Опциональные поля
    ele: Optional[float] = None
    length_km: Optional[float] = None
    length_m: Optional[float] = None
    elevation_change: Optional[float] = None
    ball_per_100m: Optional[float] = None
    score: Optional[float] = None
    geometry: Optional[object] = None
    
    # Для сегментов-траверсов
    is_traverse: bool = False
    confidence: float = 1.0


@dataclass
class LPCalculationResult:
    """Результат расчета ЛП"""
    total_balls: float
    details: List[ObstacleDetail]
    
    def get_summary(self) -> Dict:
        """Сводка по типам"""
        summary = {}
        for detail in self.details:
            key = f"{detail.type}_{detail.category}"
            summary[key] = summary.get(key, 0) + 1
        return summary


@dataclass
class PPCalculationResult:
    """Результат расчета ПП"""
    total_score: float
    details: List[ObstacleDetail]


@dataclass
class RouteScore:
    """Итоговая оценка маршрута"""
    L_mar: float
    preliminary_category: int
    LP_b: float
    PP_b: float
    R_b: float
    KS_b: float
    category: int
    ascent: float
    descent: float
    K_t: float
    G: int
    K_v: float
    A: float
    region_name: str
    lp_details: List[ObstacleDetail] = field(default_factory=list)
    pp_details: List[ObstacleDetail] = field(default_factory=list)


@dataclass
class CalculationResults:
    """Полные результаты анализа"""
    route_score: RouteScore
    visited_passes: pd.DataFrame
    visited_peaks: pd.DataFrame
    visited_crossings: pd.DataFrame
    nearby_passes: pd.DataFrame
    nearby_peaks: pd.DataFrame
    intersections_gdf: Optional[gpd.GeoDataFrame]
    lp_results: Dict[str, LPCalculationResult]
    pp_results: Optional[PPCalculationResult]
    total_distance: float
    elevation_gain: tuple
    
    # Новые поля
    visited_canyons: pd.DataFrame = None
    nearby_canyons: pd.DataFrame = None
    categorized_segments: List[TrackSegmentCategory] = field(default_factory=list)