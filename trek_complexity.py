#=================================================
# КОНСТАНТЫ ИЗ МЕТОДИКИ 2023
# ============================================================================

# Таблица 1: Характеристики маршрута
TABLE_1_REQUIREMENTS = {
    1: {'min_km': 100, 'min_days': 6, 'LP_max': 10, 'PP_max': 12, 'sum_min': 7, 'sum_max': 20},
    2: {'min_km': 120, 'min_days': 8, 'LP_max': 20, 'PP_max': 24, 'sum_min': 21, 'sum_max': 59},
    3: {'min_km': 140, 'min_days': 10, 'LP_max': 40, 'PP_max': 50, 'sum_min': 60, 'sum_max': 94},
    4: {'min_km': 170, 'min_days': 13, 'LP_max': 60, 'PP_max': 70, 'sum_min': 95, 'sum_max': 134},
    5: {'min_km': 210, 'min_days': 16, 'LP_max': 80, 'PP_max': 100, 'sum_min': 135, 'sum_max': 184},
    6: {'min_km': 250, 'min_days': 20, 'LP_max': 110, 'PP_max': 140, 'sum_min': 185, 'sum_max': 9999},
}

# Таблица 2: Баллы за ЛП по типам
TABLE_2_LP = {
    'crossing': {  # Переправы
        'н/к': {'ball': 4, 'max_count': {1: 8, 2: 8, 3: 8, 4: 0, 5: 0, 6: 0}},
        '1А': {'ball': 6, 'max_count': {1: 0, 2: 6, 3: 6, 4: 6, 5: 0, 6: 0}},
        '1Б': {'ball': 12, 'max_count': {1: 0, 2: 0, 3: 3, 4: 3, 5: 3, 6: 1}},
        '2А': {'ball': 14, 'max_count': {1: 0, 2: 0, 3: 0, 4: 2, 5: 2, 6: 3}},
        '2Б': {'ball': 24, 'max_count': {1: 0, 2: 0, 3: 0, 4: 0, 5: 2, 6: 4}},
    },
    'pass': {  # Перевалы
        'н/к': {'ball': 4, 'max_count': {1: 2, 2: 2, 3: 2, 4: 0, 5: 0, 6: 0}},
        '1А': {'ball': 8, 'max_count': {1: 0, 2: 2, 3: 2, 4: 3, 5: 0, 6: 0}},
        '1Б': {'ball': 12, 'max_count': {1: 0, 2: 0, 3: 2, 4: 2, 5: 2, 6: 2}},
        '2А': {'ball': 16, 'max_count': {1: 0, 2: 0, 3: 0, 4: 2, 5: 2, 6: 3}},
        '2Б': {'ball': 36, 'max_count': {1: 0, 2: 0, 3: 0, 4: 0, 5: 3, 6: 4}},
    },
    'peak': {  # Вершины
        'н/к': {'ball': 8, 'max_count': {1: 0, 2: 2, 3: 2, 4: 2, 5: 0, 6: 0}},
        '1А': {'ball': 10, 'max_count': {1: 0, 2: 0, 3: 2, 4: 2, 5: 3, 6: 2}},
        '1Б': {'ball': 14, 'max_count': {1: 0, 2: 0, 3: 0, 4: 2, 5: 3, 6: 3}},
        '2А': {'ball': 18, 'max_count': {1: 0, 2: 0, 3: 0, 4: 0, 5: 2, 6: 4}},
    },
    'traverse': {  # Траверсы
        'н/к': {'ball': 8, 'max_count': {1: 0, 2: 2, 3: 2, 4: 2, 5: 1, 6: 0}},
        '1А': {'ball': 10, 'max_count': {1: 0, 2: 0, 3: 2, 4: 2, 5: 2, 6: 2}},
        '1Б': {'ball': 14, 'max_count': {1: 0, 2: 0, 3: 0, 4: 2, 5: 2, 6: 3}},
        '2А': {'ball': 18, 'max_count': {1: 0, 2: 0, 3: 0, 4: 0, 5: 2, 6: 4}},
    },
    'canyon': {  # Каньоны
        'н/к': {'ball': 4, 'max_count': {1: 4, 2: 4, 3: 4, 4: 4, 5: 4, 6: 4}},
        '1А': {'ball': 4, 'max_count': {1: 0, 2: 4, 3: 4, 4: 4, 5: 4, 6: 4}},
        '1Б': {'ball': 12, 'max_count': {1: 0, 2: 0, 3: 4, 4: 4, 5: 4, 6: 4}},
        '2А': {'ball': 20, 'max_count': {1: 0, 2: 0, 3: 0, 4: 4, 5: 4, 6: 4}},
        '2Б': {'ball': 16, 'max_count': {1: 0, 2: 0, 3: 0, 4: 0, 5: 2, 6: 4}},
    },
}

# Таблица 3: Географические показатели
TABLE_3_REGIONS = {
    1: {'name': 'Кольский полуостров', 'K_t': 0.40, 'G': 9},
    10: {'name': 'Западный Кавказ', 'K_t': 0.35, 'G': 4},
    27: {'name': 'Алтай', 'K_t': 0.60, 'G': 8},
    24: {'name': 'Памир', 'K_t': 0.70, 'G': 9},
    33: {'name': 'Центральный и Восточный Саян', 'K_t': 0.70, 'G': 9},
}

# Таблица 4: Автономность
TABLE_4_AUTONOMY = {
    1: {'name': 'Полная автономия', 'A': 1.0},
    2: {'name': 'С заброской', 'A': 0.7},
    3: {'name': 'Через один н.п.', 'A': 0.5},
    4: {'name': 'Через два и более н.п.', 'A': 0.2},
}

# Маппинг OSM → типы местности
TERRAIN_MAPPING = {
    'forest_light': {'ball_per_100m': 0.5, 'category': 'н/к', 'name': 'Лес легкопроходимый', 'color': '#90EE90'},
    'forest_medium': {'ball_per_100m': 1.0, 'category': '1А', 'name': 'Лес среднепроходимый', 'color': '#228B22'},
    'forest_hard': {'ball_per_100m': 7.0, 'category': '2А', 'name': 'Лес труднопроходимый', 'color': '#1B5E20'},
    'scrub': {'ball_per_100m': 2.0, 'category': '1Б', 'name': 'Высокотравье', 'color': '#8B4513'},
    'scrub_dense': {'ball_per_100m': 8.0, 'category': '2Б', 'name': 'Стланик/гари', 'color': '#654321'},
    'wetland_easy': {'ball_per_100m': 2.0, 'category': 'н/к', 'name': 'Болото легкопроходимое', 'color': '#B2DFDB'},
    'wetland_medium': {'ball_per_100m': 4.0, 'category': '1А', 'name': 'Кочкарник', 'color': '#00CED1'},
    'wetland_hard': {'ball_per_100m': 8.0, 'category': '1Б', 'name': 'Топи/мари', 'color': '#006064'},
    'scree_small': {'ball_per_100m': 2.0, 'category': 'н/к', 'name': 'Осыпь мелкая', 'color': '#BDBDBD'},
    'scree_medium': {'ball_per_100m': 4.0, 'category': '1А', 'name': 'Осыпь средняя', 'color': '#757575'},
    'sand': {'ball_per_100m': 1.5, 'category': '1А', 'name': 'Пески', 'color': '#F4A460'},
    'glacier': {'ball_per_100m': 4.0, 'category': '1А', 'name': 'Лед/фирн', 'color': '#E0FFFF'},
}

# ============================================================================
# DATACLASSES
# ============================================================================

@dataclass
class ObstacleInfo:
    """Информация о препятствии"""
    name: str
    category: str
    geometry: Point
    ele: float = 0.0
    extra_data: Dict = None

@dataclass
class LPCalculationResult:
    """Результат расчета ЛП"""
    total_balls: int
    details: List[Dict]
    log_lines: List[str]

