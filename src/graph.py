"""Построение графа зависимостей обходом в глубину (DFS) с рекурсией.

Этап 3: модуль появился на третьем этапе. Он ничего не знает про Maven
и файлы: список зависимостей узла ему даёт функция get_children. Поэтому
один и тот же обход работает и с настоящим репозиторием, и с тестовым.
"""

from dataclasses import dataclass, field

NO_DEPENDENCIES = "(нет зависимостей)"
DEPTH_REACHED = "(достигнута максимальная глубина)"


@dataclass
class GraphResult:
    """Результат обхода.

    edges: узел -> список его зависимостей, в порядке обхода DFS.
    cycles: найденные циклы, каждый как список узлов (первый равен
    последнему).
    cut: узлы, которые не раскрывались из-за предела глубины.
    """

    edges: dict = field(default_factory=dict)
    cycles: list = field(default_factory=list)
    cut: set = field(default_factory=set)


def record_cycle(cycles, path, node):
    """Запоминает цикл, который замыкается на узле node."""
    cycle = path[path.index(node):] + [node]
    if cycle not in cycles:
        cycles.append(cycle)


def build_graph(root, get_children, max_depth):
    """Строит граф зависимостей от узла root.

    Корень лежит на глубине 0. Узлы глубже max_depth не раскрываются.
    Узел раскрывается заново, если до него дошли по более короткому
    пути: иначе из-за порядка обхода часть графа могла бы потеряться.
    """
    result = GraphResult()
    reached = {}

    def visit(node, depth, path):
        if node in path:
            record_cycle(result.cycles, path, node)
            return
        if node in reached and reached[node] <= depth:
            return
        reached[node] = depth
        result.edges.setdefault(node, [])
        if depth >= max_depth:
            result.cut.add(node)
            return
        result.cut.discard(node)
        children = get_children(node)
        result.edges[node] = children
        for child in children:
            visit(child, depth + 1, path + [node])

    visit(root, 0, [])
    return result


def format_graph(result):
    """Возвращает строки вида 'A -> B, C' для вывода на экран."""
    lines = []
    for node, children in result.edges.items():
        if children:
            text = ", ".join(children)
        elif node in result.cut:
            text = DEPTH_REACHED
        else:
            text = NO_DEPENDENCIES
        lines.append(f"{node} -> {text}")
    return lines


def format_cycles(result):
    """Возвращает строки с найденными циклами."""
    return ["Цикл: " + " -> ".join(cycle) for cycle in result.cycles]
