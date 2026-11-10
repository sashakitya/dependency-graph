"""Точка входа: запуск приложения из командной строки.

Этап 1: приложение читало конфигурацию и выводило параметры.
Этап 2: вывод параметров убрали (он нужен был только на первом этапе).
Теперь приложение получает прямые зависимости пакета из pom.xml
и печатает их. Тестовый режим с файлом графа появится на этапе 3.
"""

import argparse
import sys

from src.config import ConfigError, load_config
from src.maven import get_direct_dependencies
from src.pom import PomError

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


def format_dependency(dep):
    """Одна строка вывода: groupId:artifactId:version (scope)."""
    notes = dep.scope + (", optional" if dep.optional else "")
    return f"{dep.name}:{dep.version or '?'} ({notes})"


def print_dependencies(config, dependencies):
    """Печатает заголовок и список прямых зависимостей."""
    print(f"Прямые зависимости {config.package_name}:{config.version}")
    if not dependencies:
        print("  зависимостей нет")
    for dep in dependencies:
        print(f"  {format_dependency(dep)}")


def run(config):
    """Выполняет основную работу этапа 2 и возвращает код выхода."""
    if config.test_mode:
        print("Тестовый режим пока не поддерживается (этап 3)",
              file=sys.stderr)
        return EXIT_ERROR
    try:
        dependencies = get_direct_dependencies(config)
    except PomError as error:
        print(f"Ошибка: {error}", file=sys.stderr)
        return EXIT_ERROR
    print_dependencies(config, dependencies)
    return 0


def main(argv=None):
    """Читает конфигурацию, запускает работу и возвращает код выхода."""
    args = parse_args(argv)
    try:
        config = load_config(args.config)
    except ConfigError as error:
        print(f"Ошибка конфигурации: {error}", file=sys.stderr)
        return EXIT_ERROR
    return run(config)


if __name__ == "__main__":
    sys.exit(main())
