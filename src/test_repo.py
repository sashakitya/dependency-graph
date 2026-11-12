"""Тестовый репозиторий: граф зависимостей из текстового файла.

Этап 3: модуль появился на третьем этапе. Пакеты в файле называются
большими латинскими буквами. Одна строка описывает один пакет:

    A: B C

значит, что A зависит от B и C. Пустые строки и строки, которые
начинаются с #, пропускаются.
"""

import re

NAME_PATTERN = re.compile(r"^[A-Z]+$")
COMMENT_MARK = "#"
SEPARATOR = ":"


class RepoError(Exception):
    """Ошибка в файле тестового репозитория."""


def read_lines(path):
    """Читает файл и возвращает пары (номер строки, текст)."""
    try:
        with open(path, encoding="utf-8") as file:
            text = file.read()
    except (OSError, UnicodeDecodeError) as error:
        raise RepoError(f"не удалось прочитать '{path}': {error}")
    return list(enumerate(text.splitlines(), start=1))


def check_name(name, number):
    """Проверяет, что имя состоит из больших латинских букв."""
    if not NAME_PATTERN.match(name):
        raise RepoError(
            f"строка {number}: имя пакета '{name}' должно состоять "
            f"из больших латинских букв"
        )


def parse_line(text, number):
    """Разбирает строку 'A: B C' в пару (имя, список зависимостей)."""
    if SEPARATOR not in text:
        raise RepoError(f"строка {number}: нет символа '{SEPARATOR}'")
    name, _, rest = text.partition(SEPARATOR)
    name = name.strip()
    check_name(name, number)
    children = []
    for child in rest.split():
        check_name(child, number)
        if child not in children:
            children.append(child)
    return name, children


def parse_test_repo(path):
    """Читает файл и возвращает словарь: пакет -> его зависимости."""
    repo = {}
    for number, line in read_lines(path):
        text = line.strip()
        if not text or text.startswith(COMMENT_MARK):
            continue
        name, children = parse_line(text, number)
        if name in repo:
            raise RepoError(f"строка {number}: пакет '{name}' описан дважды")
        repo[name] = children
    return repo


def known_packages(repo):
    """Все имена пакетов, которые встречаются в репозитории."""
    names = set(repo)
    for children in repo.values():
        names.update(children)
    return names
