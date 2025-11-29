# models.py
# -*- coding: utf-8 -*-
"""
Модели данных для анализатора маршрутов
"""

from dataclasses import dataclass, field
from typing import List, Optional, Dict, Any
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
    descent_m: float
    length_m: float
    estimated_time_hours: float
    slope_degrees: float
    terrain_type: str
    surface_type: str  # NEW: grass, rock, snow, ice, etc.
    
    # Флаги и метаданные
    is_traverse: bool = False
    is_obstacle: bool = False
    near_ridge: bool = False
    
    # Fuzzy matching данные
    criteria_met: Dict[str, bool] = field(default_factory=dict)
    total_criteria: int = 0
    confidence: float = 0.0
    
    # Причины присвоения категории (для отчёта)
    categorization_reasons: List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)
    
    def get_confidence_label(self) -> str:
        if self.confidence >= 0.85:
            return "высокая"
        elif self.confidence >= 0.65:
            return "средняя"
        elif self.confidence >= 0.45:
            return "низкая"
        else:
            return "очень низкая (требует проверки)"
    
    def is_counted_obstacle(self) -> bool:
        """Является ли ЛП, которое идёт в зачёт"""
        return self.category != 'н/к' and self.is_obstacle
    
    def get_description(self) -> str:
        """Человекочитаемое описание для карты и отчёта"""
        type_str = "Траверс гребня" if self.is_traverse else "Участок"
        return (f"{type_str} {self.category}: {self.length_m:.0f}м, "
                f"уклон {self.slope_degrees:.1f}°, набор {self.ascent_m:.0f}м, "
                f"поверхность: {self.surface_type}")


@dataclass
class ObstacleDetail:
    """Детализация препятствия (ЛП или ПП)"""
    type: str  # 'pass', 'peak', 'crossing', 'traverse', 'canyon', 'terrain'
    name: str
    category: str
    balls: float = 0
    
    # Геометрические данные
    ele: Optional[float] = None
    length_km: Optional[float] = None
    length_m: Optional[float] = None
    elevation_change: Optional[float] = None
    ball_per_100m: Optional[float] = None
    score: Optional[float] = None
    geometry: Optional[Any] = None
    
    # Метаданные
    is_traverse: bool = False
    is_counted: bool = True  # Идёт ли в зачёт
    confidence: float = 1.0
    source: str = 'osm'  # 'osm', 'gpx_analysis', 'manual'
    
    # Для отчёта
    categorization_reason: str = ''
    warnings: List[str] = field(default_factory=list)


@dataclass
class LPCalculationResult:
    """Результат расчета ЛП одного типа"""
    obstacle_type: str
    total_balls: float
    counted_count: int  # Сколько зачтено
    total_found: int    # Сколько найдено всего
    max_allowed: int    # Максимум по методичке
    details: List[ObstacleDetail] = field(default_factory=list)
    skipped_details: List[ObstacleDetail] = field(default_factory=list)  # Не зачтённые
    
    def get_summary(self) -> Dict:
        """Сводка по категориям"""
        summary = {}
        for detail in self.details:
            key = detail.category
            if key not in summary:
                summary[key] = {'count': 0, 'balls': 0}
            summary[key]['count'] += 1
            summary[key]['balls'] += detail.balls
        return summary


@dataclass
class PPCalculationResult:
    """Результат расчета ПП"""
    total_score: float
    details: List[ObstacleDetail] = field(default_factory=list)
    terrain_breakdown: Dict[str, float] = field(default_factory=dict)  # terrain_type -> km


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
    
    # Детализация
    lp_details: Dict[str, LPCalculationResult] = field(default_factory=dict)
    pp_details: Optional[PPCalculationResult] = None
    
    # Предупреждения и рекомендации
    warnings: List[str] = field(default_factory=list)
    recommendations: List[str] = field(default_factory=list)
    
    # Альтернативные оценки
    alternative_categories: List[Dict] = field(default_factory=list)


@dataclass
class CalculationResults:
    """Полные результаты анализа"""
    route_score: RouteScore
    
    # Зачтённые ЛП
    visited_passes: pd.DataFrame = field(default_factory=pd.DataFrame)
    visited_peaks: pd.DataFrame = field(default_factory=pd.DataFrame)
    visited_crossings: pd.DataFrame = field(default_factory=pd.DataFrame)
    visited_canyons: pd.DataFrame = field(default_factory=pd.DataFrame)
    
    # Найденные, но не зачтённые
    nearby_passes: pd.DataFrame = field(default_factory=pd.DataFrame)
    nearby_peaks: pd.DataFrame = field(default_factory=pd.DataFrame)
    nearby_canyons: pd.DataFrame = field(default_factory=pd.DataFrame)
    
    # Все найденные (для чекбокса "показать все")
    all_passes: pd.DataFrame = field(default_factory=pd.DataFrame)
    all_peaks: pd.DataFrame = field(default_factory=pd.DataFrame)
    all_canyons: pd.DataFrame = field(default_factory=pd.DataFrame)
    
    # Пересечения и сегменты
    intersections_gdf: Optional[gpd.GeoDataFrame] = None
    terrain_polygons_gdf: Optional[gpd.GeoDataFrame] = None  # NEW: полигоны terrain
    categorized_segments: List[TrackSegmentCategory] = field(default_factory=list)
    
    # Детализация по типам ЛП
    lp_results: Dict[str, LPCalculationResult] = field(default_factory=dict)
    pp_results: Optional[PPCalculationResult] = None
    
    # Общие метрики
    total_distance: float = 0.0
    elevation_gain: tuple = (0.0, 0.0)
