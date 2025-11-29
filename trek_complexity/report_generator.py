# report_generator.py
# -*- coding: utf-8 -*-
"""
Генератор подробных отчётов по методичке
"""

from typing import Dict, List
from .models import CalculationResults, RouteScore, LPCalculationResult
from .constants import TABLE_1_REQUIREMENTS, TABLE_2_LP, TABLE_3_REGIONS, TABLE_4_AUTONOMY


class ReportGenerator:
    """Генератор подробных отчётов"""

    def __init__(self):
        self.lines = []

    def generate_full_report(self, results: CalculationResults) -> str:
        """Генерация полного отчёта"""
        self.lines = []
        scores = results.route_score
        
        self._add_header()
        self._add_summary(scores)
        self._add_step1_preliminary(scores)
        self._add_step2_lp(results.lp_results, scores.preliminary_category)
        self._add_step3_pp(results.pp_results)
        self._add_step4_region(scores)
        self._add_step5_pp_calculation(scores, results.pp_results)
        self._add_step6_elevation(scores)
        self._add_step7_autonomy(scores)
        self._add_step8_region_score(scores)
        self._add_step9_total(scores)
        self._add_category_check(scores)
        self._add_warnings(scores)
        self._add_segments_summary(results.categorized_segments)
        
        return '\n'.join(self.lines)

    def _add_header(self):
        self.lines.append("=" * 80)
        self.lines.append(" ОТЧЁТ ПО КАТЕГОРИРОВАНИЮ ПЕШЕХОДНОГО МАРШРУТА ")
        self.lines.append(" (по Методике категорирования 2023) ")
        self.lines.append("=" * 80)

    def _add_summary(self, scores: RouteScore):
        self.lines.append("\n╔══════════════════════════════════════════════════════════════════════════════╗")
        self.lines.append(f"║  ИТОГОВАЯ КАТЕГОРИЯ: {scores.category} к.с.".ljust(79) + "║")
        self.lines.append(f"║  Протяжённость: {scores.L_mar:.2f} км".ljust(79) + "║")
        self.lines.append(f"║  Набор высоты: +{scores.ascent:.0f} м / -{scores.descent:.0f} м".ljust(79) + "║")
        self.lines.append(f"║  Итоговые баллы: {scores.KS_b:.2f}".ljust(79) + "║")
        self.lines.append("╚══════════════════════════════════════════════════════════════════════════════╝")

    def _add_step1_preliminary(self, scores: RouteScore):
        self.lines.append("\n" + "─" * 80)
        self.lines.append("【ШАГ 1】 ОПРЕДЕЛЕНИЕ ПРЕДВАРИТЕЛЬНОЙ КАТЕГОРИИ")
        self.lines.append("─" * 80)
        self.lines.append("")
        self.lines.append("По Методике: «Предварительная категория определяется по протяжённости маршрута")
        self.lines.append("согласно Таблице 1»")
        self.lines.append("")
        self.lines.append("Таблица 1 (выдержка):")
        self.lines.append("┌─────────┬────────────┬──────────────────────────────┐")
        self.lines.append("│ Кат.    │ Мин. км    │ Диапазон баллов              │")
        self.lines.append("├─────────┼────────────┼──────────────────────────────┤")
        for cat in range(1, 7):
            req = TABLE_1_REQUIREMENTS[cat]
            marker = " ◄──" if cat == scores.preliminary_category else ""
            self.lines.append(f"│ {cat} к.с.  │ {req['min_km']:>6} км │ {req['sum_min']:>3} – {req['sum_max']:>4} баллов{marker:>13} │")
        self.lines.append("└─────────┴────────────┴──────────────────────────────┘")
        self.lines.append("")
        self.lines.append(f"L_мар = {scores.L_mar:.2f} км")
        self.lines.append(f"➜ Предварительная категория: {scores.preliminary_category} к.с.")

    def _add_step2_lp(self, lp_results: Dict[str, LPCalculationResult], prelim_cat: int):
        self.lines.append("\n" + "─" * 80)
        self.lines.append("【ШАГ 2】 ЛОКАЛЬНЫЕ ПРЕПЯТСТВИЯ (ЛП)")
        self.lines.append("─" * 80)
        self.lines.append("")
        self.lines.append("По Методике (Таблица 2): «Баллы за ЛП начисляются с учётом:")
        self.lines.append("  - категории сложности препятствия")
        self.lines.append("  - МАКСИМАЛЬНОГО количества препятствий каждого вида для данной категории»")
        self.lines.append("")
        
        total_lp = 0
        
        for obstacle_type, result in lp_results.items():
            if result.total_found == 0:
                continue
            
            type_names = {
                'pass': 'Перевалы',
                'peak': 'Вершины',
                'crossing': 'Переправы',
                'traverse': 'Траверсы',
                'canyon': 'Каньоны',
            }
            type_name = type_names.get(obstacle_type, obstacle_type)
            
            self.lines.append(f"\n▸ {type_name}:")
            self.lines.append(f"  Найдено: {result.total_found}, Зачтено: {result.counted_count}, "
                            f"Макс. по методичке: {result.max_allowed}")
            
            if result.details:
                self.lines.append("  Зачтённые:")
                for d in result.details:
                    ele_str = f", {d.ele:.0f}м" if d.ele else ""
                    self.lines.append(f"    • {d.name}{ele_str}: {d.category} → {d.balls} баллов")
                    if d.categorization_reason:
                        self.lines.append(f"      ({d.categorization_reason})")
            
            if result.skipped_details:
                self.lines.append("  НЕ зачтённые (превышен лимит):")
                for d in result.skipped_details[:3]:
                    self.lines.append(f"    • {d.name}: {d.category} — {d.categorization_reason}")
                if len(result.skipped_details) > 3:
                    self.lines.append(f"    ... и ещё {len(result.skipped_details) - 3}")
            
            total_lp += result.total_balls
        
        self.lines.append("")
        self.lines.append(f"➜ ЛП_б = {total_lp:.1f} баллов")

    def _add_step3_pp(self, pp_results):
        self.lines.append("\n" + "─" * 80)
        self.lines.append("【ШАГ 3】 ПРОТЯЖЁННЫЕ ПРЕПЯТСТВИЯ (ПП)")
        self.lines.append("─" * 80)
        self.lines.append("")
        self.lines.append("По Методике: «ПП — участки с затруднённым передвижением:")
        self.lines.append("  леса, болота, осыпи, снежники и т.д.»")
        self.lines.append("")
        
        if pp_results and pp_results.details:
            self.lines.append("Пересечения трека с terrain:")
            for d in pp_results.details:
                self.lines.append(f"  • {d.name}: {d.length_km:.3f} км × {d.ball_per_100m} б/100м = {d.score:.2f} баллов")
            self.lines.append("")
            self.lines.append(f"➜ ПП_ор (оригинал) = {pp_results.total_score:.2f} баллов")
        else:
            self.lines.append("Данные о terrain не загружены или пересечений нет.")
            self.lines.append("➜ ПП_ор = 0 баллов")

    def _add_step4_region(self, scores: RouteScore):
        self.lines.append("\n" + "─" * 80)
        self.lines.append("【ШАГ 4】 ГЕОГРАФИЧЕСКИЙ РАЙОН (Таблица 3)")
        self.lines.append("─" * 80)
        self.lines.append("")
        self.lines.append(f"Район: {scores.region_name}")
        self.lines.append(f"К_т (коэффициент труднопроходимости) = {scores.K_t}")
        self.lines.append(f"Г (географический показатель) = {scores.G}")

    def _add_step5_pp_calculation(self, scores: RouteScore, pp_results):
        self.lines.append("\n" + "─" * 80)
        self.lines.append("【ШАГ 5】 РАСЧЁТ ПП_б")
        self.lines.append("─" * 80)
        self.lines.append("")
        self.lines.append("Формула (2): ПП_б = К_т × ПП_ор × (L_мар / L)")
        self.lines.append("")
        
        L = TABLE_1_REQUIREMENTS[scores.preliminary_category]['min_km']
        pp_or = pp_results.total_score if pp_results else 0
        
        self.lines.append(f"  К_т = {scores.K_t}")
        self.lines.append(f"  ПП_ор = {pp_or:.2f}")
        self.lines.append(f"  L_мар = {scores.L_mar:.2f} км")
        self.lines.append(f"  L (норматив для {scores.preliminary_category} к.с.) = {L} км")
        self.lines.append("")
        self.lines.append(f"  ПП_б = {scores.K_t} × {pp_or:.2f} × ({scores.L_mar:.2f} / {L})")
        self.lines.append(f"       = {scores.K_t} × {pp_or:.2f} × {scores.L_mar / L:.3f}")
        self.lines.append(f"➜ ПП_б = {scores.PP_b:.2f} баллов")

    def _add_step6_elevation(self, scores: RouteScore):
        self.lines.append("\n" + "─" * 80)
        self.lines.append("【ШАГ 6】 КОЭФФИЦИЕНТ ПЕРЕПАДА ВЫСОТ")
        self.lines.append("─" * 80)
        self.lines.append("")
        self.lines.append("Формула: К_в = 1 + ΔH / 12")
        self.lines.append("  где ΔH — суммарный набор высоты в км")
        self.lines.append("")
        delta_h_km = scores.ascent / 1000.0
        self.lines.append(f"  Набор высоты: {scores.ascent:.0f} м = {delta_h_km:.3f} км")
        self.lines.append(f"  Сброс высоты: {scores.descent:.0f} м")
        self.lines.append("")
        self.lines.append(f"  К_в = 1 + {delta_h_km:.3f} / 12 = {scores.K_v:.3f}")

    def _add_step7_autonomy(self, scores: RouteScore):
        self.lines.append("\n" + "─" * 80)
        self.lines.append("【ШАГ 7】 КОЭФФИЦИЕНТ АВТОНОМНОСТИ")
        self.lines.append("─" * 80)
        self.lines.append("")
        self.lines.append("Таблица 4 (Автономность):")
        for level, data in TABLE_4_AUTONOMY.items():
            marker = " ◄──" if data['A'] == scores.A else ""
            self.lines.append(f"  {level}. {data['name']}: А = {data['A']}{marker}")
        self.lines.append("")
        self.lines.append(f"➜ А = {scores.A}")

    def _add_step8_region_score(self, scores: RouteScore):
        self.lines.append("\n" + "─" * 80)
        self.lines.append("【ШАГ 8】 ИНТЕГРАЛЬНАЯ ОЦЕНКА РАЙОНА")
        self.lines.append("─" * 80)
        self.lines.append("")
        self.lines.append("Формула (3): Р_б = Г × К_в × А")
        self.lines.append("")
        self.lines.append(f"  Г = {scores.G}")
        self.lines.append(f"  К_в = {scores.K_v:.3f}")
        self.lines.append(f"  А = {scores.A}")
        self.lines.append("")
        self.lines.append(f"  Р_б = {scores.G} × {scores.K_v:.3f} × {scores.A}")
        self.lines.append(f"➜ Р_б = {scores.R_b:.2f} баллов")

    def _add_step9_total(self, scores: RouteScore):
        self.lines.append("\n" + "─" * 80)
        self.lines.append("【ШАГ 9】 ИТОГОВАЯ ОЦЕНКА")
        self.lines.append("─" * 80)
        self.lines.append("")
        self.lines.append("Формула (4): КС_б = ЛП_б + ПП_б + Р_б")
        self.lines.append("")
        self.lines.append(f"  ЛП_б = {scores.LP_b:.2f}")
        self.lines.append(f"  ПП_б = {scores.PP_b:.2f}")
        self.lines.append(f"  Р_б  = {scores.R_b:.2f}")
        self.lines.append("")
        self.lines.append(f"  КС_б = {scores.LP_b:.2f} + {scores.PP_b:.2f} + {scores.R_b:.2f}")
        self.lines.append(f"➜ КС_б = {scores.KS_b:.2f} баллов")

    def _add_category_check(self, scores: RouteScore):
        self.lines.append("\n" + "═" * 80)
        self.lines.append(" ПРОВЕРКА СООТВЕТСТВИЯ КАТЕГОРИИ ")
        self.lines.append("═" * 80)
        self.lines.append("")
        
        # Проверяем по километрам
        for cat in range(1, 7):
            req = TABLE_1_REQUIREMENTS[cat]
            km_ok = scores.L_mar >= req['min_km']
            score_ok = req['sum_min'] <= scores.KS_b <= req['sum_max']
            
            if km_ok:
                km_status = "✓"
            else:
                km_status = "✗"
            
            if score_ok:
                score_status = "✓"
            elif scores.KS_b > req['sum_max']:
                score_status = "↑"
            else:
                score_status = "✗"
            
            marker = " ◄── СООТВЕТСТВУЕТ" if km_ok and score_ok else ""
            self.lines.append(f"  {cat} к.с.: км [{km_status}] {req['min_km']} км, "
                            f"баллы [{score_status}] {req['sum_min']}-{req['sum_max']}{marker}")
        
        self.lines.append("")
        self.lines.append(f"По СТРОГИМ критериям (километраж): {scores.category} к.с.")

    def _add_warnings(self, scores: RouteScore):
        self.lines.append("\n" + "─" * 80)
        self.lines.append("⚠️  ПРЕДУПРЕЖДЕНИЯ И РЕКОМЕНДАЦИИ")
        self.lines.append("─" * 80)
        
        warnings = []
        
        # Проверяем несоответствие баллов и километража
        for cat in range(scores.category + 1, 7):
            req = TABLE_1_REQUIREMENTS[cat]
            if scores.KS_b >= req['sum_min']:
                warnings.append(
                    f"Баллов ({scores.KS_b:.1f}) достаточно для {cat} к.с. "
                    f"(нужно {req['sum_min']}), но не хватает километража "
                    f"({scores.L_mar:.1f} < {req['min_km']} км)"
                )
        
        # Проверяем избыток баллов
        current_req = TABLE_1_REQUIREMENTS[scores.category]
        if scores.KS_b > current_req['sum_max']:
            warnings.append(
                f"Баллов ({scores.KS_b:.1f}) БОЛЬШЕ максимума для {scores.category} к.с. "
                f"({current_req['sum_max']}). Возможно, маршрут сложнее заявленной категории!"
            )
        
        # Проверяем близость к границам
        if scores.KS_b < current_req['sum_min'] * 1.1:
            warnings.append(
                f"Баллов ({scores.KS_b:.1f}) близко к минимуму для {scores.category} к.с. "
                f"({current_req['sum_min']}). Рекомендуется добавить ЛП для надёжности."
            )
        
        if warnings:
            for w in warnings:
                self.lines.append(f"  ⚠ {w}")
        else:
            self.lines.append("  ✓ Маршрут соответствует заявленной категории без замечаний.")
        
        # Добавляем warnings из scores
        if scores.warnings:
            self.lines.append("")
            self.lines.append("Дополнительные предупреждения:")
            for w in scores.warnings:
                self.lines.append(f"  ⚠ {w}")

    def _add_segments_summary(self, segments):
        if not segments:
            return
        
        self.lines.append("\n" + "─" * 80)
        self.lines.append("📊 СВОДКА ПО КАТЕГОРИЗИРОВАННЫМ УЧАСТКАМ")
        self.lines.append("─" * 80)
        
        # Группируем по категориям
        by_cat = {}
        traverses = []
        
        for s in segments:
            if s.is_traverse:
                traverses.append(s)
            cat = s.category
            if cat not in by_cat:
                by_cat[cat] = []
            by_cat[cat].append(s)
        
        self.lines.append("")
        for cat in ['3Б', '3А', '2Б', '2А', '1Б', '1А', 'н/к']:
            if cat in by_cat:
                count = len(by_cat[cat])
                total_length = sum(s.length_m for s in by_cat[cat]) / 1000
                self.lines.append(f"  {cat}: {count} участков, {total_length:.2f} км")
        
        if traverses:
            self.lines.append("")
            self.lines.append("Траверсы гребней:")
            for t in traverses:
                ridge_mark = " (вдоль гребня OSM)" if t.near_ridge else ""
                self.lines.append(f"  • {t.category}: {t.length_m/1000:.2f} км, "
                                f"уклон {t.slope_degrees:.1f}°{ridge_mark}")