# ============================================================================
# STRATEGY PATTERN: Базовые классы
# ============================================================================

class ObstacleStrategy(ABC):
    """Базовый класс для стратегий расчета препятствий"""

    @abstractmethod
    def calculate_balls(self, obstacles: gpd.GeoDataFrame,
                       preliminary_category: int,
                       logger: 'Logger') -> LPCalculationResult:
        """Расчет баллов за препятствия"""
        pass

    @abstractmethod
    def get_obstacle_type(self) -> str:
        """Тип препятствия"""
        pass

class Logger:
    """Централизованное логирование"""
    def __init__(self):
        self.lines = []

    def log(self, message: str, level: int = 0):
        indent = "  " * level
        self.lines.append(f"{indent}{message}")

    def section(self, title: str):
        self.lines.append("\n" + "="*80)
        self.lines.append(f" {title} ".center(80, "="))
        self.lines.append("="*80)

    def subsection(self, title: str):
        self.lines.append(f"\n{'─'*80}")
        self.lines.append(f"{title}")
        self.lines.append(f"{'─'*80}")

    def get_log(self) -> str:
        return "\n".join(self.lines)

# ============================================================================
# КОНКРЕТНЫЕ СТРАТЕГИИ ДЛЯ ЛП
# ============================================================================

class PassStrategy(ObstacleStrategy):
    """Стратегия для перевалов"""

    def get_obstacle_type(self) -> str:
        return 'pass'

    def calculate_balls(self, obstacles: gpd.GeoDataFrame,
                       preliminary_category: int,
                       logger: Logger) -> LPCalculationResult:

        logger.subsection("ПЕРЕВАЛЫ (Таблица 2, раздел 2)")
        logger.log("Методика п.2.1.1: в зачет идут только разрешенные количество и категории")

        if obstacles.empty:
            logger.log("⚠ Перевалы не найдены")
            return LPCalculationResult(0, [], logger.lines.copy())

        # Группировка по категориям
        by_category = {}
        for idx, row in obstacles.iterrows():
            cat = self._normalize_category(row['category'])
            if cat not in by_category:
                by_category[cat] = []
            by_category[cat].append(row)

        details = []
        total_balls = 0

        logger.log(f"\nВсего найдено перевалов: {len(obstacles)}")
        logger.log("Применяем лимиты из Таблицы 2:")

        for cat in ['н/к', '1А', '1Б', '2А', '2Б']:
            if cat not in by_category:
                continue

            passes_list = by_category[cat]
            if cat not in TABLE_2_LP['pass']:
                logger.log(f"  ⚠ Категория {cat} не предусмотрена Таблицей 2")
                continue

            max_count = TABLE_2_LP['pass'][cat]['max_count'].get(preliminary_category, 0)
            ball = TABLE_2_LP['pass'][cat]['ball']

            logger.log(f"\n  Категория {cat}:")
            logger.log(f"    Найдено: {len(passes_list)} перевал(ов)", 1)
            logger.log(f"    Лимит для {preliminary_category} к.с.: {max_count} шт.", 1)
            logger.log(f"    Баллов за 1 перевал: {ball}", 1)

            counted = passes_list[:max_count]
            for p in counted:
                details.append({
                    'type': 'pass',
                    'name': p['name'],
                    'category': cat,
                    'ele': p['ele'],
                    'balls': ball
                })
                total_balls += ball
                logger.log(f"    ✓ {p['name']} ({p['ele']:.0f}м) → {ball} балл(ов)", 1)

            if len(passes_list) > max_count:
                logger.log(f"    ⚠ Не вошло в зачет: {len(passes_list) - max_count} перевал(ов)", 1)

        logger.log(f"\n➜ ИТОГО за перевалы: {total_balls} баллов")

        return LPCalculationResult(total_balls, details, logger.lines.copy())

    def _normalize_category(self, cat: str) -> str:
        cat_upper = str(cat).upper().strip()
        if cat_upper in ['Н/К', 'НК', 'N/K']:
            return 'н/к'
        return cat_upper

class PeakStrategy(ObstacleStrategy):
    """Стратегия для вершин"""

    def get_obstacle_type(self) -> str:
        return 'peak'

    def calculate_balls(self, obstacles: gpd.GeoDataFrame,
                       preliminary_category: int,
                       logger: Logger) -> LPCalculationResult:

        logger.subsection("ВЕРШИНЫ (Таблица 2, раздел 3)")
        logger.log("Требование: перепад высот ≥300м (п.4 Таблицы 2)")

        if obstacles.empty:
            logger.log("⚠ Вершины не найдены")
            return LPCalculationResult(0, [], logger.lines.copy())

        # Группировка
        by_category = {}
        for idx, row in obstacles.iterrows():
            cat = self._normalize_category(row['category'])
            if cat not in by_category:
                by_category[cat] = []
            by_category[cat].append(row)

        details = []
        total_balls = 0

        logger.log(f"\nВсего найдено вершин: {len(obstacles)}")
        logger.log("Применяем лимиты из Таблицы 2:")

        for cat in ['н/к', '1А', '1Б', '2А']:
            if cat not in by_category:
                continue

            peaks_list = by_category[cat]
            if cat not in TABLE_2_LP['peak']:
                continue

            max_count = TABLE_2_LP['peak'][cat]['max_count'].get(preliminary_category, 0)
            ball = TABLE_2_LP['peak'][cat]['ball']

            logger.log(f"\n  Категория {cat}:")
            logger.log(f"    Найдено: {len(peaks_list)} вершин(ы)", 1)
            logger.log(f"    Лимит для {preliminary_category} к.с.: {max_count} шт.", 1)
            logger.log(f"    Баллов за 1 вершину: {ball}", 1)

            counted = peaks_list[:max_count]
            for p in counted:
                details.append({
                    'type': 'peak',
                    'name': p['name'],
                    'category': cat,
                    'ele': p['ele'],
                    'balls': ball
                })
                total_balls += ball
                logger.log(f"    ✓ {p['name']} ({p['ele']:.0f}м) → {ball} балл(ов)", 1)

            if len(peaks_list) > max_count:
                logger.log(f"    ⚠ Не вошло в зачет: {len(peaks_list) - max_count} вершин(ы)", 1)

        logger.log(f"\n➜ ИТОГО за вершины: {total_balls} баллов")

        return LPCalculationResult(total_balls, details, logger.lines.copy())

    def _normalize_category(self, cat: str) -> str:
        cat_upper = str(cat).upper().strip()
        if cat_upper in ['Н/К', 'НК']:
            return 'н/к'
        return cat_upper

class CrossingStrategy(ObstacleStrategy):
    """Стратегия для переправ"""

    def get_obstacle_type(self) -> str:
        return 'crossing'

    def calculate_balls(self, obstacles: gpd.GeoDataFrame,
                       preliminary_category: int,
                       logger: Logger) -> LPCalculationResult:

        logger.subsection("ПЕРЕПРАВЫ (Таблица 2, раздел 1)")

        if obstacles.empty:
            logger.log("⚠ Переправы не найдены")
            return LPCalculationResult(0, [], logger.lines.copy())

        by_category = {}
        for idx, row in obstacles.iterrows():
            cat = self._normalize_category(row['category'])
            if cat not in by_category:
                by_category[cat] = []
            by_category[cat].append(row)

        details = []
        total_balls = 0

        logger.log(f"\nВсего найдено переправ: {len(obstacles)}")

        for cat in ['н/к', '1А', '1Б', '2А', '2Б']:
            if cat not in by_category:
                continue

            crossings = by_category[cat]
            if cat not in TABLE_2_LP['crossing']:
                continue

            max_count = TABLE_2_LP['crossing'][cat]['max_count'].get(preliminary_category, 0)
            ball = TABLE_2_LP['crossing'][cat]['ball']

            logger.log(f"\n  Категория {cat}:")
            logger.log(f"    Найдено: {len(crossings)}", 1)
            logger.log(f"    Лимит: {max_count} шт.", 1)

            counted = crossings[:max_count]
            for c in counted:
                details.append({
                    'type': 'crossing',
                    'name': c['name'],
                    'category': cat,
                    'balls': ball
                })
                total_balls += ball
                logger.log(f"    ✓ {c['name']} → {ball} балл(ов)", 1)

        logger.log(f"\n➜ ИТОГО за переправы: {total_balls} баллов")

        return LPCalculationResult(total_balls, details, logger.lines.copy())

    def _normalize_category(self, cat: str) -> str:
        return str(cat).upper() if str(cat).upper() != 'Н/К' else 'н/к'
