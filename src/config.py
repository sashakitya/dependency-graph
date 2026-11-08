"""Чтение и проверка конфигурационного файла формата INI.

Этап 1: модуль появился в первом коммите. Он читает пять параметров
пользователя и проверяет каждый из них. На следующих этапах набор
параметров не менялся, поэтому этот модуль почти не трогали.
"""

import configparser
import os
import re
from dataclasses import dataclass

SECTION = "settings"
MIN_DEPTH = 1
URL_PREFIXES = ("http://", "https://")
TEST_NAME_PATTERN = re.compile(r"^[A-Z]+$")
MAVEN_NAME_PATTERN = re.compile(r"^[\w.\-]+:[\w.\-]+$")
TRUE_VALUES = ("true", "yes", "1", "on")
FALSE_VALUES = ("false", "no", "0", "off")


class ConfigError(Exception):
    """Ошибка в конфигурационном файле: нет файла, ключа или значение
    не подходит."""


@dataclass
class Config:
    """Все параметры, которые задаёт пользователь."""

    package_name: str
    repository: str
    test_mode: bool
    version: str
    max_depth: int

    def as_pairs(self):
        """Возвращает параметры как список пар (ключ, значение)."""
        return [
            ("package_name", self.package_name),
            ("repository", self.repository),
            ("test_mode", self.test_mode),
            ("version", self.version),
            ("max_depth", self.max_depth),
        ]


def read_value(parser, key):
    """Достаёт строку по ключу и проверяет, что она не пустая."""
    if not parser.has_option(SECTION, key):
        raise ConfigError(f"в секции [{SECTION}] нет параметра '{key}'")
    value = parser.get(SECTION, key).strip()
    if not value:
        raise ConfigError(f"параметр '{key}' пустой")
    return value


def parse_bool(text):
    """Превращает строку вида true/false в bool."""
    lowered = text.lower()
    if lowered in TRUE_VALUES:
        return True
    if lowered in FALSE_VALUES:
        return False
    raise ConfigError(
        f"параметр 'test_mode' должен быть true или false, получено '{text}'"
    )


def parse_depth(text):
    """Превращает строку в число и проверяет, что оно не меньше минимума."""
    try:
        depth = int(text)
    except ValueError:
        raise ConfigError(
            f"параметр 'max_depth' должен быть целым числом, "
            f"получено '{text}'"
        )
    if depth < MIN_DEPTH:
        raise ConfigError(
            f"параметр 'max_depth' не может быть меньше {MIN_DEPTH}"
        )
    return depth


def check_package_name(name, test_mode):
    """Проверяет имя пакета: большие латинские буквы в тестовом режиме,
    иначе формат Maven groupId:artifactId."""
    if test_mode and not TEST_NAME_PATTERN.match(name):
        raise ConfigError(
            f"в тестовом режиме имя пакета - большие латинские буквы, "
            f"получено '{name}'"
        )
    if not test_mode and not MAVEN_NAME_PATTERN.match(name):
        raise ConfigError(
            f"имя пакета должно быть в формате groupId:artifactId, "
            f"получено '{name}'"
        )


def check_repository(repository, test_mode):
    """Проверяет URL (обычный режим) или путь к файлу (тестовый режим)."""
    if test_mode and not os.path.isfile(repository):
        raise ConfigError(f"файл тестового репозитория не найден: "
                          f"'{repository}'")
    if not test_mode and not repository.startswith(URL_PREFIXES):
        raise ConfigError(
            f"URL репозитория должен начинаться с http:// или https://, "
            f"получено '{repository}'"
        )


def load_config(path):
    """Читает INI-файл по пути path и возвращает проверенный Config."""
    if not os.path.isfile(path):
        raise ConfigError(f"конфигурационный файл не найден: '{path}'")
    parser = configparser.ConfigParser()
    try:
        parser.read(path, encoding="utf-8")
    except configparser.Error as error:
        raise ConfigError(f"не удалось разобрать INI-файл: {error}")
    if not parser.has_section(SECTION):
        raise ConfigError(f"в файле нет секции [{SECTION}]")
    test_mode = parse_bool(read_value(parser, "test_mode"))
    config = Config(
        package_name=read_value(parser, "package_name"),
        repository=read_value(parser, "repository"),
        test_mode=test_mode,
        version=read_value(parser, "version"),
        max_depth=parse_depth(read_value(parser, "max_depth")),
    )
    check_package_name(config.package_name, test_mode)
    check_repository(config.repository, test_mode)
    return config
