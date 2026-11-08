"""Тесты для модуля config (этап 1)."""

import os
import tempfile
import unittest

from src.config import ConfigError, load_config

GOOD = """[settings]
package_name = org.apache.commons:commons-lang3
repository = https://repo1.maven.org/maven2
test_mode = false
version = 3.14.0
max_depth = 3
"""


class ConfigTest(unittest.TestCase):
    """Проверки чтения и валидации конфигурации."""

    def write(self, text):
        """Создаёт временный INI-файл и возвращает путь к нему."""
        handle, path = tempfile.mkstemp(suffix=".ini")
        with os.fdopen(handle, "w", encoding="utf-8") as file:
            file.write(text)
        self.addCleanup(os.remove, path)
        return path

    def test_good_config(self):
        """Правильный файл читается без ошибок."""
        config = load_config(self.write(GOOD))
        self.assertEqual(config.max_depth, 3)
        self.assertFalse(config.test_mode)

    def test_missing_file(self):
        """Несуществующий файл даёт ConfigError."""
        with self.assertRaises(ConfigError):
            load_config("no_such_file.ini")

    def test_missing_key(self):
        """Если нет ключа version, будет ошибка."""
        text = GOOD.replace("version = 3.14.0\n", "")
        with self.assertRaises(ConfigError):
            load_config(self.write(text))

    def test_bad_depth(self):
        """Глубина не число и глубина меньше единицы."""
        for bad in ("abc", "0", "-2"):
            text = GOOD.replace("max_depth = 3", f"max_depth = {bad}")
            with self.assertRaises(ConfigError):
                load_config(self.write(text))

    def test_bad_bool(self):
        """test_mode не true/false."""
        text = GOOD.replace("test_mode = false", "test_mode = maybe")
        with self.assertRaises(ConfigError):
            load_config(self.write(text))

    def test_bad_url(self):
        """URL без http/https."""
        text = GOOD.replace("https://repo1.maven.org/maven2", "ftp://x")
        with self.assertRaises(ConfigError):
            load_config(self.write(text))

    def test_bad_package_name(self):
        """Имя пакета без двоеточия."""
        text = GOOD.replace("org.apache.commons:commons-lang3", "lang3")
        with self.assertRaises(ConfigError):
            load_config(self.write(text))

    def test_test_mode_missing_file(self):
        """В тестовом режиме файл репозитория должен существовать."""
        text = GOOD.replace("test_mode = false", "test_mode = true")
        text = text.replace("org.apache.commons:commons-lang3", "A")
        text = text.replace("https://repo1.maven.org/maven2", "nope.txt")
        with self.assertRaises(ConfigError):
            load_config(self.write(text))


if __name__ == "__main__":
    unittest.main()