class TraverseStrategy(ObstacleStrategy):
    """Стратегия для траверсов гребня (Таблица 2, раздел 4)"""

    def get_obstacle_type(self) -> str:
        return 'traverse'

    def calculate_balls(self, obstacles: gpd.GeoDataFrame,
                       preliminary_category: int,
                       logger: Logger) -> LPCalculationResult:

        logger.subsection("ТРАВЕРСЫ ГРЕБНЯ (Таблица 2, раздел 4)")
        logger.log("Требование н/к и 1А: уклон 15-20°, длина ≥3 км (п.5 Таблицы 2)")

        if obstacles.empty:
            logger.log("⚠ Траверсы не найдены")
            return LPCalculationResult(0, [], logger.lines.copy())

        by_category = {}
        for idx, row in obstacles.iterrows():
            cat = self._normalize_category(row['category'])
            if cat not in by_category:
                by_category[cat] = []
            by_category[cat].append(row)

        details = []
        total_balls = 0

        logger.log(f"\nВсего найдено траверсов: {len(obstacles)}")
        logger.log("Применяем лимиты из Таблицы 2:")

        for cat in ['н/к', '1А', '1Б', '2А']:
            if cat not in by_category:
                continue

            traverses = by_category[cat]
            if cat not in TABLE_2_LP['traverse']:
                continue

            max_count = TABLE_2_LP['traverse'][cat]['max_count'].get(preliminary_category, 0)
            ball = TABLE_2_LP['traverse'][cat]['ball']

            logger.log(f"\n  Категория {cat}:")
            logger.log(f"    Найдено: {len(traverses)} траверс(ов)", 1)
            logger.log(f"    Лимит для {preliminary_category} к.с.: {max_count} шт.", 1)
            logger.log(f"    Баллов за 1 траверс: {ball}", 1)

            counted = traverses[:max_count]
            for t in counted:
                # Проверка длины для н/к и 1А
                length_km = t.get('length_km', 0)
                if cat in ['н/к', '1А'] and length_km < 3.0:
                    logger.log(f"    ⚠ {t['name']}: длина {length_km:.2f} км < 3 км (не зачтено)", 1)
                    continue

                details.append({
                    'type': 'traverse',
                    'name': t['name'],
                    'category': cat,
                    'length_km': length_km,
                    'balls': ball
                })
                total_balls += ball
                logger.log(f"    ✓ {t['name']} ({length_km:.2f} км) → {ball} балл(ов)", 1)

            if len(traverses) > max_count:
                logger.log(f"    ⚠ Не вошло в зачет: {len(traverses) - max_count} траверс(ов)", 1)

        logger.log(f"\n➜ ИТОГО за траверсы: {total_balls} баллов")

        return LPCalculationResult(total_balls, details, logger.lines.copy())

    def _normalize_category(self, cat: str) -> str:
        return str(cat).upper() if str(cat).upper() != 'Н/К' else 'н/к'


class CanyonStrategy(ObstacleStrategy):
    """Стратегия для каньонов (Таблица 2, раздел 5)"""

    def get_obstacle_type(self) -> str:
        return 'canyon'

    def calculate_balls(self, obstacles: gpd.GeoDataFrame,
                       preliminary_category: int,
                       logger: Logger) -> LPCalculationResult:

        logger.subsection("КАНЬОНЫ (Таблица 2, раздел 5)")
        logger.log("Требование н/к и 1А: длина пути в каньоне > 200 м (п.6 Таблицы 2)")

        if obstacles.empty:
            logger.log("⚠ Каньоны не найдены")
            return LPCalculationResult(0, [], logger.lines.copy())

        by_category = {}
        for idx, row in obstacles.iterrows():
            cat = self._normalize_category(row['category'])
            if cat not in by_category:
                by_category[cat] = []
            by_category[cat].append(row)

        details = []
        total_balls = 0

        logger.log(f"\nВсего найдено каньонов: {len(obstacles)}")
        logger.log("Применяем лимиты из Таблицы 2:")

        for cat in ['н/к', '1А', '1Б', '2А', '2Б']:
            if cat not in by_category:
                continue

            canyons = by_category[cat]
            if cat not in TABLE_2_LP['canyon']:
                continue

            max_count = TABLE_2_LP['canyon'][cat]['max_count'].get(preliminary_category, 0)
            ball = TABLE_2_LP['canyon'][cat]['ball']

            logger.log(f"\n  Категория {cat}:")
            logger.log(f"    Найдено: {len(canyons)} каньон(ов)", 1)
            logger.log(f"    Лимит для {preliminary_category} к.с.: {max_count} шт.", 1)
            logger.log(f"    Баллов за 1 каньон: {ball}", 1)

            counted = canyons[:max_count]
            for c in counted:
                # Проверка длины для н/к и 1А
                length_m = c.get('length_m', 0)
                if cat in ['н/к', '1А'] and length_m < 200:
                    logger.log(f"    ⚠ {c['name']}: длина {length_m:.0f} м < 200 м (не зачтено)", 1)
                    continue

                details.append({
                    'type': 'canyon',
                    'name': c['name'],
                    'category': cat,
                    'length_m': length_m,
                    'balls': ball
                })
                total_balls += ball
                logger.log(f"    ✓ {c['name']} ({length_m:.0f} м) → {ball} балл(ов)", 1)

            if len(canyons) > max_count:
                logger.log(f"    ⚠ Не вошло в зачет: {len(canyons) - max_count} каньон(ов)", 1)

        logger.log(f"\n➜ ИТОГО за каньоны: {total_balls} баллов")

        return LPCalculationResult(total_balls, details, logger.lines.copy())

    def _normalize_category(self, cat: str) -> str:
        return str(cat).upper() if str(cat).upper() != 'Н/К' else 'н/к'


