# logger.py
# -*- coding: utf-8 -*-
"""
Централизованная система логирования
"""

class Logger:
    """Централизованное логирование расчетов"""
    
    def __init__(self):
        self.lines = []

    def log(self, message: str, level: int = 0):
        """Добавить строку с отступом"""
        indent = "  " * level
        self.lines.append(f"{indent}{message}")

    def section(self, title: str):
        """Начать новую секцию"""
        self.lines.append("\n" + "="*80)
        self.lines.append(f" {title} ".center(80, "="))
        self.lines.append("="*80)

    def subsection(self, title: str):
        """Подсекция"""
        self.lines.append(f"\n{'─'*80}")
        self.lines.append(f"{title}")
        self.lines.append(f"{'─'*80}")

    def get_log(self) -> str:
        """Получить весь лог"""
        return "\n".join(self.lines)
    
    def clear(self):
        """Очистить лог"""
        self.lines = []