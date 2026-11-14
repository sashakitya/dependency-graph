"""Тесты обратных зависимостей (этап 4)."""

import contextlib
import io
import os
import tempfile
import unittest

from src.graph import build_graph, format_graph, invert_edges
from src.main import main
from src.maven import make_children
from src.reverse import GraphError, find_target, reverse_graph
from tests.test_graph import REPO, fake_fetch

BIG_DEPTH = 100
TABLE = {"A": ["B", "C"], "B": ["D"], "C": ["D"], "D": []}


class InvertTest(unittest.TestCase):
    """Переворот графа и поиск пакета."""

    def test_invert(self):
        """У D родители B и C, у A родителей нет."""
        inverted = invert_edges(TABLE)
        self.assertEqual(inverted["D"], ["B", "C"])
        self.assertEqual(inverted["A"], [])

    def test_find_exact(self):
        """Точное имя находится."""
        self.assertEqual(find_target({"A", "B"}, "A"), "A")

    def test_find_without_version(self):
        """Имя без версии находит единственный подходящий узел."""
        nodes = {"g:a:1.0", "g:b:2.0"}
        self.assertEqual(find_target(nodes, "g:a"), "g:a:1.0")

    def test_find_ambiguous(self):
        """Две версии: нужно уточнить."""
        with self.assertRaises(GraphError):
            find_target({"g:a:1.0", "g:a:2.0"}, "g:a")

    def test_find_missing(self):
        """Неизвестный пакет: GraphError."""
        with self.assertRaises(GraphError):
            find_target({"A"}, "Z")


class ReverseTest(unittest.TestCase):
    """Сам обход обратных зависимостей."""

    def test_dependents(self):
        """От D зависят B, C и (транзитивно) A."""
        node, result = reverse_graph(TABLE, "D", BIG_DEPTH)
        self.assertEqual(node, "D")
        self.assertEqual(set(result.edges), {"D", "B", "C", "A"})
        self.assertEqual(result.edges["D"], ["B", "C"])

    def test_nobody_depends(self):
        """От A никто не зависит."""
        _, result = reverse_graph(TABLE, "A", BIG_DEPTH)
        self.assertEqual(set(result.edges), {"A"})

    def test_depth(self):
        """При глубине 1 видны только прямые зависящие."""
        _, result = reverse_graph(TABLE, "D", 1)
        self.assertEqual(set(result.edges), {"D", "B", "C"})

    def test_cycle(self):
        """Цикл при обратном обходе тоже находится."""
        table = {"A": ["B"], "B": ["A"]}
        _, result = reverse_graph(table, "A", BIG_DEPTH)
        self.assertEqual(result.cycles, [["A", "B", "A"]])

    def test_format(self):
        """Стрелка в обратную сторону."""
        _, result = reverse_graph({"A": ["B"]}, "B", BIG_DEPTH)
        lines = format_graph(result, "<-", "(никто)")
        self.assertEqual(lines, ["B <- A", "A <- (никто)"])

    def test_maven_graph(self):
        """Обратные зависимости в графе из Maven-пакетов."""
        root = "org.demo:a:1"
        children = make_children(REPO, root, fake_fetch)
        with contextlib.redirect_stderr(io.StringIO()):
            edges = build_graph(root, children, BIG_DEPTH).edges
        node, result = reverse_graph(edges, "org.demo:b", BIG_DEPTH)
        self.assertEqual(node, "org.demo:b:1")
        self.assertEqual(result.edges[node], [root])


class MainReverseTest(unittest.TestCase):
    """Запуск main с флагом --reverse."""

    def run_main(self, target):
        """Запускает main в тестовом режиме, возвращает (код, вывод)."""
        folder = tempfile.mkdtemp()
        repo_path = os.path.join(folder, "repo.txt")
        config_path = os.path.join(folder, "c.ini")
        with open(repo_path, "w", encoding="utf-8") as file:
            file.write("A: B\nB: C\nC:\n")
        with open(config_path, "w", encoding="utf-8") as file:
            file.write("[settings]\npackage_name = A\nrepository = %s\n"
                       "test_mode = true\nversion = 1\nmax_depth = 5\n"
                       % repo_path)
        out = io.StringIO()
        with contextlib.redirect_stdout(out), \
                contextlib.redirect_stderr(io.StringIO()):
            code = main(["--config", config_path, "--reverse", target])
        return code, out.getvalue()

    def test_reverse_ok(self):
        """Обратные зависимости C: B, потом A."""
        code, output = self.run_main("C")
        self.assertEqual(code, 0)
        self.assertIn("C <- B", output)
        self.assertIn("B <- A", output)

    def test_reverse_unknown(self):
        """Неизвестный пакет: код 1."""
        code, _ = self.run_main("Z")
        self.assertEqual(code, 1)


if __name__ == "__main__":
    unittest.main()
