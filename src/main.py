"""Точка входа: запуск приложения из командной строки.

Этап 1: приложение читает конфигурацию и выводит все параметры
в формате ключ-значение. Вывод параметров нужен только на этом этапе,
на следующих этапах его заменит основная логика.
"""

import argparse
import sys

from src.config import ConfigError, load_config

DEFAULT_CONFIG = "config.ini"
EXIT_ERROR = 1


def parse_args(argv):
    """Разбирает аргументы командной строки."""
    parser = argparse.ArgumentParser(
        description="Визуализация графа зависимостей Maven-пакетов"
    )
    parser.add_argument(
        "--config",
        default=DEFAULT_CONFIG,
        help="путь к INI-файлу с настройками (по умолчанию config.ini)",
    )
    return parser.parse_args(argv)


def print_config(config):
    """Выводит все параметры в формате ключ-значение."""
    for key, value in config.as_pairs():
        print(f"{key} = {value}")


def main(argv=None):
    """Запускает приложение и возвращает код выхода."""
    args = parse_args(argv)
    try:
        config = load_config(args.config)
    except ConfigError as error:
        print(f"Ошибка конфигурации: {error}", file=sys.stderr)
        return EXIT_ERROR
    print_config(config)
    return 0


if __name__ == "__main__":
    sys.exit(main())
