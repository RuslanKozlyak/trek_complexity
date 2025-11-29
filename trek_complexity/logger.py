# logger.py
# -*- coding: utf-8 -*-
"""
Система логирования
"""


class Logger:
    """Централизованное логирование"""
    
    def __init__(self):
        self.lines = []

    def log(self, message: str, level: int = 0):
        indent = "  " * level
        self.lines.append(f"{indent}{message}")

    def section(self, title: str):
        self.lines.append("\n" + "=" * 80)
        self.lines.append(f" {title} ".center(80, "="))
        self.lines.append("=" * 80)

    def subsection(self, title: str):
        self.lines.append(f"\n{'─' * 80}")
        self.lines.append(f"{title}")
        self.lines.append(f"{'─' * 80}")

    def warning(self, message: str):
        self.lines.append(f"⚠️  {message}")

    def success(self, message: str):
        self.lines.append(f"✓ {message}")

    def error(self, message: str):
        self.lines.append(f"✗ {message}")

    def get_log(self) -> str:
        return "\n".join(self.lines)
    
    def clear(self):
        self.lines = []

    def print_and_log(self, message: str):
        """Вывод в консоль и в лог"""
        print(message)
        self.log(message)
