# models.py
from dataclasses import dataclass, field
from typing import List, Dict, Optional, Tuple


@dataclass
class TrackPoint:
    """Точка трека из GPX"""
    lat: float
    lon: float
    ele: float = 0.0


@dataclass
class ObstacleDetail:
    """Деталь о локальном или протяженном препятствии"""
    type: str
    name: str
    category: str
    balls: float
    ele: Optional[float] = None
    length_km: Optional[float] = None
    length_m: Optional[float] = None
    score: Optional[float] = None
    geometry: Optional[object] = None


@dataclass
class LPCalculationResult:
    """Результат расчета баллов за локальные препятствия"""
    total_balls: float
    details: List[ObstacleDetail]


@dataclass
class PPCalculationResult:
    """Результат расчета баллов за протяженные препятствия"""
    total_score: float
    details: List[ObstacleDetail]


@dataclass
class RouteScore:
    """Итоговые баллы маршрута"""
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
    G: float
    K_v: float
    A: float
    region_name: str
    lp_details: List[ObstacleDetail] = field(default_factory=list)
    pp_details: List[ObstacleDetail] = field(default_factory=list)


@dataclass
class TrackSegmentCategory:
    """Категория сегмента трека"""
    start_idx: int
    end_idx: int
    category: str
    ascent_m: float
    length_m: float
    estimated_time_hours: float
    slope_degrees: float
    terrain_type: str


@dataclass
class CalculationResults:
    """Полные результаты расчетов для отчета"""
    route_score: RouteScore
    visited_passes: Optional["pd.DataFrame"] = None  # Используем строки для импорта
    visited_peaks: Optional["pd.DataFrame"] = None
    visited_crossings: Optional["pd.DataFrame"] = None
    nearby_passes: Optional["pd.DataFrame"] = None
    nearby_peaks: Optional["pd.DataFrame"] = None
    intersections_gdf: Optional["gpd.GeoDataFrame"] = None
    lp_results: Dict[str, LPCalculationResult] = field(default_factory=dict)
    pp_results: Optional[PPCalculationResult] = None
    total_distance: float = 0.0
    elevation_gain: Tuple[float, float] = (0.0, 0.0)