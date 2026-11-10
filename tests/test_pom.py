"""Тесты разбора pom.xml и сбора зависимостей (этап 2)."""

import unittest
import urllib.error
from unittest import mock

from src.config import Config
from src.maven import fetch_text, get_direct_dependencies, pom_url
from src.pom import PomError, parse_pom

REPO = "https://repo.example.org/maven2"

CHILD = """<project xmlns="http://maven.apache.org/POM/4.0.0">
  <parent>
    <groupId>org.demo</groupId>
    <artifactId>demo-parent</artifactId>
    <version>5</version>
  </parent>
  <artifactId>demo-lib</artifactId>
  <version>1.0</version>
  <properties><guava.version>31.0</guava.version></properties>
  <dependencies>
    <dependency>
      <groupId>com.google.guava</groupId>
      <artifactId>guava</artifactId>
      <version>${guava.version}</version>
    </dependency>
    <dependency>
      <groupId>org.slf4j</groupId>
      <artifactId>slf4j-api</artifactId>
    </dependency>
    <dependency>
      <groupId>org.demo</groupId>
      <artifactId>jupiter</artifactId>
      <scope>test</scope>
    </dependency>
    <dependency>
      <groupId>junit</groupId>
      <artifactId>junit</artifactId>
      <version>4.13</version>
      <scope>test</scope>
      <optional>true</optional>
    </dependency>
  </dependencies>
</project>"""

PARENT = """<project>
  <groupId>org.demo</groupId>
  <artifactId>demo-parent</artifactId>
  <version>5</version>
  <dependencyManagement><dependencies>
    <dependency>
      <groupId>org.slf4j</groupId>
      <artifactId>slf4j-api</artifactId>
      <version>2.0.9</version>
    </dependency>
    <dependency>
      <groupId>org.demo</groupId>
      <artifactId>demo-bom</artifactId>
      <version>7</version>
      <type>pom</type>
      <scope>import</scope>
    </dependency>
  </dependencies></dependencyManagement>
  <dependencies>
    <dependency>
      <groupId>org.demo</groupId>
      <artifactId>common</artifactId>
      <version>${project.version}</version>
    </dependency>
  </dependencies>
</project>"""


BOM = """<project>
  <groupId>org.demo</groupId>
  <artifactId>demo-bom</artifactId>
  <version>7</version>
  <dependencyManagement><dependencies>
    <dependency>
      <groupId>org.demo</groupId>
      <artifactId>jupiter</artifactId>
      <version>5.10.1</version>
    </dependency>
  </dependencies></dependencyManagement>
</project>"""


def make_config():
    """Конфигурация для тестов с адресом-заглушкой."""
    return Config("org.demo:demo-lib", REPO, False, "1.0", 3)


def fake_fetch(url):
    """Заменяет скачивание: отдаёт готовые pom-файлы по адресу."""
    pages = {
        pom_url(REPO, "org.demo", "demo-lib", "1.0"): CHILD,
        pom_url(REPO, "org.demo", "demo-parent", "5"): PARENT,
        pom_url(REPO, "org.demo", "demo-bom", "7"): BOM,
    }
    if url not in pages:
        raise PomError(f"нет такого pom: {url}")
    return pages[url]


class PomTest(unittest.TestCase):
    """Проверки разбора pom и работы с родителем."""

    def setUp(self):
        """Один раз получаем зависимости в словарь по имени."""
        deps = get_direct_dependencies(make_config(), fake_fetch)
        self.deps = {dep.name: dep for dep in deps}

    def test_property_is_resolved(self):
        """${guava.version} заменяется на 31.0."""
        self.assertEqual(self.deps["com.google.guava:guava"].version, "31.0")

    def test_version_from_management(self):
        """Версия slf4j берётся из dependencyManagement родителя."""
        self.assertEqual(self.deps["org.slf4j:slf4j-api"].version, "2.0.9")

    def test_inherited_dependency(self):
        """Зависимость родителя попадает в список, а ${project.version}
        подставляется версией самого пакета, как делает Maven."""
        common = self.deps["org.demo:common"]
        self.assertEqual(common.version, "1.0")

    def test_version_from_bom(self):
        """Версия берётся из BOM, подключённого через scope import."""
        self.assertEqual(self.deps["org.demo:jupiter"].version, "5.10.1")

    def test_scope_and_optional(self):
        """Читаются scope и optional."""
        junit = self.deps["junit:junit"]
        self.assertEqual(junit.scope, "test")
        self.assertTrue(junit.optional)
        self.assertEqual(self.deps["org.slf4j:slf4j-api"].scope, "compile")

    def test_pom_url(self):
        """Адрес pom собирается по правилам Maven."""
        url = pom_url(REPO + "/", "org.apache.commons", "commons-lang3",
                      "3.14.0")
        self.assertEqual(
            url,
            REPO + "/org/apache/commons/commons-lang3/3.14.0/"
                   "commons-lang3-3.14.0.pom",
        )

    def test_broken_xml(self):
        """Сломанный XML даёт PomError."""
        with self.assertRaises(PomError):
            parse_pom("<project><oops>")

    def test_unknown_package(self):
        """Если pom не найден, ошибка пробрасывается."""
        config = Config("org.demo:missing", REPO, False, "1.0", 3)
        with self.assertRaises(PomError):
            get_direct_dependencies(config, fake_fetch)

    def test_fetch_404(self):
        """Ответ 404 превращается в понятный PomError."""
        error = urllib.error.HTTPError("u", 404, "nf", {}, None)
        with mock.patch("urllib.request.urlopen", side_effect=error):
            with self.assertRaises(PomError):
                fetch_text("https://x/y.pom")

    def test_fetch_no_network(self):
        """Нет сети: тоже PomError."""
        error = urllib.error.URLError("no network")
        with mock.patch("urllib.request.urlopen", side_effect=error):
            with self.assertRaises(PomError):
                fetch_text("https://x/y.pom")


if __name__ == "__main__":
    unittest.main()
