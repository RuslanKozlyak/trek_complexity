# map_generator.py
# -*- coding: utf-8 -*-
"""
Генератор интерактивной карты маршрута
ОБНОВЛЕНО: terrain полигоны, чекбокс "показать все", подробные popup
"""

import folium
import numpy as np
import geopandas as gpd
from shapely.geometry import Point, LineString
from typing import Optional

from .constants import TERRAIN_MAPPING, CATEGORY_COLORS, OBSTACLE_CATEGORY_CRITERIA


class MapGenerator:
    """Генератор интерактивной карты"""

    def __init__(self, analyzer):
        self.analyzer = analyzer

    def create_map(self, show_all_obstacles: bool = False) -> folium.Map:
        """
        Создание карты
        
        Args:
            show_all_obstacles: показывать ВСЕ найденные препятствия (не только зачтённые)
        """
        if not self.analyzer.track_points:
            raise ValueError("Сначала загрузите GPX")

        center = [
            np.mean([p["lat"] for p in self.analyzer.track_points]),
            np.mean([p["lon"] for p in self.analyzer.track_points])
        ]

        m = folium.Map(location=center, zoom_start=11, tiles=None)
        
        # Базовые слои
        folium.TileLayer('openstreetmap', name='OSM').add_to(m)
        folium.TileLayer(
            'https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}',
            attr='Esri', name='Спутник'
        ).add_to(m)
        folium.TileLayer(
            'https://{s}.tile.opentopomap.org/{z}/{x}/{y}.png',
            attr='OpenTopoMap', name='Топо'
        ).add_to(m)

        # === СЛОИ ===
        self._add_buffers(m)
        self._add_track_gradient(m)
        self._add_terrain_polygons(m)  # NEW: полигоны terrain
        self._add_terrain_intersections(m)
        self._add_categorized_segments(m)
        self._add_passes(m, show_all_obstacles)
        self._add_peaks(m, show_all_obstacles)
        self._add_canyons(m, show_all_obstacles)
        self._add_crossings(m)
        self._add_rivers(m)
        self._add_ridges(m)

        if self.analyzer.scores:
            self._add_legend(m)

        folium.LayerControl(collapsed=False).add_to(m)
        return m

    def _add_buffers(self, m: folium.Map):
        """Буферные зоны"""
        try:
            track_gdf = gpd.GeoDataFrame(
                geometry=[self.analyzer.track_line], crs="EPSG:4326"
            )
            utm_crs = track_gdf.estimate_utm_crs()
            track_utm = track_gdf.to_crs(utm_crs)
        except Exception:
            center_lon = self.analyzer.track_line.centroid.x
            zone = int((center_lon + 180) / 6) + 1
            utm_crs = f"EPSG:326{zone}"
            track_utm = gpd.GeoDataFrame(
                geometry=[self.analyzer.track_line], crs="EPSG:4326"
            ).to_crs(utm_crs)

        z_m = self.analyzer.zachet_radius_km * 1000
        d_m = self.analyzer.display_radius_km * 1000

        buf_z = track_utm.buffer(z_m).to_crs("EPSG:4326").unary_union
        buf_d = track_utm.buffer(d_m).to_crs("EPSG:4326").unary_union

        # Зона зачёта
        zachet_layer = folium.FeatureGroup(
            name=f"✅ Зона зачёта (±{self.analyzer.zachet_radius_km} км)", show=True
        )
        folium.GeoJson(
            buf_z,
            style_function=lambda x: {
                'fillColor': '#00ff00', 'color': '#00ff00',
                'weight': 2, 'fillOpacity': 0.1
            },
            tooltip=f"Зона зачёта ЛП: ±{self.analyzer.zachet_radius_km} км"
        ).add_to(zachet_layer)
        zachet_layer.add_to(m)

        # Зона отображения
        display_layer = folium.FeatureGroup(
            name=f"👁 Зона отображения (±{self.analyzer.display_radius_km} км)", show=False
        )
        folium.GeoJson(
            buf_d,
            style_function=lambda x: {
                'fillColor': '#ffa500', 'color': '#ffa500',
                'weight': 2, 'fillOpacity': 0.05
            },
            tooltip=f"Зона отображения: ±{self.analyzer.display_radius_km} км"
        ).add_to(display_layer)
        display_layer.add_to(m)

    def _add_track_gradient(self, m: folium.Map):
        """Трек с градиентом высоты"""
        track_layer = folium.FeatureGroup(name='🥾 Маршрут', show=True)
        
        coords = [[p['lat'], p['lon']] for p in self.analyzer.track_points]
        
        # Простая версия — один цвет
        folium.PolyLine(
            coords, color='blue', weight=4, opacity=0.8
        ).add_to(track_layer)
        
        # Маркеры начала и конца
        folium.Marker(
            coords[0],
            icon=folium.Icon(color='green', icon='play', prefix='fa'),
            popup='Старт'
        ).add_to(track_layer)
        
        folium.Marker(
            coords[-1],
            icon=folium.Icon(color='red', icon='stop', prefix='fa'),
            popup='Финиш'
        ).add_to(track_layer)
        
        track_layer.add_to(m)

    def _add_terrain_polygons(self, m: folium.Map):
        """Полигоны terrain из OSM (ПП)"""
        if not self.analyzer.terrain_gdf:
            return

        terrain_layer = folium.FeatureGroup(name='🌲 Terrain (ПП)', show=False)

        for terrain_type, gdf in self.analyzer.terrain_gdf.items():
            if terrain_type not in TERRAIN_MAPPING:
                continue

            info = TERRAIN_MAPPING[terrain_type]

            for idx, row in gdf.iterrows():
                popup_html = f"""
                <div style="font-family: Arial; font-size: 12px; min-width: 200px;">
                    <b>{info['name']}</b><br>
                    <hr style="margin: 5px 0;">
                    Категория: <b>{info['category']}</b><br>
                    Баллов за 100м: {info['ball_per_100m']}<br>
                    <br>
                    <small><i>Если трек проходит через этот участок,<br>
                    баллы начисляются пропорционально длине</i></small>
                </div>
                """

                try:
                    folium.GeoJson(
                        row.geometry,
                        style_function=lambda x, color=info['color']: {
                            'fillColor': color,
                            'color': 'black',
                            'weight': 1,
                            'fillOpacity': 0.3,
                        },
                        popup=folium.Popup(popup_html, max_width=250),
                        tooltip=info['name']
                    ).add_to(terrain_layer)
                except:
                    pass

        terrain_layer.add_to(m)

    def _add_terrain_intersections(self, m: folium.Map):
        """Пересечения трека с terrain (выделенные участки)"""
        if not self.analyzer.scores or not self.analyzer.scores.pp_details:
            return

        pp_details = self.analyzer.scores.pp_details.details
        if not pp_details:
            return

        intersections_layer = folium.FeatureGroup(name='✅ Трек через terrain', show=True)

        for detail in pp_details:
            if detail.geometry is None:
                continue

            info = TERRAIN_MAPPING.get(detail.type, {})
            color = self._brighten_color(info.get('color', '#FF0000'), 1.3)

            popup_html = f"""
            <div style="font-family: Arial; font-size: 12px; min-width: 220px;">
                <b>📍 Трек через: {detail.name}</b><br>
                <hr style="margin: 5px 0;">
                Категория участка: <b>{detail.category}</b><br>
                Длина: <b>{detail.length_km:.3f} км</b><br>
                Баллов за 100м: {detail.ball_per_100m}<br>
                <b>Начислено: {detail.score:.2f} баллов</b><br>
                <hr>
                <small>Формула: (длина_м / 100) × {detail.ball_per_100m}</small>
            </div>
            """

            try:
                folium.GeoJson(
                    detail.geometry,
                    style_function=lambda x, c=color: {
                        'color': c, 'weight': 8, 'opacity': 0.9
                    },
                    popup=folium.Popup(popup_html, max_width=300),
                    tooltip=f"{detail.name}: {detail.length_km:.2f} км, {detail.score:.1f} б"
                ).add_to(intersections_layer)
            except:
                pass

        intersections_layer.add_to(m)

    def _add_categorized_segments(self, m: folium.Map):
        """Категоризированные участки трека"""
        if not self.analyzer.categorized_segments:
            return

        # Все участки
        all_layer = folium.FeatureGroup(name='📏 Все участки', show=False)
        
        # Только ЛП
        obstacles_layer = folium.FeatureGroup(name='⚠️ Локальные препятствия (участки)', show=True)

        for seg in self.analyzer.categorized_segments:
            coords = [
                [self.analyzer.track_points[i]['lat'], self.analyzer.track_points[i]['lon']]
                for i in range(seg.start_idx, seg.end_idx + 1)
            ]

            color = CATEGORY_COLORS.get(seg.category, '#808080')
            
            # Описание категории из методички
            cat_criteria = OBSTACLE_CATEGORY_CRITERIA.get(seg.category, {})
            
            popup_html = f"""
            <div style="font-family: Arial; font-size: 12px; min-width: 280px;">
                <b>{'🏔️ ТРАВЕРС' if seg.is_traverse else '📍 Участок'} {seg.category}</b>
                <span style="color: {'green' if seg.confidence > 0.7 else 'orange'}">
                    ({seg.get_confidence_label()})
                </span>
                <hr style="margin: 5px 0;">
                
                <b>Метрики:</b><br>
                • Длина: {seg.length_m:.0f} м ({seg.length_m/1000:.2f} км)<br>
                • Набор высоты: +{seg.ascent_m:.0f} м / -{seg.descent_m:.0f} м<br>
                • Средний уклон: {seg.slope_degrees:.1f}°<br>
                • Расчётное время: {seg.estimated_time_hours:.1f} ч<br>
                • Поверхность: {seg.surface_type}<br>
                {'• <b>Вдоль гребня OSM</b><br>' if seg.near_ridge else ''}
                
                <hr style="margin: 5px 0;">
                <b>Критерии категории {seg.category}:</b><br>
                <small>
                {cat_criteria.get('description', 'Нет описания')}<br><br>
                Уклон: {cat_criteria.get('slope_range', (0, 0))[0]}-{cat_criteria.get('slope_range', (0, 0))[1]}°<br>
                Набор: ≥{cat_criteria.get('min_height_gain', 0)} м<br>
                Поверхности: {', '.join(cat_criteria.get('surface_types', []))}<br>
                Опасность: {cat_criteria.get('danger_level', 'Н/Д')}<br>
                </small>
                
                <hr style="margin: 5px 0;">
                <b>Почему эта категория:</b><br>
                <small>{'<br>'.join(seg.categorization_reasons[:5])}</small>
                
                {f'<hr><b style="color:orange">⚠️ Предупреждения:</b><br><small>{"<br>".join(seg.warnings)}</small>' if seg.warnings else ''}
            </div>
            """

            # В слой "все"
            folium.PolyLine(
                coords,
                color=color,
                weight=4 if seg.category == 'н/к' else 6,
                opacity=0.5 if seg.category == 'н/к' else 0.7,
                popup=folium.Popup(popup_html, max_width=350),
                tooltip=f"{seg.category}: {seg.length_m:.0f}м"
            ).add_to(all_layer)

            # В слой ЛП (только препятствия)
            if seg.is_obstacle:
                folium.PolyLine(
                    coords,
                    color=color,
                    weight=10 if seg.is_traverse else 8,
                    opacity=0.9,
                    popup=folium.Popup(popup_html, max_width=350),
                    tooltip=f"{'Траверс' if seg.is_traverse else 'ЛП'} {seg.category}: {seg.length_m:.0f}м"
                ).add_to(obstacles_layer)

        all_layer.add_to(m)
        obstacles_layer.add_to(m)

    def _add_passes(self, m: folium.Map, show_all: bool):
        """Перевалы"""
        z = self.analyzer.zachet_radius_km

        # Зачтённые
        if not self.analyzer.visited_passes.empty:
            visited_layer = folium.FeatureGroup(name=f'🚩 Перевалы (зачтено)', show=True)
            
            for idx, row in self.analyzer.visited_passes.iterrows():
                ele = row.get('ele', 0) or 0
                cat = row.get('category', 'н/к')
                
                popup_html = f"""
                <div style="font-family: Arial; min-width: 200px;">
                    <b>🚩 {row['name']}</b><br>
                    <hr>
                    Высота: {ele:.0f} м<br>
                    Категория: <b>{cat}</b><br>
                    Статус: <span style="color:green">✓ ЗАЧТЁН</span><br>
                    <small>В радиусе {z} км от трека</small>
                </div>
                """
                
                folium.Marker(
                    [row.geometry.y, row.geometry.x],
                    icon=folium.Icon(color='darkgreen', icon='flag', prefix='fa'),
                    popup=folium.Popup(popup_html, max_width=250)
                ).add_to(visited_layer)
            
            visited_layer.add_to(m)

        # Рядом (не зачтённые)
        if not self.analyzer.nearby_passes.empty:
            nearby_layer = folium.FeatureGroup(name=f'Перевалы рядом', show=False)
            
            for idx, row in self.analyzer.nearby_passes.iterrows():
                ele = row.get('ele', 0) or 0
                dist = row.get('distance_m', 0)
                
                popup_html = f"""
                <div style="font-family: Arial;">
                    <b>{row['name']}</b><br>
                    Высота: {ele:.0f} м<br>
                    Расстояние: {dist:.0f} м<br>
                    <span style="color:orange">Не зачтён (>{z*1000:.0f}м)</span>
                </div>
                """
                
                folium.Marker(
                    [row.geometry.y, row.geometry.x],
                    icon=folium.Icon(color='orange', icon='flag', prefix='fa'),
                    popup=folium.Popup(popup_html, max_width=200)
                ).add_to(nearby_layer)
            
            nearby_layer.add_to(m)

        # Все (по чекбоксу)
        if show_all and not self.analyzer.all_passes.empty:
            all_layer = folium.FeatureGroup(name='🔍 ВСЕ перевалы', show=False)
            
            for idx, row in self.analyzer.all_passes.iterrows():
                folium.CircleMarker(
                    [row.geometry.y, row.geometry.x],
                    radius=5, color='gray', fill=True, fillOpacity=0.5,
                    popup=f"{row['name']}"
                ).add_to(all_layer)
            
            all_layer.add_to(m)

    def _add_peaks(self, m: folium.Map, show_all: bool):
        """Вершины"""
        z = self.analyzer.zachet_radius_km

        if not self.analyzer.visited_peaks.empty:
            visited_layer = folium.FeatureGroup(name='⛰️ Вершины (зачтено)', show=True)
            
            for idx, row in self.analyzer.visited_peaks.iterrows():
                ele = row.get('ele', 0) or 0
                cat = row.get('category', 'н/к')
                
                popup_html = f"""
                <div style="font-family: Arial; min-width: 200px;">
                    <b>⛰️ {row['name']}</b><br>
                    <hr>
                    Высота: {ele:.0f} м<br>
                    Категория: <b>{cat}</b><br>
                    Статус: <span style="color:green">✓ ЗАЧТЕНА</span>
                </div>
                """
                
                folium.Marker(
                    [row.geometry.y, row.geometry.x],
                    icon=folium.Icon(color='darkblue', icon='mountain', prefix='fa'),
                    popup=folium.Popup(popup_html, max_width=250)
                ).add_to(visited_layer)
            
            visited_layer.add_to(m)

        if not self.analyzer.nearby_peaks.empty:
            nearby_layer = folium.FeatureGroup(name='Вершины рядом', show=False)
            
            for idx, row in self.analyzer.nearby_peaks.iterrows():
                ele = row.get('ele', 0) or 0
                dist = row.get('distance_m', 0)
                
                folium.Marker(
                    [row.geometry.y, row.geometry.x],
                    icon=folium.Icon(color='lightblue', icon='mountain', prefix='fa'),
                    popup=f"{row['name']}<br>{ele:.0f}м<br>Расст: {dist:.0f}м"
                ).add_to(nearby_layer)
            
            nearby_layer.add_to(m)

        if show_all and not self.analyzer.all_peaks.empty:
            all_layer = folium.FeatureGroup(name='🔍 ВСЕ вершины', show=False)
            
            for idx, row in self.analyzer.all_peaks.iterrows():
                folium.CircleMarker(
                    [row.geometry.y, row.geometry.x],
                    radius=4, color='blue', fill=True, fillOpacity=0.3,
                    popup=f"{row['name']}"
                ).add_to(all_layer)
            
            all_layer.add_to(m)

    def _add_canyons(self, m: folium.Map, show_all: bool):
        """Каньоны"""
        if not self.analyzer.visited_canyons.empty:
            layer = folium.FeatureGroup(name='🏔️ Каньоны', show=True)
            
            for idx, row in self.analyzer.visited_canyons.iterrows():
                folium.GeoJson(
                    row.geometry,
                    style_function=lambda x: {
                        'color': 'purple', 'weight': 5, 'opacity': 0.8
                    },
                    popup=f"<b>Каньон:</b> {row['name']}"
                ).add_to(layer)
            
            layer.add_to(m)

    def _add_crossings(self, m: folium.Map):
        """Переправы"""
        if self.analyzer.visited_crossings.empty:
            return

        layer = folium.FeatureGroup(name='🌊 Переправы', show=True)
        
        for idx, row in self.analyzer.visited_crossings.iterrows():
            name = row.get('name', 'Река')
            width = row.get('width', 'Н/Д')
            
            # Определяем категорию по ширине
            try:
                w = float(width) if width and width != 'Н/Д' else None
                if w:
                    if w < 5: cat = 'н/к'
                    elif w < 10: cat = '1А'
                    elif w < 25: cat = '1Б'
                    elif w < 50: cat = '2А'
                    else: cat = '2Б'
                else:
                    cat = '1А (предположительно)'
            except:
                cat = 'Н/Д'
            
            popup_html = f"""
            <div style="font-family: Arial; min-width: 180px;">
                <b>🌊 Переправа</b><br>
                <hr>
                Река: {name}<br>
                Ширина: {width} м<br>
                Категория: <b>{cat}</b><br>
                <small>Категория определена по ширине</small>
            </div>
            """
            
            folium.CircleMarker(
                [row.geometry.y, row.geometry.x],
                radius=10, color='red', fill=True,
                fillColor='darkred', fillOpacity=0.9,
                popup=folium.Popup(popup_html, max_width=220)
            ).add_to(layer)
        
        layer.add_to(m)

    def _add_rivers(self, m: folium.Map):
        """Реки (пересекающие трек)"""
        if self.analyzer.rivers_gdf is None or self.analyzer.rivers_gdf.empty:
            return

        intersecting = self.analyzer.rivers_gdf[
            self.analyzer.rivers_gdf.intersects(self.analyzer.track_line)
        ]
        
        if intersecting.empty:
            return

        layer = folium.FeatureGroup(name='💧 Реки', show=False)
        
        for idx, row in intersecting.iterrows():
            folium.GeoJson(
                row.geometry,
                style_function=lambda x: {
                    'color': 'blue', 'weight': 3, 'opacity': 0.6
                },
                popup=f"Река: {row['name']}"
            ).add_to(layer)
        
        layer.add_to(m)

    def _add_ridges(self, m: folium.Map):
        """Гребни из OSM"""
        if self.analyzer.ridges_gdf is None or self.analyzer.ridges_gdf.empty:
            return

        layer = folium.FeatureGroup(name='🏔️ Гребни (OSM)', show=False)
        
        for idx, row in self.analyzer.ridges_gdf.iterrows():
            folium.GeoJson(
                row.geometry,
                style_function=lambda x: {
                    'color': 'brown', 'weight': 2, 'opacity': 0.5,
                    'dashArray': '5, 5'
                },
                popup=f"Гребень: {row['name']}"
            ).add_to(layer)
        
        layer.add_to(m)

    def _add_legend(self, m: folium.Map):
        """Легенда с результатами"""
        scores = self.analyzer.scores
        
        legend_html = f"""
        <div id="route-legend" style="
            position: fixed; 
            top: 10px; 
            left: 50px; 
            width: 340px;
            max-height: 90vh;
            overflow-y: auto;
            background: white; 
            border: 2px solid #333; 
            border-radius: 8px;
            padding: 15px; 
            z-index: 9999; 
            font-family: Arial; 
            font-size: 12px;
            box-shadow: 0 4px 12px rgba(0,0,0,0.3);">
            
            <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 10px;">
                <h4 style="margin: 0; color: #333;">📊 Результат анализа</h4>
                <button onclick="this.parentElement.parentElement.style.display='none'" 
                        style="background: #f44336; color: white; border: none; border-radius: 4px; 
                               padding: 5px 10px; cursor: pointer; font-size: 14px;">✕</button>
            </div>
            
            <div style="background: #e8f5e9; padding: 10px; border-radius: 5px; margin-bottom: 10px;">
                <div style="font-size: 24px; font-weight: bold; color: #2e7d32; text-align: center;">
                    {scores.category} к.с.
                </div>
                <div style="text-align: center; color: #666;">Итоговая категория</div>
            </div>
            
            <table style="width: 100%; border-collapse: collapse; margin-bottom: 10px;">
                <tr style="border-bottom: 1px solid #ddd;">
                    <td style="padding: 5px;">📏 Протяжённость:</td>
                    <td style="padding: 5px; text-align: right;"><b>{scores.L_mar:.2f} км</b></td>
                </tr>
                <tr style="border-bottom: 1px solid #ddd;">
                    <td style="padding: 5px;">⬆️ Набор высоты:</td>
                    <td style="padding: 5px; text-align: right;"><b>+{scores.ascent:.0f} м</b></td>
                </tr>
                <tr style="border-bottom: 1px solid #ddd;">
                    <td style="padding: 5px;">⬇️ Сброс высоты:</td>
                    <td style="padding: 5px; text-align: right;"><b>-{scores.descent:.0f} м</b></td>
                </tr>
            </table>
            
            <div style="background: #fff3e0; padding: 10px; border-radius: 5px; margin-bottom: 10px;">
                <b>Баллы:</b><br>
                <table style="width: 100%;">
                    <tr><td>ЛП (лок. препятствия):</td><td style="text-align: right;">{scores.LP_b:.1f}</td></tr>
                    <tr><td>ПП (протяжённые):</td><td style="text-align: right;">{scores.PP_b:.1f}</td></tr>
                    <tr><td>Р (район):</td><td style="text-align: right;">{scores.R_b:.1f}</td></tr>
                    <tr style="border-top: 1px solid #999; font-weight: bold;">
                        <td>ИТОГО:</td><td style="text-align: right;">{scores.KS_b:.1f}</td>
                    </tr>
                </table>
            </div>
            
            <div style="background: #e3f2fd; padding: 10px; border-radius: 5px; margin-bottom: 10px;">
                <b>Район:</b> {scores.region_name}<br>
                <small>К_т={scores.K_t}, Г={scores.G}, К_в={scores.K_v:.2f}, А={scores.A}</small>
            </div>
            
            {''.join([f'<div style="background: #fff9c4; padding: 8px; border-radius: 5px; margin-bottom: 5px;"><b>⚠️</b> {w}</div>' for w in scores.warnings]) if scores.warnings else ''}
            
            <div style="margin-top: 10px; padding-top: 10px; border-top: 1px solid #ddd;">
                <b>Цвета категорий:</b><br>
                <div style="display: flex; flex-wrap: wrap; gap: 5px; margin-top: 5px;">
                    {''.join([f'<span style="background: {CATEGORY_COLORS[cat]}; padding: 2px 8px; border-radius: 3px; font-size: 11px;">{cat}</span>' for cat in ['н/к', '1А', '1Б', '2А', '2Б', '3А', '3Б']])}
                </div>
            </div>
        </div>
        """
        
        m.get_root().html.add_child(folium.Element(legend_html))

    def _brighten_color(self, hex_color: str, factor: float = 1.3) -> str:
        """Осветление цвета"""
        hex_color = hex_color.lstrip('#')
        r, g, b = tuple(int(hex_color[i:i+2], 16) for i in (0, 2, 4))
        r = min(255, int(r * factor))
        g = min(255, int(g * factor))
        b = min(255, int(b * factor))
        return f'#{r:02x}{g:02x}{b:02x}'
