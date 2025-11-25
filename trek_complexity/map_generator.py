# map_generator.py
# -*- coding: utf-8 -*-
"""
Генератор интерактивной карты маршрута
С ПОЛНЫМ отображением всех ЛП, terrain и водных объектов
"""

import folium
import numpy as np
import geopandas as gpd
from shapely.geometry import Point
from .constants import TERRAIN_MAPPING
from .categorizer import CATEGORY_CRITERIA


class MapGenerator:
    def __init__(self, analyzer):
        self.analyzer = analyzer

    def create_map(self) -> folium.Map:
        if not self.analyzer.track_points:
            raise ValueError("Сначала загрузите GPX")

        center = [np.mean([p["lat"] for p in self.analyzer.track_points]),
                  np.mean([p["lon"] for p in self.analyzer.track_points])]

        m = folium.Map(location=center, zoom_start=11, tiles=None)
        folium.TileLayer('openstreetmap', name='OSM').add_to(m)
        folium.TileLayer(
            'https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}',
            attr='Esri', name='Спутник'
        ).add_to(m)

        # === 1. БУФЕРЫ ===
        self._add_buffers(m)

        # === 2. ТРЕК ===
        self._add_track_gradient(m)

        # === 3. КАТЕГОРИЗИРОВАННЫЕ СЕГМЕНТЫ (с траверсами!) ===
        self._add_categorized_segments(m)

        # === 4. ЛОКАЛЬНЫЕ ПРЕПЯТСТВИЯ ИЗ OSM ===
        self._add_passes_and_saddles(m)
        self._add_peaks(m)
        self._add_canyons(m)
        self._add_crossings(m)

        # === 5. ВОДНЫЕ ОБЪЕКТЫ (РЕКИ) ===
        self._add_rivers(m)

        # === 6. ГРЕБНИ ИЗ OSM ===
        self._add_ridges(m)

        # === 7. ПРОТЯЖЕННЫЕ ПРЕПЯТСТВИЯ ===
        self._add_terrain(m)  # Все полигоны terrain из OSM
        self._add_terrain_intersections(m)  # Пересечения трека с terrain

        # === 8. ЛЕГЕНДА ===
        if self.analyzer.scores:
            self._add_legend(m)

        folium.LayerControl(collapsed=False).add_to(m)
        return m

    def _add_buffers(self, m):
        """Безопасное создание буферов"""
        try:
            track_utm = gpd.GeoDataFrame(
                geometry=[self.analyzer.track_line],
                crs="EPSG:4326"
            )
            utm_crs = track_utm.estimate_utm_crs()
            track_utm = track_utm.to_crs(utm_crs)
        except Exception as e:
            print(f"estimate_utm_crs() не сработал, используем fallback: {e}")
            center_lon = self.analyzer.track_line.centroid.x
            center_lat = self.analyzer.track_line.centroid.y
            zone = int((center_lon + 180) / 6) + 1
            utm_crs = f"EPSG:326{zone}" if center_lat >= 0 else f"EPSG:327{zone}"
            track_utm = gpd.GeoDataFrame(geometry=[self.analyzer.track_line], crs="EPSG:4326").to_crs(utm_crs)

        z_m = self.analyzer.zachet_radius_km * 1000
        d_m = self.analyzer.display_radius_km * 1000

        buf_z = track_utm.buffer(z_m).to_crs("EPSG:4326").unary_union
        buf_d = track_utm.buffer(d_m).to_crs("EPSG:4326").unary_union

        # Зона зачёта
        folium.Polygon(
            locations=[(y, x) for x, y in buf_z.exterior.coords],
            color="#00ff00", weight=2, fill_color="#00ff00", fill_opacity=0.15,
            tooltip=f"Зона зачёта ЛП: ±{self.analyzer.zachet_radius_km:.1f} км",
            popup=f"<b>Зона зачёта ЛП</b><br>Радиус: {self.analyzer.zachet_radius_km:.1f} км"
        ).add_to(folium.FeatureGroup(name=f"Зона зачёта (±{self.analyzer.zachet_radius_km:.1f} км)", show=True).add_to(m))

        # Зона отображения
        folium.Polygon(
            locations=[(y, x) for x, y in buf_d.exterior.coords],
            color="#ffa500", weight=2, fill_color="#ffa500", fill_opacity=0.08,
            tooltip=f"Зона отображения: ±{self.analyzer.display_radius_km:.1f} км",
            popup=f"<b>Зона отображения</b><br>Радиус: {self.analyzer.display_radius_km:.1f} км"
        ).add_to(folium.FeatureGroup(name=f"Зона отображения (±{self.analyzer.display_radius_km:.1f} км)", show=False).add_to(m))

    def _add_track_gradient(self, m: folium.Map):
        """Трек с градиентом высоты"""
        track_layer = folium.FeatureGroup(name='🥾 Маршрут', show=True)
        gradients = self._calculate_gradient()

        for i in range(1, len(self.analyzer.track_points)):
            p1 = self.analyzer.track_points[i-1]
            p2 = self.analyzer.track_points[i]
            grad = gradients[i]

            if grad > 0.05:
                color, width = '#FF0000', 5
            elif grad > 0.02:
                color, width = '#FF6600', 4
            elif grad > 0:
                color, width = '#FFAA00', 4
            elif grad > -0.02:
                color, width = '#00FF00', 3
            elif grad > -0.05:
                color, width = '#00AAFF', 4
            else:
                color, width = '#0000FF', 5

            folium.PolyLine(
                [[p1["lat"], p1["lon"]], [p2["lat"], p2["lon"]]],
                color=color, weight=width, opacity=0.8
            ).add_to(track_layer)

        track_layer.add_to(m)

    def _add_categorized_segments(self, m: folium.Map):
        """Категоризированные участки с траверсами"""
        if not self.analyzer.categorized_segments:
            return

        category_colors = {
            'н/к': '#D3D3D3',
            '1А': '#FFD700',
            '1Б': '#FFA500',
            '2А': '#FF6347',
            '2Б': '#DC143C',
            '3А': '#8B0000',
            '3Б': '#4B0082',
        }

        # Все участки (включая н/к)
        all_layer = folium.FeatureGroup(name='📏 Все участки', show=False)

        for seg in self.analyzer.categorized_segments:
            coords = [[self.analyzer.track_points[i]['lat'],
                      self.analyzer.track_points[i]['lon']]
                     for i in range(seg.start_idx, seg.end_idx + 1)]

            color = category_colors.get(seg.category, '#808080')
            weight = 4 if seg.category == 'н/к' else 8
            opacity = 0.4 if seg.category == 'н/к' else 0.7

            # Подготовка popup
            segment_type = "Траверс гребня" if seg.is_traverse else "Участок"
            confidence = seg.get_confidence_label()
            
            popup_html = f"""
            <div style="font-family: Arial; font-size: 12px;">
                <b>{'🏔️ ' if seg.is_traverse else '📍 '}{segment_type} {seg.category}</b><br>
                Длина: {seg.length_m:.0f} м<br>
                Набор: {seg.ascent_m:.0f} м<br>
                Уклон: {seg.slope_degrees:.1f}°<br>
                Время: {seg.estimated_time_hours:.1f} ч<br>
                Местность: {seg.terrain_type}<br>
                {'<b>Траверс гребня!</b><br>' if seg.is_traverse else ''}
                Уверенность: {confidence} ({seg.criteria_met}/{seg.total_criteria})<br>
                <hr>
                <small>{CATEGORY_CRITERIA.get(seg.category, {}).get('description', '')}</small>
            </div>
            """

            folium.PolyLine(
                coords,
                color=color,
                weight=weight,
                opacity=opacity,
                popup=folium.Popup(popup_html, max_width=300),
                tooltip=f"{segment_type} {seg.category} ({seg.length_m:.0f}м)"
            ).add_to(all_layer)

        all_layer.add_to(m)

        # Только препятствия (включая траверсы)
        obstacles = [s for s in self.analyzer.categorized_segments if s.is_obstacle()]
        
        if obstacles:
            obstacles_layer = folium.FeatureGroup(name='⚠️ Локальные препятствия', show=True)

            for seg in obstacles:
                coords = [[self.analyzer.track_points[i]['lat'],
                          self.analyzer.track_points[i]['lon']]
                         for i in range(seg.start_idx, seg.end_idx + 1)]

                color = category_colors.get(seg.category, '#FF0000')

                segment_type = "ТРАВЕРС ГРЕБНЯ" if seg.is_traverse else "ЛП"
                
                popup_html = f"""
                <div style="font-family: Arial; font-size: 13px;">
                    <b>{'🏔️' if seg.is_traverse else '🚩'} {segment_type} {seg.category}</b><br>
                    Длина: {seg.length_m:.0f} м ({seg.length_m/1000:.2f} км)<br>
                    Набор: {seg.ascent_m:.0f} м<br>
                    Уклон: {seg.slope_degrees:.1f}°<br>
                    Время: {seg.estimated_time_hours:.1f} ч<br>
                    {'<b>Идёт вдоль гребня!</b><br>' if seg.near_ridge else ''}
                    <hr>
                    <small>{CATEGORY_CRITERIA.get(seg.category, {}).get('description', '')}</small>
                </div>
                """

                folium.PolyLine(
                    coords,
                    color=color,
                    weight=10 if seg.is_traverse else 8,
                    opacity=0.9,
                    popup=folium.Popup(popup_html, max_width=300),
                    tooltip=f"{segment_type} {seg.category} ({seg.length_m:.0f}м)"
                ).add_to(obstacles_layer)

            obstacles_layer.add_to(m)

    def _add_passes_and_saddles(self, m):
        if self.analyzer.passes_gdf is None or self.analyzer.passes_gdf.empty: return
        z = self.analyzer.zachet_radius_km
        d = self.analyzer.display_radius_km

        visited = folium.FeatureGroup(name=f"🚩 Перевалы (зачтено, ±{z:.1f} км)", show=True)
        nearby  = folium.FeatureGroup(name=f"Перевалы рядом (±{d:.1f} км)", show=False)

        for _, row in self.analyzer.visited_passes.iterrows():
            folium.Marker(
                [row.geometry.y, row.geometry.x],
                icon=folium.Icon(color="darkgreen", icon="flag", prefix="fa"),
                popup=folium.Popup(f"<b>{row['name']}</b><br>Перевал зачтён<br>Категория: {row.get('category', 'н/к')}", max_width=300)
            ).add_to(visited)

        for _, row in self.analyzer.nearby_passes.iterrows():
            folium.Marker(
                [row.geometry.y, row.geometry.x],
                icon=folium.Icon(color="orange", icon="info-sign"),
                popup=folium.Popup(f"<b>{row['name']}</b><br>Рядом: {row['distance_m']:.0f} м", max_width=300)
            ).add_to(nearby)

        visited.add_to(m); nearby.add_to(m)

    def _add_peaks(self, m):
        if self.analyzer.peaks_gdf is None or self.analyzer.peaks_gdf.empty: return
        z = self.analyzer.zachet_radius_km
        d = self.analyzer.display_radius_km

        visited = folium.FeatureGroup(name=f"⛰️ Вершины (зачтено, ±{z:.1f} км)", show=True)
        nearby  = folium.FeatureGroup(name=f"Вершины рядом (±{d:.1f} км)", show=False)

        for _, row in self.analyzer.visited_peaks.iterrows():
            ele = float(row['ele'] or 0)
            folium.Marker(
                [row.geometry.y, row.geometry.x],
                icon=folium.Icon(color="darkblue", icon="mountain", prefix="fa"),
                popup=folium.Popup(f"<b>{row['name']}</b><br>Высота: {ele:.0f} м<br>Зачтена", max_width=300)
            ).add_to(visited)

        for _, row in self.analyzer.nearby_peaks.iterrows():
            ele = float(row['ele'] or 0)
            folium.Marker(
                [row.geometry.y, row.geometry.x],
                icon=folium.Icon(color="lightblue", icon="info-sign"),
                popup=folium.Popup(f"<b>{row['name']}</b><br>Высота: {ele:.0f} м<br>{row['distance_m']:.0f} м", max_width=300)
            ).add_to(nearby)

        visited.add_to(m); nearby.add_to(m)

    def _add_canyons(self, m):
        if self.analyzer.canyons_gdf is None or self.analyzer.canyons_gdf.empty: return
        layer = folium.FeatureGroup(name=f"🏔️ Каньоны", show=True)
        for _, row in self.analyzer.canyons_gdf.iterrows():
            folium.PolyLine(
                locations=[(lat, lon) for lon, lat in row.geometry.coords],
                color="purple", weight=5, opacity=0.8,
                popup=folium.Popup(f"<b>Каньон:</b> {row['name']}", max_width=200)
            ).add_to(layer)
        layer.add_to(m)

    def _add_crossings(self, m):
        if not hasattr(self.analyzer, 'visited_crossings') or self.analyzer.visited_crossings.empty: return
        layer = folium.FeatureGroup(name="🌊 Переправы", show=True)
        for _, row in self.analyzer.visited_crossings.iterrows():
            folium.CircleMarker(
                location=[row.geometry.y, row.geometry.x],
                radius=8, color="red", fill_color="darkred", fill_opacity=0.9,
                popup=folium.Popup(f"<b>Переправа</b><br>{row.get('name', 'Река')}", max_width=200)
            ).add_to(layer)
        layer.add_to(m)

    def _add_rivers(self, m):
        """Отображение рек из OSM (с которыми пересекается трек)"""
        if self.analyzer.rivers_gdf is None or self.analyzer.rivers_gdf.empty: return
        
        # Фильтруем только те реки, которые пересекаются с треком
        intersecting_rivers = self.analyzer.rivers_gdf[
            self.analyzer.rivers_gdf.intersects(self.analyzer.track_line)
        ]
        
        if intersecting_rivers.empty: return
        
        layer = folium.FeatureGroup(name="💧 Реки (пересечения)", show=True)
        for _, row in intersecting_rivers.iterrows():
            folium.PolyLine(
                locations=[(lat, lon) for lon, lat in row.geometry.coords],
                color="blue", weight=3, opacity=0.6,
                popup=folium.Popup(f"<b>Река:</b> {row['name']}", max_width=200)
            ).add_to(layer)
        layer.add_to(m)

    def _add_ridges(self, m):
        """Отображение гребней из OSM"""
        if self.analyzer.ridges_gdf is None or self.analyzer.ridges_gdf.empty: return
        
        layer = folium.FeatureGroup(name="🏔️ Гребни (OSM)", show=False)
        for _, row in self.analyzer.ridges_gdf.iterrows():
            folium.PolyLine(
                locations=[(lat, lon) for lon, lat in row.geometry.coords],
                color="brown", weight=2, opacity=0.5, dashArray='5, 5',
                popup=folium.Popup(f"<b>Гребень:</b> {row['name']}", max_width=200)
            ).add_to(layer)
        layer.add_to(m)

    def _add_terrain(self, m: folium.Map):
        """Добавить ВСЕ полигоны terrain из OSM"""
        terrain_layer = folium.FeatureGroup(name='🌳 Рельеф (OSM)', show=False)

        for terrain_type, gdf in self.analyzer.terrain_gdf.items():
            if terrain_type not in TERRAIN_MAPPING:
                continue

            style = TERRAIN_MAPPING[terrain_type]
            terrain_subgroup = folium.FeatureGroup(name=f"{style['name']}", show=True)

            for idx, row in gdf.iterrows():
                popup_html = f"""
                <div style="font-family: Arial; font-size: 12px;">
                    <b>{style['name']}</b><br>
                    <hr style="margin: 5px 0;">
                    Категория: <b>{style['category']}</b><br>
                    Баллов за 100м: {style['ball_per_100m']}<br>
                    Площадь: {row.geometry.area * 111_000 * 111_000:.0f} м²<br>
                    <br>
                    <small><i>Источник: OpenStreetMap</i></small>
                </div>
                """

                folium.GeoJson(
                    row.geometry,
                    style_function=lambda x, color=style['color']: {
                        'fillColor': color,
                        'color': 'black',
                        'weight': 1,
                        'fillOpacity': 0.3,
                        'opacity': 0.8
                    },
                    popup=folium.Popup(popup_html, max_width=250),
                    tooltip=style['name']
                ).add_to(terrain_subgroup)

            terrain_subgroup.add_to(terrain_layer)

        terrain_layer.add_to(m)

    def _add_terrain_intersections(self, m: folium.Map):
        """Пересечения трека с terrain (выделенные участки)"""
        if self.analyzer.intersections_gdf is None or self.analyzer.intersections_gdf.empty:
            return

        intersections_layer = folium.FeatureGroup(name='✓ Трек через рельеф', show=True)

        for idx, row in self.analyzer.intersections_gdf.iterrows():
            osm_type = row['osm_type']
            
            if osm_type not in TERRAIN_MAPPING:
                continue

            terrain_info = TERRAIN_MAPPING[osm_type]
            highlight_color = self._brighten_color(terrain_info['color'], factor=1.4)

            popup_html = f"""
            <div style="font-family: Arial; font-size: 12px;">
                <b>📍 Трек через: {terrain_info['name']}</b><br>
                <hr style="margin: 5px 0;">
                Категория: <b>{row['category']}</b><br>
                Длина участка: <b>{row['length_km']:.3f} км</b><br>
                <b>Баллов: {row['score']:.2f}</b><br>
            </div>
            """

            folium.GeoJson(
                row['geometry'].__geo_interface__,
                style_function=lambda x, c=highlight_color: {
                    'color': c,
                    'weight': 8,
                    'opacity': 0.95,
                    'dashArray': '10, 5'
                },
                popup=folium.Popup(popup_html, max_width=300),
                tooltip=f"{terrain_info['name']}: {row['length_km']:.2f} км"
            ).add_to(intersections_layer)

        intersections_layer.add_to(m)

    def _add_legend(self, m: folium.Map):
        """Скрываемая легенда"""
        legend_html = f"""
        <div id="route-legend" style="
            position: fixed; 
            top: 10px; 
            left: 10px; 
            width: 320px;
            background: white; 
            border: 2px solid grey; 
            border-radius: 5px;
            padding: 15px; 
            z-index: 9999; 
            font-family: Arial; 
            font-size: 12px;
            box-shadow: 0 2px 6px rgba(0,0,0,0.3);">
            
            <div style="display: flex; justify-content: space-between; align-items: center;">
                <h4 style="margin: 0;">📊 Результат анализа</h4>
                <button onclick="document.getElementById('route-legend').style.display='none'" 
                        style="background: none; border: none; font-size: 16px; cursor: pointer;">✖</button>
            </div>
            
            <hr>
            <b>Категория: {self.analyzer.scores.category} к.с.</b><br>
            Протяженность: {self.analyzer.scores.L_mar:.2f} км<br>
            Набор высоты: {self.analyzer.scores.ascent:.0f} м<br>
            <hr>
            ЛП: {self.analyzer.scores.LP_b} балл(ов)<br>
            ПП: {self.analyzer.scores.PP_b:.1f} балл(ов)<br>
            Район (Р): {self.analyzer.scores.R_b:.1f} балл(ов)<br>
            <b>ИТОГО: {self.analyzer.scores.KS_b:.1f} балл(ов)</b>
        </div>
        
        <button id="show-legend-btn" onclick="document.getElementById('route-legend').style.display='block'; this.style.display='none';" 
                style="
                    position: fixed; 
                    top: 10px; 
                    left: 10px; 
                    z-index: 9998; 
                    background: white; 
                    border: 2px solid grey; 
                    border-radius: 5px; 
                    padding: 10px; 
                    cursor: pointer;
                    display: none;
                    box-shadow: 0 2px 6px rgba(0,0,0,0.3);">
            📊 Показать легенду
        </button>
        """
        m.get_root().html.add_child(folium.Element(legend_html))

    def _calculate_gradient(self):
        """Расчет градиента для цветового кодирования трека"""
        gradients = [0.0]

        for i in range(1, len(self.analyzer.track_points)):
            p1 = self.analyzer.track_points[i-1]
            p2 = self.analyzer.track_points[i]

            lat1, lon1 = np.radians(p1["lat"]), np.radians(p1["lon"])
            lat2, lon2 = np.radians(p2["lat"]), np.radians(p2["lon"])

            dlat = lat2 - lat1
            dlon = lon2 - lon1

            a = np.sin(dlat/2)**2 + np.cos(lat1) * np.cos(lat2) * np.sin(dlon/2)**2
            c = 2 * np.arcsin(np.sqrt(a))
            dist_m = 6371000 * c

            ele_diff = p2["ele"] - p1["ele"]
            gradient = ele_diff / dist_m if dist_m > 0 else 0

            gradients.append(gradient)

        return gradients

    def _brighten_color(self, hex_color: str, factor: float = 1.3) -> str:
        """Осветление цвета"""
        hex_color = hex_color.lstrip('#')
        r, g, b = tuple(int(hex_color[i:i+2], 16) for i in (0, 2, 4))

        r = min(255, int(r * factor))
        g = min(255, int(g * factor))
        b = min(255, int(b * factor))

        return f'#{r:02x}{g:02x}{b:02x}'