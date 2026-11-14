"""Обратные зависимости: какие пакеты зависят от заданного.

Этап 4: модуль появился на четвёртом этапе. Он переворачивает граф и
запускает на нём тот же рекурсивный обход build_graph, что и на этапе 3.
"""

from src.graph import build_graph, invert_edges


class GraphError(Exception):
    """Ошибка при поиске пакета в графе."""


def all_nodes(edges):
    """Все узлы графа: и те, у кого есть зависимости, и те, кто в них."""
    nodes = set(edges)
    for children in edges.values():
        nodes.update(children)
    return nodes


def find_target(nodes, target):
    """Находит узел по имени.

    Подходит точное совпадение или имя без версии: 'g:a' найдёт
    'g:a:1.0'. Если подходящих несколько, нужно уточнить имя.
    """
    if target in nodes:
        return target
    matches = sorted(node for node in nodes
                     if node.startswith(target + ":"))
    if not matches:
        raise GraphError(f"пакет '{target}' не найден в графе")
    if len(matches) > 1:
        raise GraphError(
            f"имя '{target}' подходит к нескольким пакетам, "
            f"уточните версию: {', '.join(matches)}"
        )
    return matches[0]


def reverse_graph(edges, target, max_depth):
    """Возвращает пару (узел, результат обхода) для обратных зависимостей.

    edges: обычный граф 'пакет -> его зависимости'. В результате
    у каждого узла перечислены пакеты, которые от него зависят.
    """
    node = find_target(all_nodes(edges), target)
    inverted = invert_edges(edges)
    result = build_graph(node, lambda name: inverted.get(name, []),
                         max_depth)
    return node, result
