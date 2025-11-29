# utils.py
# -*- coding: utf-8 -*-
"""
Вспомогательные функции
"""

import numpy as np
import pandas as pd
import geopandas as gpd
from shapely.geometry import LineString, Point
from typing import List, Dict, Tuple, Optional
from difflib import SequenceMatcher


def haversine_distance(p1: Dict, p2: Dict) -> float:
    """Расстояние между двумя точками (метры)"""
    lat1, lon1 = np.radians(p1["lat"]), np.radians(p1["lon"])
    lat2, lon2 = np.radians(p2["lat"]), np.radians(p2["lon"])

    dlat = lat2 - lat1
    dlon = lon2 - lon1

    a = np.sin(dlat/2)**2 + np.cos(lat1) * np.cos(lat2) * np.sin(dlon/2)**2
    c = 2 * np.arcsin(np.sqrt(a))

    return 6371000 * c  # метры


def calculate_total_distance(track_points: List[Dict]) -> float:
    """Общая длина трека (км)"""
    total = 0.0
    for i in range(1, len(track_points)):
        total += haversine_distance(track_points[i-1], track_points[i])
    return total / 1000.0


def calculate_elevation_gain(track_points: List[Dict]) -> Tuple[float, float]:
    """Набор и сброс высоты (метры)"""
    ascent = descent = 0.0
    for i in range(1, len(track_points)):
        delta = track_points[i]["ele"] - track_points[i-1]["ele"]
        if delta > 0:
            ascent += delta
        else:
            descent -= delta
    return ascent, descent


def bbox_buffer(track_line: LineString, buffer_km: float) -> str:
    """Bounding box с буфером для Overpass"""
    minx, miny, maxx, maxy = track_line.bounds
    
    lat_buffer = (buffer_km / 6371) * (180 / np.pi)
    lon_buffer = lat_buffer / np.cos(np.radians((miny + maxy) / 2))

    return f"{miny - lat_buffer},{minx - lon_buffer},{maxy + lat_buffer},{maxx + lon_buffer}"


def extract_category(name: str) -> str:
    """Извлечение категории из названия"""
    import re
    
    # Ищем паттерны типа "1А", "2Б", "н/к"
    match = re.search(r'(\d[АБаб])', name, re.IGNORECASE)
    if match:
        return match.group(1).upper().replace('А', 'А').replace('Б', 'Б')
    
    if 'н/к' in name.lower() or 'n/k' in name.lower():
        return 'н/к'
    
    return 'н/к'


def find_closest_obstacles(
    track_line: LineString,
    gdf: gpd.GeoDataFrame,
    zachet_radius_km: float,
    display_radius_km: float,
    counted_names: Optional[List[str]] = None
) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """
    Поиск препятствий в зонах зачёта и отображения
    
    Returns:
        (visited, nearby) - зачтённые и близкие препятствия
    """
    empty_df = pd.DataFrame(columns=['name', 'ele', 'category', 'geometry', 'distance_m'])
    
    if gdf is None or gdf.empty:
        return empty_df, empty_df

    # Убираем невалидные геометрии
    gdf = gdf[~gdf.geometry.is_empty & gdf.geometry.notna()].copy()
    if gdf.empty:
        return empty_df, empty_df

    # Определяем UTM
    try:
        utm_crs = gdf.estimate_utm_crs()
    except Exception:
        center_lon = track_line.centroid.x
        center_lat = track_line.centroid.y
        zone = int((center_lon + 180) / 6) + 1
        utm_crs = f"EPSG:326{zone}" if center_lat >= 0 else f"EPSG:327{zone}"

    gdf_utm = gdf.to_crs(utm_crs)
    track_utm = gpd.GeoDataFrame(geometry=[track_line], crs="EPSG:4326").to_crs(utm_crs)

    # Буферы
    buffer_zachet = track_utm.buffer(zachet_radius_km * 1000).unary_union
    buffer_display = track_utm.buffer(display_radius_km * 1000).unary_union

    # Все в зоне отображения
    nearby_full = gdf_utm[gdf_utm.intersects(buffer_display)].copy()
    if nearby_full.empty:
        return empty_df, empty_df

    nearby_full["distance_m"] = nearby_full.distance(track_utm.geometry[0])

    # Зачтённые
    visited = nearby_full[nearby_full.intersects(buffer_zachet)].copy()

    # Фильтр по именам
    if counted_names:
        def matches_name(name):
            if pd.isna(name):
                return False
            return any(
                SequenceMatcher(None, str(name).lower(), c.lower()).ratio() > 0.8 
                for c in counted_names
            )
        visited = visited[visited["name"].apply(matches_name)]

    # Остальные
    nearby = nearby_full[~nearby_full.index.isin(visited.index)]

    # Возврат в WGS84
    if not visited.empty:
        visited = visited.to_crs("EPSG:4326")
    if not nearby.empty:
        nearby = nearby.to_crs("EPSG:4326")

    return pd.DataFrame(visited), pd.DataFrame(nearby)


def format_duration(hours: float) -> str:
    """Форматирование времени"""
    if hours < 1:
        return f"{int(hours * 60)} мин"
    elif hours < 24:
        h = int(hours)
        m = int((hours - h) * 60)
        return f"{h}ч {m}мин" if m > 0 else f"{h}ч"
    else:
        d = int(hours / 24)
        h = int(hours % 24)
        return f"{d}д {h}ч"
