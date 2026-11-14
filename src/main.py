"""Точка входа: запуск приложения из командной строки.

Этап 1: приложение читало конфигурацию и выводило параметры.
Этап 2: вывод параметров убрали, приложение печатало прямые зависимости.
Этап 3: приложение строит граф зависимостей с учётом транзитивности
(DFS, глубина, циклы) и печатает его. Добавлен тестовый режим: вместо
URL репозитория берётся файл с описанием графа.
Этап 4: добавлен режим --reverse ПАКЕТ, который печатает пакеты,
зависящие от заданного. Обычный режим работает как раньше.
"""

import argparse
import sys

from src.config import ConfigError, load_config
from src.graph import (
    ARROW_BACK,
    NO_DEPENDENTS,
    build_graph,
    format_cycles,
    format_graph,
)
from src.maven import make_children
from src.pom import PomError
from src.reverse import GraphError, reverse_graph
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
    parser.add_argument(
        "--reverse",
        metavar="ПАКЕТ",
        help="показать пакеты, которые зависят от ПАКЕТ",
    )
    return parser.parse_args(argv)


def make_source(config):
    """Возвращает тройку (корень, функция зависимостей, весь граф).

    В тестовом режиме зависимости берутся из файла, и весь граф это
    содержимое файла. Иначе берутся из Maven, а весь граф равен None:
    для обратных зависимостей его построят от корня.
    """
    if config.test_mode:
        repo = parse_test_repo(config.repository)
        if config.package_name not in known_packages(repo):
            raise RepoError(
                f"пакета '{config.package_name}' нет в тестовом "
                f"репозитории"
            )
        return config.package_name, lambda node: repo.get(node, []), repo
    root = f"{config.package_name}:{config.version}"
    return root, make_children(config.repository, root), None


def print_graph(root, result, max_depth):
    """Печатает граф и найденные циклы."""
    print(f"Граф зависимостей {root} (максимальная глубина {max_depth})")
    for line in format_graph(result):
        print(f"  {line}")
    for line in format_cycles(result):
        print(f"  {line}")


def print_reverse(node, result, max_depth):
    """Печатает обратные зависимости: 'пакет <- кто от него зависит'."""
    print(f"Обратные зависимости {node} (максимальная глубина {max_depth})")
    for line in format_graph(result, ARROW_BACK, NO_DEPENDENTS):
        print(f"  {line}")
    for line in format_cycles(result, ARROW_BACK):
        print(f"  {line}")


def run_forward(config, root, get_children):
    """Обычный режим: строит и печатает граф зависимостей."""
    result = build_graph(root, get_children, config.max_depth)
    print_graph(root, result, config.max_depth)


def run_reverse(config, target, root, get_children, edges):
    """Режим --reverse: печатает пакеты, зависящие от target."""
    if edges is None:
        edges = build_graph(root, get_children, config.max_depth).edges
    node, result = reverse_graph(edges, target, config.max_depth)
    print_reverse(node, result, config.max_depth)


def run(config, reverse):
    """Выбирает режим работы. Возвращает код выхода."""
    try:
        root, get_children, edges = make_source(config)
        if reverse is None:
            run_forward(config, root, get_children)
        else:
            run_reverse(config, reverse, root, get_children, edges)
    except (PomError, RepoError, GraphError) as error:
        print(f"Ошибка: {error}", file=sys.stderr)
        return EXIT_ERROR
    return 0


def main(argv=None):
    """Читает конфигурацию, запускает работу и возвращает код выхода."""
    args = parse_args(argv)
    try:
        config = load_config(args.config)
    except ConfigError as error:
        print(f"Ошибка конфигурации: {error}", file=sys.stderr)
        return EXIT_ERROR
    return run(config, args.reverse)


if __name__ == "__main__":
    sys.exit(main())
