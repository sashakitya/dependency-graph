"""Точка входа: запуск приложения из командной строки.

Этап 1: приложение читало конфигурацию и выводило параметры.
Этап 2: вывод параметров убрали, приложение печатало прямые зависимости.
Этап 3: приложение строит граф зависимостей с учётом транзитивности
(DFS, глубина, циклы) и печатает его. Добавлен тестовый режим: вместо
URL репозитория берётся файл с описанием графа.
"""

import argparse
import sys

from src.config import ConfigError, load_config
from src.graph import build_graph, format_cycles, format_graph
from src.maven import make_children
from src.pom import PomError
from src.test_repo import RepoError, known_packages, parse_test_repo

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


def make_source(config):
    """Возвращает пару (корень графа, функция получения зависимостей).

    В тестовом режиме зависимости берутся из файла, иначе из Maven.
    """
    if config.test_mode:
        repo = parse_test_repo(config.repository)
        if config.package_name not in known_packages(repo):
            raise RepoError(
                f"пакета '{config.package_name}' нет в тестовом "
                f"репозитории"
            )
        return config.package_name, lambda node: repo.get(node, [])
    root = f"{config.package_name}:{config.version}"
    return root, make_children(config.repository, root)


def print_graph(root, result, max_depth):
    """Печатает граф и найденные циклы."""
    print(f"Граф зависимостей {root} (максимальная глубина {max_depth})")
    for line in format_graph(result):
        print(f"  {line}")
    for line in format_cycles(result):
        print(f"  {line}")


def run(config):
    """Строит и печатает граф. Возвращает код выхода."""
    try:
        root, get_children = make_source(config)
        result = build_graph(root, get_children, config.max_depth)
    except (PomError, RepoError) as error:
        print(f"Ошибка: {error}", file=sys.stderr)
        return EXIT_ERROR
    print_graph(root, result, config.max_depth)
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