class WaterRouteStrategy(ObstacleStrategy):
    """Стратегия для водных участков (Таблица 2, раздел 6)"""

    def get_obstacle_type(self) -> str:
        return 'water_route'

    def calculate_balls(self, obstacles: gpd.GeoDataFrame,
                       preliminary_category: int,
                       logger: Logger) -> LPCalculationResult:

        logger.subsection("ВОДНЫЕ УЧАСТКИ (Таблица 2, раздел 6)")
        logger.log("Требование: протяженность участка ≥ 50 км (п.7,8 Таблицы 2)")
        logger.log("ВНИМАНИЕ: в зачет идет только ОДИН водный участок!")

        if obstacles.empty:
            logger.log("⚠ Водные участки не найдены")
            return LPCalculationResult(0, [], logger.lines.copy())

        # ВАЖНО: берем только самый сложный (максимальная категория)
        max_category_obstacle = None
        max_category_value = 0

        category_order = {'н/к': 0, '1 к.т.': 1, '2 к.т.': 2, '3 к.т.': 3, '4 к.т.': 4}

        for idx, row in obstacles.iterrows():
            cat = self._normalize_category(row['category'])
            cat_value = category_order.get(cat, 0)

            if cat_value > max_category_value:
                max_category_value = cat_value
                max_category_obstacle = row

        if not max_category_obstacle is None:
            cat = self._normalize_category(max_category_obstacle['category'])
            length_km = max_category_obstacle.get('length_km', 0)

            # Проверка минимальной длины
            if length_km < 50:
                logger.log(f"⚠ Длина участка {length_km:.1f} км < 50 км (не зачтено)")
                return LPCalculationResult(0, [], logger.lines.copy())

            # Баллы по категории
            balls_map = {
                'н/к': 4,
                '1 к.т.': 8,
                '2 к.т.': 16,
                '3 к.т.': 28,
                '4 к.т.': 40
            }

            ball = balls_map.get(cat, 0)

            logger.log(f"\nВыбран участок: {max_category_obstacle['name']}")
            logger.log(f"  Категория: {cat}")
            logger.log(f"  Длина: {length_km:.1f} км")
            logger.log(f"  Баллов: {ball}")

            details = [{
                'type': 'water_route',
                'name': max_category_obstacle['name'],
                'category': cat,
                'length_km': length_km,
                'balls': ball
            }]

            logger.log(f"\n➜ ИТОГО за водный участок: {ball} баллов")

            return LPCalculationResult(ball, details, logger.lines.copy())

        return LPCalculationResult(0, [], logger.lines.copy())

    def _normalize_category(self, cat: str) -> str:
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
# ============================================================================
# ОСНОВНОЙ АНАЛИЗАТОР
# ============================================================================

