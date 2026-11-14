"""Построение графа зависимостей обходом в глубину (DFS) с рекурсией.

Этап 3: модуль появился на третьем этапе. Он ничего не знает про Maven
и файлы: список зависимостей узла ему даёт функция get_children. Поэтому
один и тот же обход работает и с настоящим репозиторием, и с тестовым.
Этап 4: тот же обход используется для обратных зависимостей. Нужно только
передать ему перевёрнутый граф (см. invert_edges), поэтому сам алгоритм
не менялся. Функции вывода получили параметры, чтобы печатать стрелку
в другую сторону.
"""

from dataclasses import dataclass, field

NO_DEPENDENCIES = "(нет зависимостей)"
NO_DEPENDENTS = "(от него никто не зависит)"
ARROW_FORWARD = "->"
ARROW_BACK = "<-"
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


def invert_edges(edges):
    """Переворачивает граф: для каждого узла список тех, кто от него
    зависит. Порядок берётся из порядка узлов в исходном графе."""
    inverted = {}
    for node, children in edges.items():
        inverted.setdefault(node, [])
        for child in children:
            parents = inverted.setdefault(child, [])
            if node not in parents:
                parents.append(node)
    return inverted


def format_graph(result, arrow=ARROW_FORWARD, empty=NO_DEPENDENCIES):
    """Возвращает строки вида 'A -> B, C' для вывода на экран."""
    lines = []
    for node, children in result.edges.items():
        if children:
            text = ", ".join(children)
        elif node in result.cut:
            text = DEPTH_REACHED
        else:
            text = empty
        lines.append(f"{node} {arrow} {text}")
    return lines


def format_cycles(result, arrow=ARROW_FORWARD):
    """Возвращает строки с найденными циклами."""
    separator = f" {arrow} "
    return ["Цикл: " + separator.join(cycle) for cycle in result.cycles]
