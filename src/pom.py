"""Разбор файла pom.xml без сторонних библиотек.

Этап 2: модуль появился на втором этапе. Он превращает текст pom.xml
в список прямых зависимостей. Умеет подставлять свойства вида
${имя}, брать версию из dependencyManagement и работать с родительским
pom. Сеть здесь не используется, поэтому модуль легко тестировать.
"""

import re
import xml.etree.ElementTree as ET
from dataclasses import dataclass

PLACEHOLDER = re.compile(r"\$\{([^}]+)\}")
MAX_RESOLVE_PASSES = 10
DEFAULT_SCOPE = "compile"
TRUE_TEXT = "true"
IMPORT_SCOPE = "import"
IDENTITY_KEYS = ("groupId", "artifactId", "version")


class PomError(Exception):
    """Ошибка при получении или разборе pom.xml."""


@dataclass(frozen=True)
class Dependency:
    """Одна зависимость из pom.xml."""

    group: str
    artifact: str
    version: str
    scope: str
    optional: bool

    @property
    def name(self):
        """Имя в формате groupId:artifactId."""
        return f"{self.group}:{self.artifact}"


def parse_pom(text):
    """Превращает текст pom.xml в дерево, убрав пространства имён."""
    try:
        root = ET.fromstring(text)
    except ET.ParseError as error:
        raise PomError(f"pom.xml не удалось разобрать: {error}")
    for element in root.iter():
        if isinstance(element.tag, str) and "}" in element.tag:
            element.tag = element.tag.split("}", 1)[1]
    return root


def child_text(element, tag):
    """Текст дочернего тега или None, если тега или текста нет."""
    child = element.find(tag)
    if child is None or not child.text:
        return None
    return child.text.strip()


def parent_coordinates(root):
    """Координаты родительского pom (group, artifact, version) или None."""
    parent = root.find("parent")
    if parent is None:
        return None
    values = [child_text(parent, key) for key in IDENTITY_KEYS]
    if not all(values):
        return None
    return tuple(values)


def collect_properties(root):
    """Собирает свойства pom: теги из <properties> и project.*."""
    props = {}
    parent = root.find("parent")
    for key in ("groupId", "version"):
        value = child_text(parent, key) if parent is not None else None
        if value:
            props[f"project.{key}"] = value
            props[f"project.parent.{key}"] = value
    for key in IDENTITY_KEYS:
        value = child_text(root, key)
        if value:
            props[f"project.{key}"] = value
    section = root.find("properties")
    if section is not None:
        for element in section:
            if element.text:
                props[element.tag] = element.text.strip()
    return props


def resolve(text, props):
    """Подставляет ${имя} из props. Неизвестные имена остаются как есть."""
    for _ in range(MAX_RESOLVE_PASSES):
        replaced = PLACEHOLDER.sub(
            lambda match: props.get(match.group(1), match.group(0)), text
        )
        if replaced == text:
            break
        text = replaced
    return text


def resolved_text(element, tag, props):
    """Текст тега с подставленными свойствами или пустая строка."""
    return resolve(child_text(element, tag) or "", props)


def managed_entries(root, props):
    """Версии и области из dependencyManagement: имя -> словарь."""
    entries = {}
    path = "dependencyManagement/dependencies/dependency"
    for element in root.findall(path):
        group = resolved_text(element, "groupId", props)
        artifact = resolved_text(element, "artifactId", props)
        entries[f"{group}:{artifact}"] = {
            "version": resolved_text(element, "version", props),
            "scope": child_text(element, "scope"),
        }
    return entries


def import_boms(root, props):
    """Координаты BOM-файлов, подключённых через scope import."""
    boms = []
    path = "dependencyManagement/dependencies/dependency"
    for element in root.findall(path):
        if child_text(element, "scope") != IMPORT_SCOPE:
            continue
        boms.append(tuple(
            resolved_text(element, key, props) for key in IDENTITY_KEYS
        ))
    return boms


def parse_dependency(element, props, managed):
    """Собирает Dependency из тега <dependency>."""
    group = resolved_text(element, "groupId", props)
    artifact = resolved_text(element, "artifactId", props)
    known = managed.get(f"{group}:{artifact}", {})
    version = resolved_text(element, "version", props)
    scope = child_text(element, "scope")
    optional = child_text(element, "optional")
    return Dependency(
        group=group,
        artifact=artifact,
        version=version or known.get("version") or "",
        scope=scope or known.get("scope") or DEFAULT_SCOPE,
        optional=(optional or "").lower() == TRUE_TEXT,
    )


def root_dependencies(root, props, managed):
    """Зависимости, объявленные прямо в этом pom (не в management)."""
    return [
        parse_dependency(element, props, managed)
        for element in root.findall("dependencies/dependency")
    ]