class HikingComplexityAnalyzer:
    """Анализатор сложности пешеходных маршрутов"""

    def __init__(self, gpx_path: str, region_code: int = 27,
                 autonomy_level: int = 1,
                 counted_passes: Optional[List[str]] = None,
                 counted_peaks: Optional[List[str]] = None,
                 counted_crossings: Optional[List[str]] = None,
                 osm_buffer_km: float = 10.0,
                 zachet_radius_km: float = 0.3,
                 display_radius_km: float = 1.0):

        self.gpx_path = gpx_path
        self.region_code = region_code
        self.autonomy_level = autonomy_level
        self.counted_passes = counted_passes
        self.counted_peaks = counted_peaks
        self.counted_crossings = counted_crossings
        self.osm_buffer_km = osm_buffer_km
        self.zachet_radius_km = zachet_radius_km
        self.display_radius_km = display_radius_km

        # Данные
        self.track_points: List[Dict] = []
        self.track_line: LineString = None
        self.terrain_gdf: Dict[str, gpd.GeoDataFrame] = {}
        self.peaks_gdf: Optional[gpd.GeoDataFrame] = None
        self.passes_gdf: Optional[gpd.GeoDataFrame] = None
        self.rivers_gdf: Optional[gpd.GeoDataFrame] = None

        # Результаты
        self.visited_passes: pd.DataFrame = pd.DataFrame()
        self.visited_peaks: pd.DataFrame = pd.DataFrame()
        self.visited_crossings: pd.DataFrame = pd.DataFrame()
        self.nearby_passes: pd.DataFrame = pd.DataFrame()
        self.nearby_peaks: pd.DataFrame = pd.DataFrame()
        self.intersections_gdf: Optional[gpd.GeoDataFrame] = None

        # Логгер
        self.logger = Logger()
        self.scores: Dict = {}

        # Стратегии
        self.strategies = {
            'pass': PassStrategy(),
            'peak': PeakStrategy(),
            'crossing': CrossingStrategy(),
            'traverse': TraverseStrategy(),      # ← ДОБАВИТЬ
            'canyon': CanyonStrategy(),          # ← ДОБАВИТЬ
            'water_route': WaterRouteStrategy(), # ← ДОБАВИТЬ
        }

    # ========================================================================
    # ЗАГРУЗКА ДАННЫХ
    # ========================================================================

    def load_gpx(self):
        """Загрузка GPX"""
        with open(self.gpx_path, "r", encoding="utf-8") as f:
            gpx = gpxpy.parse(f)

        all_segments = []
        all_points = []

        for track in gpx.tracks:
            for segment in track.segments:
                points = []
                for p in segment.points:
                    points.append({
                        "lat": p.latitude,
                        "lon": p.longitude,
                        "ele": p.elevation if p.elevation else 0.0
                    })

                if len(points) >= 2:
                    coords = [(p["lon"], p["lat"]) for p in points]
                    all_segments.append(LineString(coords))
                    all_points.extend(points)

        self.track_points = all_points
        self.track_line = MultiLineString(all_segments) if all_segments else None

        dist = self._calculate_total_distance()
        print(f"✓ GPX загружен: {len(all_points)} точек, {dist:.2f} км")

    def load_osm(self):
        """Загрузка OSM данных"""
        bbox = self._bbox_buffer(self.osm_buffer_km)

        overpass_query = f"""
[out:json][timeout:200][bbox:{bbox}];
(
  way["landuse"="forest"]; relation["landuse"="forest"];
  way["natural"="wood"]; relation["natural"="wood"];
  way["natural"="scrub"]; relation["natural"="scrub"];
  way["natural"="wetland"]; relation["natural"="wetland"];
  way["natural"~"scree|bare_rock"]; relation["natural"~"scree|bare_rock"];
  way["natural"~"sand|glacier"]; relation["natural"~"sand|glacier"];
  way["waterway"~"river|stream"];
  node["mountain_pass"="yes"];
  node["natural"="saddle"];
  node["natural"="peak"];
);
out body geom;
"""

        url = "https://overpass-api.de/api/interpreter"
        print(f"\n⏳ Загрузка OSM (буфер {self.osm_buffer_km} км)...")

        try:
            response = requests.post(url, data={"data": overpass_query}, timeout=200)
            response.raise_for_status()
            osm_data = response.json()
            print(f"✓ Получено {len(osm_data.get('elements', []))} объектов")
            self._process_osm(osm_data)
        except Exception as e:
            print(f"❌ Ошибка OSM: {e}")

    def _process_osm(self, osm_data: dict):
        """Обработка OSM данных"""
        terrain_features = {key: [] for key in TERRAIN_MAPPING.keys()}
        peaks = []
        passes = []
        rivers = []

        for element in osm_data.get("elements", []):
            tags = element.get("tags", {})

            # Перевалы
            if element["type"] == "node" and (tags.get("mountain_pass") == "yes" or tags.get("natural") == "saddle"):
                passes.append({
                    "name": tags.get("name", "Безымянный"),
                    "ele": float(tags.get("ele", 0)),
                    "category": self._extract_category(tags.get("name", "")),
                    "geometry": Point(element["lon"], element["lat"])
                })

            # Вершины
            elif element["type"] == "node" and tags.get("natural") == "peak":
                peaks.append({
                    "name": tags.get("name", "Безымянная"),
                    "ele": float(tags.get("ele", 0)),
                    "category": self._extract_category(tags.get("name", "")),
                    "geometry": Point(element["lon"], element["lat"])
                })

            # Реки
            elif element["type"] == "way" and tags.get("waterway") in ("river", "stream"):
                if "geometry" in element and len(element["geometry"]) >= 2:
                    coords = [(n["lon"], n["lat"]) for n in element["geometry"]]
                    rivers.append({
                        "name": tags.get("name", "Безымянная"),
                        "waterway": tags.get("waterway"),
                        "width": float(tags["width"]) if str(tags.get("width", "")).isdigit() else 1.0,
                        "geometry": LineString(coords)
                    })

            # Полигоны местности
            elif element["type"] in ("way", "relation") and "geometry" in element:
                coords = [(n["lon"], n["lat"]) for n in element.get("geometry", [])]
                if len(coords) < 3:
                    continue

                if coords[0] != coords[-1]:
                    coords.append(coords[0])

                poly = Polygon(coords)
                if not poly.is_valid:
                    poly = poly.buffer(0)
                if not poly.is_valid:
                    continue

                # Классификация
                if tags.get("landuse") == "forest" or tags.get("natural") == "wood":
                    leaf_type = tags.get("leaf_type", "")
                    if leaf_type == "broadleaved":
                        terrain_features["forest_light"].append(poly)
                    elif leaf_type == "mixed":
                        terrain_features["forest_hard"].append(poly)
                    else:
                        terrain_features["forest_medium"].append(poly)

                elif tags.get("natural") == "wetland":
                    wetland_type = tags.get("wetland", "")
                    if wetland_type in ("wet_meadow", "reedbed"):
                        terrain_features["wetland_easy"].append(poly)
                    elif wetland_type == "marsh":
                        terrain_features["wetland_medium"].append(poly)
                    else:
                        terrain_features["wetland_hard"].append(poly)

                elif tags.get("natural") == "scrub":
                    terrain_features["scrub"].append(poly)

                elif tags.get("natural") in ("scree", "bare_rock"):
                    terrain_features["scree_medium"].append(poly)

                elif tags.get("natural") == "sand":
                    terrain_features["sand"].append(poly)

                elif tags.get("natural") == "glacier":
                    terrain_features["glacier"].append(poly)

        # Создание GeoDataFrames
        for terrain_type, geometries in terrain_features.items():
            if geometries:
                self.terrain_gdf[terrain_type] = gpd.GeoDataFrame(geometry=geometries, crs="EPSG:4326")

        if passes:
            self.passes_gdf = gpd.GeoDataFrame(passes, crs="EPSG:4326")
            print(f"  • перевалы: {len(passes)}")

        if peaks:
            self.peaks_gdf = gpd.GeoDataFrame(peaks, crs="EPSG:4326")
            print(f"  • вершины: {len(peaks)}")

        if rivers:
            self.rivers_gdf = gpd.GeoDataFrame(rivers, crs="EPSG:4326")
            print(f"  • реки: {len(rivers)}")

    def _extract_category(self, name: str) -> str:
        """Извлечение категории из названия"""
        name_upper = name.upper()
        for cat in ['3Б', '3А', '2Б', '2А', '1Б', '1А', 'Н/К']:
            if cat in name_upper:
                return cat
        return 'н/к'

    def _bbox_buffer(self, km: float) -> str:
        """Bbox с буфером"""
        lats = [p["lat"] for p in self.track_points]
        lons = [p["lon"] for p in self.track_points]
        deg = km / 111.0
        return f"{min(lats)-deg},{min(lons)-deg},{max(lats)+deg},{max(lons)+deg}"

    # ========================================================================
    # ПРОВЕРКА ПРЕПЯТСТВИЙ
    # ========================================================================

    def _check_obstacles(self):
        """Проверка всех типов препятствий"""
        self._check_passes()
        self._check_peaks()
        self._check_river_crossings()

    def _check_passes(self):
        """Проверка перевалов"""
        if self.passes_gdf is None or self.passes_gdf.empty:
            print("  ⚠ Данные о перевалах отсутствуют")
            return

        track_gdf = gpd.GeoDataFrame(geometry=[self.track_line], crs="EPSG:4326")
        utm_crs = track_gdf.estimate_utm_crs()

        track_utm = track_gdf.to_crs(utm_crs)
        passes_utm = self.passes_gdf.to_crs(utm_crs)

        # Зачетные
        buffer_zachet = track_utm.buffer(self.zachet_radius_km * 1000).unary_union
        visited = gpd.sjoin(
            passes_utm,
            gpd.GeoDataFrame(geometry=[buffer_zachet], crs=utm_crs),
            predicate="within",
            how="inner"
        )

        if not visited.empty:
            visited = visited.to_crs("EPSG:4326")
            if self.counted_passes is not None:
                visited = self._fuzzy_filter(visited, self.counted_passes)
            self.visited_passes = visited
            print(f"\n✓ Перевалов в зачете: {len(visited)}")

        # Для отображения
        buffer_display = track_utm.buffer(self.display_radius_km * 1000).unary_union
        nearby = gpd.sjoin(
            passes_utm,
            gpd.GeoDataFrame(geometry=[buffer_display], crs=utm_crs),
            predicate="within",
            how="inner"
        )

        if not nearby.empty:
            self.nearby_passes = nearby.to_crs("EPSG:4326")

    def _check_peaks(self):
        """Проверка вершин"""
        if self.peaks_gdf is None or self.peaks_gdf.empty:
            print("  ⚠ Данные о вершинах отсутствуют")
            return

        track_gdf = gpd.GeoDataFrame(geometry=[self.track_line], crs="EPSG:4326")
        utm_crs = track_gdf.estimate_utm_crs()

        track_utm = track_gdf.to_crs(utm_crs)
        peaks_utm = self.peaks_gdf.to_crs(utm_crs)

        buffer_zachet = track_utm.buffer(self.zachet_radius_km * 1000).unary_union
        visited = gpd.sjoin(
            peaks_utm,
            gpd.GeoDataFrame(geometry=[buffer_zachet], crs=utm_crs),
            predicate="within",
            how="inner"
        )

        if not visited.empty:
            visited = visited.to_crs("EPSG:4326")
            if self.counted_peaks is not None:
                visited = self._fuzzy_filter(visited, self.counted_peaks)
            self.visited_peaks = visited
            print(f"\n✓ Вершин в зачете: {len(visited)}")

        buffer_display = track_utm.buffer(self.display_radius_km * 1000).unary_union
        nearby = gpd.sjoin(
            peaks_utm,
            gpd.GeoDataFrame(geometry=[buffer_display], crs=utm_crs),
            predicate="within",
            how="inner"
        )

        if not nearby.empty:
            self.nearby_peaks = nearby.to_crs("EPSG:4326")

    def _check_river_crossings(self):
        """Проверка переправ"""
        if self.rivers_gdf is None or self.rivers_gdf.empty:
            print("  ⚠ Данные о реках отсутствуют")
            return

        crossings = []
        for idx, river in self.rivers_gdf.iterrows():
            if self.track_line.intersects(river['geometry']):
                intersection = self.track_line.intersection(river['geometry'])

                if intersection.geom_type in ['Point', 'MultiPoint']:
                    crossings.append({
                        'name': river.get('name', f"Река {idx}"),
                        'width': river.get('width', 10),
                        'category': self._estimate_crossing_category(river),
                        'geometry': intersection.centroid if intersection.geom_type == 'MultiPoint' else intersection,
                    })

        if crossings:
            crossings_gdf = gpd.GeoDataFrame(crossings, crs="EPSG:4326")

            if self.counted_crossings is not None:
                self.visited_crossings = self._fuzzy_filter(crossings_gdf, self.counted_crossings)
            else:
                self.visited_crossings = crossings_gdf

            print(f"\n✓ Переправ в зачете: {len(self.visited_crossings)}")

    def _estimate_crossing_category(self, river: pd.Series) -> str:
        """Оценка категории переправы"""
        waterway = river.get('waterway', 'stream')
        width = river.get('width', 0)

        if waterway == 'river' and width >= 10:
            return '1А'
        return 'н/к'

    def _fuzzy_filter(self, gdf: gpd.GeoDataFrame, target_names: List[str]) -> gpd.GeoDataFrame:
        """Нечеткий фильтр по названиям"""
        matched_indices = []

        for target in target_names:
            best_idx = None
            best_score = 0.0

            for idx, row in gdf.iterrows():
                score = SequenceMatcher(None, target.lower(), row['name'].lower()).ratio()
                if score > best_score:
                    best_score = score
                    best_idx = idx

            if best_idx is not None and best_score >= 0.6:
                matched_indices.append(best_idx)

        return gdf.loc[matched_indices] if matched_indices else gpd.GeoDataFrame()

    # ========================================================================
    # РАСЧЕТ СЛОЖНОСТИ
    # ========================================================================

    def calculate_complexity_score(self) -> Dict:
        """Полный расчет сложности"""
        self.logger.section("РАСЧЕТ СЛОЖНОСТИ ПО МЕТОДИКЕ 2023")

        # ШАГ 1: Протяженность
        self.logger.subsection("【ШАГ 1】 ПРОТЯЖЕННОСТЬ МАРШРУТА")
        L_mar = self._calculate_total_distance()
        self.logger.log(f"Длина маршрута: L = {L_mar:.2f} км")

        # ШАГ 2: Ориентировочная категория
        self.logger.subsection("【ШАГ 2】 ОРИЕНТИРОВОЧНАЯ КАТЕГОРИЯ")
        preliminary_category = 1
        for cat in range(6, 0, -1):
            if L_mar >= TABLE_1_REQUIREMENTS[cat]['min_km']:
                preliminary_category = cat
                break

        self.logger.log(f"По протяженности: {preliminary_category} к.с.")
        self.logger.log(f"(минимум {TABLE_1_REQUIREMENTS[preliminary_category]['min_km']} км)")

        # ШАГ 3: Проверка препятствий
        self.logger.subsection("【ШАГ 3】 ПОИСК ПРЕПЯТСТВИЙ")
        self._check_obstacles()

        # ШАГ 4: Расчет ЛП
        self.logger.section("【ШАГ 4】 РАСЧЕТ ЛОКАЛЬНЫХ ПРЕПЯТСТВИЙ (ЛП)")

        LP_total = 0
        all_details = []

        # Перевалы
        if not self.visited_passes.empty:
            result = self.strategies['pass'].calculate_balls(
                self.visited_passes, preliminary_category, self.logger
            )
            LP_total += result.total_balls
            all_details.extend(result.details)

        # Вершины
        if not self.visited_peaks.empty:
            result = self.strategies['peak'].calculate_balls(
                self.visited_peaks, preliminary_category, self.logger
            )
            LP_total += result.total_balls
            all_details.extend(result.details)

        # Переправы
        if not self.visited_crossings.empty:
            result = self.strategies['crossing'].calculate_balls(
                self.visited_crossings, preliminary_category, self.logger
            )
            LP_total += result.total_balls
            all_details.extend(result.details)

        # Траверсы
        if hasattr(self, 'visited_traverses') and not self.visited_traverses.empty:
            result = self.strategies['traverse'].calculate_balls(
                self.visited_traverses, preliminary_category, self.logger
            )
            LP_total += result.total_balls
            all_details.extend(result.details)

        # Каньоны
        if hasattr(self, 'visited_canyons') and not self.visited_canyons.empty:
            result = self.strategies['canyon'].calculate_balls(
                self.visited_canyons, preliminary_category, self.logger
            )
            LP_total += result.total_balls
            all_details.extend(result.details)

        # Водные участки
        if hasattr(self, 'visited_water_routes') and not self.visited_water_routes.empty:
            result = self.strategies['water_route'].calculate_balls(
                self.visited_water_routes, preliminary_category, self.logger
            )
            LP_total += result.total_balls
            all_details.extend(result.details)

        LP_max = TABLE_1_REQUIREMENTS[preliminary_category]['LP_max']
        self.logger.log(f"\n{'─'*80}")
        self.logger.log(f"ВСЕГО баллов за ЛП: {LP_total}")
        self.logger.log(f"Максимум для {preliminary_category} к.с.: {LP_max}")

        if LP_total > LP_max:
            self.logger.log(f"⚠ Превышен лимит! В зачет: {LP_max} баллов")
            LP_b = LP_max
        else:
            LP_b = LP_total

        self.logger.log(f"➜ ЛП_б (в зачет) = {LP_b} баллов")

        # ШАГ 5: ПП
        self.logger.section("【ШАГ 5】 ПРОТЯЖЕННЫЕ ПРЕПЯТСТВИЯ (ПП)")
        self.logger.log("Формула (1): ПП_б = К_т × ПП_ор × (L_мар / L)")

        region_data = TABLE_3_REGIONS.get(self.region_code, {'name': f'Регион {self.region_code}', 'K_t': 0.5, 'G': 7})
        K_t = region_data['K_t']
        G = region_data['G']

        self.logger.log(f"\nРегион: {region_data['name']}")
        self.logger.log(f"  К_т = {K_t}")
        self.logger.log(f"  Г = {G}")

        PP_or = TABLE_1_REQUIREMENTS[preliminary_category]['PP_max']
        L = TABLE_1_REQUIREMENTS[preliminary_category]['min_km']
        PP_b = K_t * PP_or * (L_mar / L)

        self.logger.log(f"\nПП_б = {K_t} × {PP_or} × ({L_mar:.2f} / {L})")
        self.logger.log(f"➜ ПП_б = {PP_b:.2f} баллов")

        # ШАГ 6: Набор высоты
        self.logger.section("【ШАГ 6】 НАБОР ВЫСОТЫ")
        ascent, descent = self._calculate_elevation_gain()
        delta_H_km = ascent / 1000.0
        K_v = 1 + (delta_H_km / 12)

        self.logger.log(f"Набор: {ascent:.0f} м = {delta_H_km:.3f} км")
        self.logger.log(f"К_в = 1 + {delta_H_km:.3f} / 12 = {K_v:.3f}")

        # ШАГ 7: Автономность
        self.logger.section("【ШАГ 7】 АВТОНОМНОСТЬ")
        autonomy_data = TABLE_4_AUTONOMY[self.autonomy_level]
        A = autonomy_data['A']
        self.logger.log(f"{autonomy_data['name']}: А = {A}")

        # ШАГ 8: Район
        self.logger.section("【ШАГ 8】 ИНТЕГРАЛЬНАЯ ОЦЕНКА РАЙОНА")
        self.logger.log("Формула (3): Р_б = Г × К_в × А")
        R_b = G * K_v * A
        self.logger.log(f"Р_б = {G} × {K_v:.3f} × {A} = {R_b:.2f}")

        # ШАГ 9: Итого
        self.logger.section("【ШАГ 9】 ИТОГОВАЯ ОЦЕНКА")
        self.logger.log("Формула (4): КС_б = ЛП_б + ПП_б + Р_б")
        KS_b = LP_b + PP_b + R_b
        self.logger.log(f"КС_б = {LP_b} + {PP_b:.2f} + {R_b:.2f} = {KS_b:.2f}")

        # ШАГ 10: Категория
        final_category = self._determine_category(L_mar, KS_b)

        self.logger.section(f"ИТОГОВАЯ КАТЕГОРИЯ: {final_category} к.с.")

        # Сохранение результатов
        self.scores = {
            'L_mar': L_mar,
            'preliminary_category': preliminary_category,
            'LP_b': LP_b,
            'PP_b': PP_b,
            'R_b': R_b,
            'KS_b': KS_b,
            'category': final_category,
            'ascent': ascent,
            'descent': descent,
            'K_t': K_t,
            'G': G,
            'K_v': K_v,
            'A': A,
            'region_name': region_data['name'],
            'lp_details': all_details,
        }

        print("\n" + self.logger.get_log())
        return self.scores

    def _determine_category(self, L: float, score: float) -> int:
        """Определение категории"""
        for cat in range(6, 0, -1):
            req = TABLE_1_REQUIREMENTS[cat]
            if score >= req['sum_min'] and L >= req['min_km']:
                return cat
        return 1

    # ========================================================================
    # ВСПОМОГАТЕЛЬНЫЕ МЕТОДЫ
    # ========================================================================

    def _calculate_total_distance(self) -> float:
        """Расчет протяженности"""
        total = 0.0
        for i in range(1, len(self.track_points)):
            p1 = self.track_points[i-1]
            p2 = self.track_points[i]

            lat1, lon1 = np.radians(p1["lat"]), np.radians(p1["lon"])
            lat2, lon2 = np.radians(p2["lat"]), np.radians(p2["lon"])

            dlat = lat2 - lat1
            dlon = lon2 - lon1

            a = np.sin(dlat/2)**2 + np.cos(lat1) * np.cos(lat2) * np.sin(dlon/2)**2
            c = 2 * np.arcsin(np.sqrt(a))

            total += 6371 * c

        return total

    def _calculate_elevation_gain(self) -> Tuple[float, float]:
        """Расчет набора высоты"""
        ascent = 0.0
        descent = 0.0

        for i in range(1, len(self.track_points)):
            diff = self.track_points[i]["ele"] - self.track_points[i-1]["ele"]
            if diff > 1:
                ascent += diff
            elif diff < -1:
                descent += abs(diff)

        return ascent, descent

    # ========================================================================
    # ВИЗУАЛИЗАЦИЯ
    # ========================================================================

    def create_map(self) -> folium.Map:
        """Создание карты"""
        if not self.track_points:
            return None

        center_lat = np.mean([p["lat"] for p in self.track_points])
        center_lon = np.mean([p["lon"] for p in self.track_points])

        m = folium.Map(location=[center_lat, center_lon], zoom_start=12, tiles=None)

        # Подложки
        folium.TileLayer('openstreetmap', name='🗺️ OSM').add_to(m)
        folium.TileLayer(
            'https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}',
            attr='Esri', name='🛰️ Спутник'
        ).add_to(m)

        # Трек с градиентом
        track_layer = folium.FeatureGroup(name='🥾 Маршрут', show=True)
        gradients = self._calculate_gradient()

        for i in range(1, len(self.track_points)):
            p1 = self.track_points[i-1]
            p2 = self.track_points[i]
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

        # === КАТЕГОРИРОВАННЫЕ УЧАСТКИ ТРЕКА ===
        categorizer = TrackSegmentCategorizer(self.track_points, self.terrain_gdf)

        # ===== СЛОЙ 1: ВСЕ УЧАСТКИ (включая н/к) =====
        all_segments = categorizer.categorize_segments(
            min_segment_length_m=50,
            include_noncategorized=True
        )

        if all_segments:
            all_layer = folium.FeatureGroup(name='📏 Все участки', show=False)

            category_colors = {
                'н/к': '#D3D3D3',  # серый — некатегорийные
                '1А': '#FFD700',
                '1Б': '#FFA500',
                '2А': '#FF6347',
                '2Б': '#DC143C',
                '3А': '#8B0000',
                '3Б': '#4B0082',
            }

            for seg in all_segments:
                coords = [[self.track_points[i]['lat'], self.track_points[i]['lon']]
                        for i in range(seg.start_idx, seg.end_idx + 1)]

                color = category_colors.get(seg.category, '#808080')

                # Некатегорийные — тонкой линией
                weight = 4 if seg.category == 'н/к' else 8
                opacity = 0.4 if seg.category == 'н/к' else 0.7

                popup_html = f"""
                <div style="font-family: Arial; font-size: 12px;">
                    <b>{'Некатегорийный участок' if seg.category == 'н/к' else f'Участок {seg.category}'}</b><br>
                    Длина: {seg.length_m:.0f} м<br>
                    Набор: {seg.ascent_m:.0f} м<br>
                    Уклон: {seg.slope_degrees:.1f}°<br>
                    Время: {seg.estimated_time_hours:.1f} ч<br>
                    <hr>
                    <small>{categorizer.CATEGORY_CRITERIA[seg.category]['description']}</small>
                </div>
                """

                folium.PolyLine(
                    coords,
                    color=color,
                    weight=weight,
                    opacity=opacity,
                    popup=folium.Popup(popup_html, max_width=300),
                    tooltip=f"{seg.category} ({seg.length_m:.0f}м)"
                ).add_to(all_layer)

            all_layer.add_to(m)

        # ===== СЛОЙ 2: ТОЛЬКО ЛОКАЛЬНЫЕ ПРЕПЯТСТВИЯ =====
        obstacle_segments = categorizer.categorize_segments(
            min_segment_length_m=100,
            include_noncategorized=False  # ← только категорийные!
        )

        if obstacle_segments:
            obstacles_layer = folium.FeatureGroup(name='⚠️ Локальные препятствия', show=True)

            for seg in obstacle_segments:
                coords = [[self.track_points[i]['lat'], self.track_points[i]['lon']]
                        for i in range(seg.start_idx, seg.end_idx + 1)]

                color = category_colors.get(seg.category, '#FF0000')

                popup_html = f"""
                <div style="font-family: Arial; font-size: 13px;">
                    <b>🚩 ЛОКАЛЬНОЕ ПРЕПЯТСТВИЕ {seg.category}</b><br>
                    Длина: {seg.length_m:.0f} м<br>
                    Набор: {seg.ascent_m:.0f} м<br>
                    Уклон: {seg.slope_degrees:.1f}°<br>
                    Время: {seg.estimated_time_hours:.1f} ч<br>
                    <hr>
                    <small>{categorizer.CATEGORY_CRITERIA[seg.category]['description']}</small>
                </div>
                """

                folium.PolyLine(
                    coords,
                    color=color,
                    weight=10,
                    opacity=0.9,
                    popup=folium.Popup(popup_html, max_width=320),
                    tooltip=f"ЛП {seg.category}"
                ).add_to(obstacles_layer)

            obstacles_layer.add_to(m)

        # Перевалы
        if not self.nearby_passes.empty:
            passes_layer = folium.FeatureGroup(name='🗻 Перевалы', show=True)

            for idx, row in self.nearby_passes.iterrows():
                is_zachet = not self.visited_passes.empty and any(
                    abs(row['geometry'].y - v['geometry'].y) < 0.0001 and
                    abs(row['geometry'].x - v['geometry'].x) < 0.0001
                    for _, v in self.visited_passes.iterrows()
                )

                color = 'red' if is_zachet else 'orange'

                folium.Marker(
                    [row['geometry'].y, row['geometry'].x],
                    popup=f"<b>{row['name']}</b><br>Кат: {row['category']}<br>Выс: {row['ele']:.0f}м",
                    tooltip=row['name'],
                    icon=folium.Icon(color=color, icon='flag', prefix='fa')
                ).add_to(passes_layer)

            passes_layer.add_to(m)

        # Вершины
        if not self.nearby_peaks.empty:
            peaks_layer = folium.FeatureGroup(name='⛰️ Вершины', show=True)

            for idx, row in self.nearby_peaks.iterrows():
                is_zachet = not self.visited_peaks.empty and any(
                    abs(row['geometry'].y - v['geometry'].y) < 0.0001 and
                    abs(row['geometry'].x - v['geometry'].x) < 0.0001
                    for _, v in self.visited_peaks.iterrows()
                )

                color = 'darkred' if is_zachet else 'lightgray'

                folium.Marker(
                    [row['geometry'].y, row['geometry'].x],
                    popup=f"<b>{row['name']}</b><br>{row['ele']:.0f}м",
                    tooltip=row['name'],
                    icon=folium.Icon(color=color, icon='mountain', prefix='fa')
                ).add_to(peaks_layer)

            peaks_layer.add_to(m)

        # === СЛОЙ РЕЛЬЕФА (TERRAIN) ===
        if self.terrain_gdf:
            terrain_layer = folium.FeatureGroup(name='🌲 Типы рельефа', show=True)

            # Цвета и описания для каждого типа рельефа
            terrain_styles = {
                'forest_light': {
                    'color': '#90EE90',
                    'name': 'Лес легкопроходимый',
                    'opacity': 0.3,
                    'description': 'н/к, 0.5 балла/100м'
                },
                'forest_medium': {
                    'color': '#228B22',
                    'name': 'Лес среднепроходимый',
                    'opacity': 0.4,
                    'description': '1А, 1.0 балл/100м'
                },
                'forest_hard': {
                    'color': '#1B5E20',
                    'name': 'Лес труднопроходимый',
                    'opacity': 0.5,
                    'description': '2А, 7.0 баллов/100м'
                },
                'scrub': {
                    'color': '#8B4513',
                    'name': 'Высокотравье/кустарник',
                    'opacity': 0.4,
                    'description': '1Б, 2.0 балла/100м'
                },
                'scrub_dense': {
                    'color': '#654321',
                    'name': 'Стланик/гари',
                    'opacity': 0.5,
                    'description': '2Б, 8.0 баллов/100м'
                },
                'wetland_easy': {
                    'color': '#B2DFDB',
                    'name': 'Болото легкопроходимое',
                    'opacity': 0.4,
                    'description': 'н/к, 2.0 балла/100м'
                },
                'wetland_medium': {
                    'color': '#00CED1',
                    'name': 'Кочкарник',
                    'opacity': 0.5,
                    'description': '1А, 4.0 балла/100м'
                },
                'wetland_hard': {
                    'color': '#006064',
                    'name': 'Топи/мари',
                    'opacity': 0.6,
                    'description': '1Б, 8.0 баллов/100м'
                },
                'scree_small': {
                    'color': '#BDBDBD',
                    'name': 'Осыпь мелкая',
                    'opacity': 0.4,
                    'description': 'н/к, 2.0 балла/100м'
                },
                'scree_medium': {
                    'color': '#757575',
                    'name': 'Осыпь средняя',
                    'opacity': 0.5,
                    'description': '1А, 4.0 балла/100м'
                },
                'sand': {
                    'color': '#F4A460',
                    'name': 'Пески',
                    'opacity': 0.4,
                    'description': '1А, 1.5 балла/100м'
                },
                'glacier': {
                    'color': '#E0FFFF',
                    'name': 'Ледник/фирн',
                    'opacity': 0.5,
                    'description': '1А, 4.0 балла/100м'
                },
            }

            # Отрисовка каждого типа рельефа
            for terrain_type, gdf in self.terrain_gdf.items():
                if terrain_type not in terrain_styles:
                    continue

                style = terrain_styles[terrain_type]

                # Подсчет статистики
                total_area_km2 = gdf.to_crs("EPSG:3857").area.sum() / 1_000_000

                # Создаем подгруппу для каждого типа
                terrain_subgroup = folium.FeatureGroup(
                    name=f"  └─ {style['name']} ({len(gdf)} объектов)",
                    show=True
                )

                # Отрисовываем полигоны
                for idx, row in gdf.iterrows():
                    popup_html = f"""
                    <div style="font-family: Arial; font-size: 12px; min-width: 200px;">
                        <b>{style['name']}</b><br>
                        <hr style="margin: 5px 0;">
                        Категория: <b>{style['description'].split(',')[0]}</b><br>
                        Сложность: {style['description'].split(',')[1].strip()}<br>
                        <br>
                        Площадь: {row.geometry.area * 111_000 * 111_000:.0f} м²<br>
                        <br>
                        <small><i>Источник: OpenStreetMap</i></small>
                    </div>
                    """

                    folium.GeoJson(
                        row.geometry,
                        style_function=lambda x, color=style['color'], opacity=style['opacity']: {
                            'fillColor': color,
                            'color': 'black',
                            'weight': 1,
                            'fillOpacity': opacity,
                            'opacity': 0.8
                        },
                        popup=folium.Popup(popup_html, max_width=250),
                        tooltip=style['name']
                    ).add_to(terrain_subgroup)

                terrain_subgroup.add_to(terrain_layer)

            terrain_layer.add_to(m)


        # === ПЕРЕСЕЧЕНИЯ ТРЕКА С РЕЛЬЕФОМ (ВЫДЕЛЕННЫЕ УЧАСТКИ) ===
        if self.intersections_gdf is not None and not self.intersections_gdf.empty:
            intersections_layer = folium.FeatureGroup(name='✓ Трек через рельеф', show=True)

            for idx, row in self.intersections_gdf.iterrows():
                osm_type = row['osm_type']

                if osm_type not in terrain_styles:
                    continue

                style = terrain_styles[osm_type]

                # Подсветка — более яркий цвет
                highlight_color = self._brighten_color(style['color'], factor=1.4)

                popup_html = f"""
                <div style="font-family: Arial; font-size: 12px;">
                    <b>📍 Трек через: {style['name']}</b><br>
                    <hr style="margin: 5px 0;">
                    Категория: <b>{row['category']}</b><br>
                    Длина участка: <b>{row['length_km']:.3f} км</b><br>
                    Баллов за 100м: {row['ball_per_100m']}<br>
                    <b>Итого баллов: {row['score']:.2f}</b><br>
                    <hr style="margin: 5px 0;">
                    <small>{style['description']}</small>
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
                    tooltip=f"{style['name']}: {row['length_km']:.2f} км"
                ).add_to(intersections_layer)

            intersections_layer.add_to(m)

        # Легенда
        if self.scores:
            legend_html = f"""
            <div style="position: fixed; top: 10px; left: 10px; width: 320px;
                        background: white; border: 2px solid grey; border-radius: 5px;
                        padding: 15px; z-index: 9999; font-family: Arial; font-size: 12px;">
                <h4>📊 Результат анализа</h4>
                <hr>
                <b>Категория: {self.scores['category']} к.с.</b><br>
                Протяженность: {self.scores['L_mar']:.2f} км<br>
                Набор высоты: {self.scores['ascent']:.0f} м<br>
                <hr>
                ЛП: {self.scores['LP_b']} балл(ов)<br>
                ПП: {self.scores['PP_b']:.1f} балл(ов)<br>
                Район (Р): {self.scores['R_b']:.1f} балл(ов)<br>
                <b>ИТОГО: {self.scores['KS_b']:.1f} балл(ов)</b>
            </div>
            """
            m.get_root().html.add_child(folium.Element(legend_html))

        folium.LayerControl().add_to(m)

        return m

    def _calculate_gradient(self) -> List[float]:
        """Расчет градиента"""
        gradients = [0.0]

        for i in range(1, len(self.track_points)):
            p1 = self.track_points[i-1]
            p2 = self.track_points[i]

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
        """Осветление/затемнение цвета для выделения"""
        hex_color = hex_color.lstrip('#')
        r, g, b = tuple(int(hex_color[i:i+2], 16) for i in (0, 2, 4))

        r = min(255, int(r * factor))
        g = min(255, int(g * factor))
        b = min(255, int(b * factor))

        return f'#{r:02x}{g:02x}{b:02x}'

    def export_report(self, filename: str = "report.txt"):
        """Экспорт отчета"""
        with open(filename, 'w', encoding='utf-8') as f:
            f.write(self.logger.get_log())
        print(f"✓ Отчет сохранен: {filename}")


# ============================================================================
# ИСПОЛЬЗОВАНИЕ
# ============================================================================

if __name__ == "__main__":
    from google.colab import files

    print("="*80)
    print(" АНАЛИЗАТОР СЛОЖНОСТИ МАРШРУТОВ ".center(80, "="))
    print("="*80)

    uploaded = files.upload()

    if uploaded:
        gpx_file = list(uploaded.keys())[0]

        analyzer = HikingComplexityAnalyzer(
            gpx_path=gpx_file,
            region_code=27,  # Алтай
            autonomy_level=1,
            osm_buffer_km=10.0,
            zachet_radius_km=0.3,
            display_radius_km=1.0
        )

        analyzer.load_gpx()
        analyzer.load_osm()
        scores = analyzer.calculate_complexity_score()

        hiking_map = analyzer.create_map()
        display(hiking_map)

        analyzer.export_report("hiking_report.txt")