# utils.py (исправленный)
import numpy as np
from shapely.geometry import Point, LineString
import geopandas as gpd
from typing import List, Dict, Tuple
from difflib import SequenceMatcher
# utils.py — исправленная и надёжная версия
import geopandas as gpd
import pandas as pd
from shapely.geometry import LineString
from typing import Tuple, List, Optional
from difflib import SequenceMatcher


def haversine_distance(p1: Dict, p2: Dict) -> float:
    """Расстояние по формуле Haversine (метры)"""
    lat1, lon1 = np.radians(p1["lat"]), np.radians(p1["lon"])
    lat2, lon2 = np.radians(p2["lat"]), np.radians(p2["lon"])

    dlat = lat2 - lat1
    dlon = lon2 - lon1

    a = np.sin(dlat/2)**2 + np.cos(lat1) * np.cos(lat2) * np.sin(dlon/2)**2
    c = 2 * np.arcsin(np.sqrt(a))

    return 6371000 * c


def calculate_total_distance(track_points: List[Dict]) -> float:
    """Расчет общей длины трека (км)"""
    total_dist = 0.0
    for i in range(1, len(track_points)):
        total_dist += haversine_distance(track_points[i-1], track_points[i])
    return total_dist / 1000.0


def calculate_elevation_gain(track_points: List[Dict]) -> Tuple[float, float]:
    """Расчет набора и сброса высоты"""
    ascent = descent = 0.0
    for i in range(1, len(track_points)):
        delta = track_points[i]["ele"] - track_points[i-1]["ele"]
        if delta > 0:
            ascent += delta
        else:
            descent -= delta
    return ascent, descent


def extract_category(name: str) -> str:
    """Извлечение категории из названия"""
    import re
    match = re.search(r'(\d[АБ*])', name.upper())
    return match.group(1) if match else "н/к"


def bbox_buffer(track_line: LineString, buffer_km: float) -> str:
    """Расчет bounding box с буфером (км)"""
    minx, miny, maxx, maxy = track_line.bounds
    earth_radius_km = 6371

    lat_buffer = (buffer_km / earth_radius_km) * (180 / np.pi)
    lon_buffer = lat_buffer / np.cos(np.radians((miny + maxy) / 2))

    return f"{miny - lat_buffer},{minx - lon_buffer},{maxy + lat_buffer},{maxx + lon_buffer}"




def find_closest_obstacles(
    track_line: LineString,
    gdf: gpd.GeoDataFrame,
    zachet_radius_km: float,
    display_radius_km: float,
    counted_names: Optional[List[str]] = None
) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """
    Безопасный поиск препятствий.
    Работает даже с пустыми gdf.
    """
    if gdf is None or gdf.empty:
        empty_df = pd.DataFrame(columns=['name', 'ele', 'category', 'geometry', 'distance_m'])
        return empty_df, empty_df

    # Защита от NaN в геометрии
    gdf = gdf[~gdf.geometry.is_empty & gdf.geometry.notna()].copy()
    if gdf.empty:
        empty_df = pd.DataFrame(columns=['name', 'ele', 'category', 'geometry', 'distance_m'])
        return empty_df, empty_df

    try:
        # Попытка определить UTM зону
        utm_crs = gdf.estimate_utm_crs()
    except Exception:
        # Если не получилось — берём среднюю широту/долготу трека
        center_lon = track_line.centroid.x
        center_lat = track_line.centroid.y
        zone = int((center_lon + 180) / 6) + 1
        utm_crs = f"EPSG:326{zone}" if center_lat >= 0 else f"EPSG:327{zone}"

    gdf_utm = gdf.to_crs(utm_crs)
    track_utm = gpd.GeoDataFrame(geometry=[track_line], crs="EPSG:4326").to_crs(utm_crs)

    # Буферы в метрах
    buffer_zachet = track_utm.buffer(zachet_radius_km * 1000).unary_union
    buffer_display = track_utm.buffer(display_radius_km * 1000).unary_union

    # Все в зоне отображения
    nearby_full = gdf_utm[gdf_utm.intersects(buffer_display)].copy()
    if nearby_full.empty:
        empty_df = pd.DataFrame(columns=['name', 'ele', 'category', 'geometry', 'distance_m'])
        return empty_df, empty_df

    nearby_full["distance_m"] = nearby_full.distance(track_utm.geometry[0])

    # Зачтённые — в зоне зачёта
    visited = nearby_full[nearby_full.intersects(buffer_zachet)].copy()

    # Фильтр по именам (если указаны)
    if counted_names:
        def matches_name(name):
            if pd.isna(name): return False
            return any(SequenceMatcher(None, str(name).lower(), c.lower()).ratio() > 0.8 for c in counted_names)
        visited = visited[visited["name"].apply(matches_name)]

    # Остальные — просто рядом
    nearby = nearby_full[~nearby_full.index.isin(visited.index)]

    # Возврат в WGS84
    visited = visited.to_crs("EPSG:4326") if not visited.empty else visited
    nearby = nearby.to_crs("EPSG:4326") if not nearby.empty else nearby

    return pd.DataFrame(visited), pd.DataFrame(nearby)