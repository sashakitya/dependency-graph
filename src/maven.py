"""Получение прямых зависимостей Maven-пакета по URL репозитория.

Этап 2: модуль появился на втором этапе. Он скачивает pom.xml пакета,
всех его родителей и подключённые BOM-файлы, а разбором занимается
модуль pom. Менеджеры пакетов не используются, только стандартный urllib.
"""

import urllib.error
import urllib.request

from src.pom import (
    PomError,
    collect_properties,
    import_boms,
    managed_entries,
    parent_coordinates,
    parse_pom,
    root_dependencies,
)

POM_TIMEOUT_SECONDS = 15
MAX_PARENT_DEPTH = 10
MAX_IMPORT_DEPTH = 5
HTTP_NOT_FOUND = 404


def pom_url(repository, group, artifact, version):
    """Собирает адрес pom-файла в репозитории Maven."""
    base = repository.rstrip("/")
    path = group.replace(".", "/")
    return f"{base}/{path}/{artifact}/{version}/{artifact}-{version}.pom"


def fetch_text(url):
    """Скачивает текст по URL. Любая сетевая проблема даёт PomError."""
    try:
        with urllib.request.urlopen(url, timeout=POM_TIMEOUT_SECONDS) as page:
            return page.read().decode("utf-8")
    except urllib.error.HTTPError as error:
        if error.code == HTTP_NOT_FOUND:
            raise PomError(f"pom.xml не найден (проверьте имя и версию): "
                           f"{url}")
        raise PomError(f"сервер ответил ошибкой {error.code}: {url}")
    except urllib.error.URLError as error:
        raise PomError(f"не удалось подключиться к репозиторию: "
                       f"{error.reason}")
    except (OSError, UnicodeDecodeError) as error:
        raise PomError(f"не удалось получить {url}: {error}")


def load_chain(repository, coordinates, fetch):
    """Возвращает деревья pom пакета и его родителей (сначала сам пакет)."""
    roots = []
    for _ in range(MAX_PARENT_DEPTH):
        text = fetch(pom_url(repository, *coordinates))
        root = parse_pom(text)
        roots.append(root)
        coordinates = parent_coordinates(root)
        if coordinates is None:
            break
    return roots


def merge_properties(roots):
    """Объединяет свойства: у родителей берём, дочерние их перекрывают."""
    props = {}
    for root in reversed(roots):
        props.update(collect_properties(root))
    return props


def bom_managed(repository, coordinates, fetch, depth):
    """Версии из BOM-файла, подключённого через scope import."""
    roots = load_chain(repository, coordinates, fetch)
    props = merge_properties(roots)
    return merge_managed(roots, props, repository, fetch, depth)


def merge_managed(roots, props, repository, fetch, depth=0):
    """Объединяет dependencyManagement цепочки родителей и их BOM.

    Сначала берутся версии из подключённых BOM, потом поверх них
    записи самого pom, потому что явные записи важнее импортных.
    """
    managed = {}
    for root in reversed(roots):
        if depth < MAX_IMPORT_DEPTH:
            for coordinates in import_boms(root, props):
                managed.update(
                    bom_managed(repository, coordinates, fetch, depth + 1)
                )
        managed.update(managed_entries(root, props))
    return managed


def get_direct_dependencies(config, fetch=fetch_text):
    """Возвращает список прямых зависимостей пакета из config.

    Учитываются зависимости, унаследованные от родительских pom.
    Параметр fetch можно заменить в тестах, чтобы не ходить в сеть.
    """
    group, artifact = config.package_name.split(":")
    coordinates = (group, artifact, config.version)
    roots = load_chain(config.repository, coordinates, fetch)
    props = merge_properties(roots)
    managed = merge_managed(roots, props, config.repository, fetch)
    found = {}
    for root in reversed(roots):
        for dep in root_dependencies(root, props, managed):
            found[dep.name] = dep
    return list(found.values())
