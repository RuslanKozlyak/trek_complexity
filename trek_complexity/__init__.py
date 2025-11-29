# __init__.py
# -*- coding: utf-8 -*-
"""
Hiking Route Complexity Analyzer
Анализатор сложности пешеходных маршрутов по Методике 2023
"""

from .analyzer import HikingComplexityAnalyzer
from .map_generator import MapGenerator
from .report_generator import ReportGenerator
from .models import (
    RouteScore, 
    CalculationResults, 
    TrackSegmentCategory,
    ObstacleDetail,
    LPCalculationResult,
    PPCalculationResult
)
from .constants import (
    TABLE_1_REQUIREMENTS,
    TABLE_2_LP,
    TABLE_3_REGIONS,
    TABLE_4_AUTONOMY,
    TERRAIN_MAPPING,
    OBSTACLE_CATEGORY_CRITERIA,
    TRAVERSE_CRITERIA,
    CATEGORY_COLORS
)

__version__ = "2.0.0"
__all__ = [
    'HikingComplexityAnalyzer',
    'MapGenerator',
    'ReportGenerator',
    'RouteScore',
    'CalculationResults',
    'TrackSegmentCategory',
]
