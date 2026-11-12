"""Тесты графа, тестового репозитория и сборки графа из Maven (этап 3)."""

import contextlib
import io
import os
import tempfile
import unittest

from src.graph import build_graph, format_cycles, format_graph
from src.main import main
from src.maven import make_children, pom_url
from src.pom import PomError
from src.test_repo import RepoError, parse_test_repo

REPO = "https://repo.example.org/maven2"
BIG_DEPTH = 100


def children_from(table):
    """Делает функцию get_children из обычного словаря."""
    return lambda node: table.get(node, [])


class GraphTest(unittest.TestCase):
    """Проверки алгоритма DFS."""

    def test_simple_tree(self):
        """Все узлы дерева находятся."""
        table = {"A": ["B", "C"], "B": ["D"]}
        result = build_graph("A", children_from(table), BIG_DEPTH)
        self.assertEqual(set(result.edges), {"A", "B", "C", "D"})
        self.assertEqual(result.cycles, [])

    def test_depth_limit(self):
        """При глубине 1 раскрывается только корень."""
        table = {"A": ["B"], "B": ["C"]}
        result = build_graph("A", children_from(table), 1)
        self.assertEqual(set(result.edges), {"A", "B"})
        self.assertIn("B", result.cut)

    def test_shared_node_expanded_by_shorter_path(self):
        """Узел, сначала найденный глубоко, раскрывается, когда до него
        доходят по короткому пути."""
        table = {"A": ["B", "D"], "B": ["C"], "C": ["D"], "D": ["E"]}
        result = build_graph("A", children_from(table), 2)
        self.assertEqual(result.edges["D"], ["E"])
        self.assertNotIn("D", result.cut)

    def test_cycle(self):
        """Цикл находится, обход не зацикливается."""
        table = {"A": ["B"], "B": ["C"], "C": ["A"]}
        result = build_graph("A", children_from(table), BIG_DEPTH)
        self.assertEqual(result.cycles, [["A", "B", "C", "A"]])
        self.assertEqual(format_cycles(result),
                         ["Цикл: A -> B -> C -> A"])

    def test_self_loop(self):
        """Пакет, зависящий от самого себя, тоже цикл."""
        result = build_graph("A", children_from({"A": ["A"]}), BIG_DEPTH)
        self.assertEqual(result.cycles, [["A", "A"]])

    def test_format(self):
        """Вывод содержит строки со стрелками."""
        result = build_graph("A", children_from({"A": ["B"]}), BIG_DEPTH)
        self.assertEqual(format_graph(result),
                         ["A -> B", "B -> (нет зависимостей)"])


class TestRepoTest(unittest.TestCase):
    """Проверки чтения файла тестового репозитория."""

    def write(self, text):
        """Создаёт временный файл репозитория."""
        handle, path = tempfile.mkstemp(suffix=".txt")
        with os.fdopen(handle, "w", encoding="utf-8") as file:
            file.write(text)
        self.addCleanup(os.remove, path)
        return path

    def test_parse(self):
        """Строки, комментарии и пустые строки читаются правильно."""
        repo = parse_test_repo(self.write("# комментарий\nA: B C\n\nB:\n"))
        self.assertEqual(repo, {"A": ["B", "C"], "B": []})

    def test_errors(self):
        """Плохие файлы дают RepoError."""
        bad_texts = ["A B\n", "a: B\n", "A: b\n", "A: B\nA: C\n"]
        for text in bad_texts:
            with self.assertRaises(RepoError):
                parse_test_repo(self.write(text))

    def test_missing_file(self):
        """Нет файла: RepoError."""
        with self.assertRaises(RepoError):
            parse_test_repo("no_such_file.txt")


def pom(artifact, deps):
    """Собирает минимальный pom для теста. deps: (artifact, scope)."""
    items = "".join(
        f"<dependency><groupId>org.demo</groupId>"
        f"<artifactId>{name}</artifactId><version>1</version>"
        f"<scope>{scope}</scope></dependency>"
        for name, scope in deps
    )
    return (f"<project><groupId>org.demo</groupId>"
            f"<artifactId>{artifact}</artifactId><version>1</version>"
            f"<dependencies>{items}</dependencies></project>")


PAGES = {
    pom_url(REPO, "org.demo", "a", "1"):
        pom("a", [("b", "compile"), ("t", "test"), ("gone", "compile")]),
    pom_url(REPO, "org.demo", "b", "1"): pom("b", [("a", "runtime")]),
}


def fake_fetch(url):
    """Заменяет скачивание: отдаёт заготовленные pom по адресу."""
    if url not in PAGES:
        raise PomError(f"нет такого pom: {url}")
    return PAGES[url]


class MavenGraphTest(unittest.TestCase):
    """Граф из Maven-пакетов без сети."""

    def setUp(self):
        """Строим граф от org.demo:a:1."""
        self.root = "org.demo:a:1"
        children = make_children(REPO, self.root, fake_fetch)
        with contextlib.redirect_stderr(io.StringIO()):
            self.result = build_graph(self.root, children, BIG_DEPTH)

    def test_test_scope_skipped(self):
        """Зависимость со scope test в граф не попадает."""
        self.assertNotIn("org.demo:t:1", self.result.edges)

    def test_cycle_in_maven(self):
        """Цикл a -> b -> a находится."""
        self.assertEqual(
            self.result.cycles,
            [["org.demo:a:1", "org.demo:b:1", "org.demo:a:1"]],
        )

    def test_missing_pom_is_warning(self):
        """Недоступный pom у не-корня не ломает всё построение."""
        self.assertIn("org.demo:gone:1", self.result.edges)

    def test_root_error_raised(self):
        """Ошибка у корневого пакета пробрасывается."""
        children = make_children(REPO, "org.demo:zzz:1", fake_fetch)
        with self.assertRaises(PomError):
            children("org.demo:zzz:1")


class MainTest(unittest.TestCase):
    """Запуск main в тестовом режиме."""

    def run_main(self, repo_text, package, depth):
        """Запускает main с временными файлами, возвращает (код, вывод)."""
        folder = tempfile.mkdtemp()
        repo_path = os.path.join(folder, "repo.txt")
        config_path = os.path.join(folder, "c.ini")
        with open(repo_path, "w", encoding="utf-8") as file:
            file.write(repo_text)
        with open(config_path, "w", encoding="utf-8") as file:
            file.write("[settings]\npackage_name = %s\nrepository = %s\n"
                       "test_mode = true\nversion = 1\nmax_depth = %s\n"
                       % (package, repo_path, depth))
        out = io.StringIO()
        with contextlib.redirect_stdout(out), \
                contextlib.redirect_stderr(io.StringIO()):
            code = main(["--config", config_path])
        return code, out.getvalue()

    def test_ok(self):
        """Обычный запуск печатает граф."""
        code, output = self.run_main("A: B\nB:\n", "A", 3)
        self.assertEqual(code, 0)
        self.assertIn("A -> B", output)

    def test_unknown_package(self):
        """Пакета нет в репозитории: код 1."""
        code, _ = self.run_main("A: B\n", "Z", 3)
        self.assertEqual(code, 1)


if __name__ == "__main__":
    unittest.main()
