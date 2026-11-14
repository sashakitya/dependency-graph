# dependency-graph

Инструмент визуализации графа зависимостей Maven-пакетов. Готовые менеджеры
пакетов не используются: всё написано на Python 3 со стандартной
библиотекой (urllib, xml, configparser). Сторонние библиотеки ставить не
нужно.

## Что умеет

- читает настройки из INI-файла и проверяет их;
- скачивает pom.xml пакета из Maven-репозитория и достаёт прямые
  зависимости (свойства `${...}`, dependencyManagement, родительские pom,
  BOM с scope import);
- строит граф зависимостей с учётом транзитивности (DFS с рекурсией),
  ограничением глубины и обработкой циклов;
- работает с тестовым репозиторием из текстового файла;
- показывает обратные зависимости: какие пакеты зависят от заданного
  (режим --reverse).

В граф попадают только зависимости со scope compile и runtime, без
optional. Так Maven считает транзитивные зависимости.

## Настройки (config.ini, секция [settings])

- package_name: имя пакета, формат groupId:artifactId (в тестовом режиме
  большие латинские буквы, например A)
- repository: URL репозитория или путь к файлу тестового репозитория
- test_mode: true или false, режим работы с тестовым репозиторием
- version: версия пакета (в тестовом режиме не используется)
- max_depth: максимальная глубина анализа, целое число от 1. Корень
  находится на глубине 0, поэтому глубина 1 даёт корень и его прямые
  зависимости.

Параметр командной строки:

- --config ПУТЬ: файл настроек (по умолчанию config.ini)
- --reverse ПАКЕТ: вместо графа показать пакеты, которые зависят от ПАКЕТ

## Формат файла тестового репозитория

Одна строка описывает один пакет. Запись `A: B C` значит, что A зависит
от B и C. Имена состоят из больших латинских букв. Пустые строки и строки
с # в начале пропускаются. Пакет, у которого нет своей строки, считается
пакетом без зависимостей. Примеры лежат в папке examples.

## Сборка и запуск

Сборка не нужна, достаточно Python 3.9 или новее.

    python3 -m src.main --config config.ini

Или скрипты run.sh (Linux, macOS) и run.bat (Windows).

Обратные зависимости пакета:

    python3 -m src.main --config examples/test_ok.ini --reverse E

В тестовом режиме поиск идёт по всему файлу репозитория. В режиме Maven
у Maven Central нет обратного индекса, поэтому ищется среди пакетов графа,
построенного от пакета из конфигурации (до max_depth). Имя можно писать
без версии: groupId:artifactId. Если версий в графе несколько, программа
попросит уточнить.

## Тесты

    python3 -m unittest discover -s tests -t .

Команду нужно запускать из корня проекта.

## Справочник команд

Все команды выполняются в терминале в папке проекта.

Получить проект (например, в Codespace):

    git clone https://github.com/sashakitya/dependency-graph
    cd dependency-graph

Посмотреть историю этапов и теги:

    git log --oneline
    git tag

Переключиться на этап и вернуться обратно (stage-1, stage-2, stage-3,
stage-4):

    git checkout stage-1
    git checkout main

Показать, какие файлы изменились между этапами:

    git diff stage-1 stage-2 --stat
    git diff stage-2 stage-3 --stat
    git diff stage-3 stage-4 --stat

Этап 1 (настройки):

    git checkout stage-1
    python3 -m src.main
    python3 -m src.main --config no_such_file.ini
    python3 -m unittest discover -s tests -t .

Этап 2 (зависимости из pom.xml):

    git checkout stage-2
    python3 -m src.main

Этап 3 (граф, тестовый режим):

    git checkout stage-3
    python3 -m src.main --config examples/test_ok.ini
    python3 -m src.main --config examples/test_depth.ini
    python3 -m src.main --config examples/test_cycle.ini
    python3 -m src.main --config examples/test_leaf.ini
    python3 -m src.main --config examples/test_missing.ini
    python3 -m src.main

Этап 4 (обратные зависимости):

    git checkout main
    python3 -m src.main --config examples/test_ok.ini --reverse E
    python3 -m src.main --config examples/test_ok.ini --reverse G
    python3 -m src.main --config examples/test_ok.ini --reverse A
    python3 -m src.main --config examples/test_depth.ini --reverse G
    python3 -m src.main --config examples/test_cycle.ini --reverse A
    python3 -m src.main --config examples/test_ok.ini --reverse Z
    python3 -m src.main --reverse com.google.code.findbugs:jsr305

В конце всегда вернуться на последнюю версию: `git checkout main`.

## Примеры

Тестовый репозиторий (examples/test_repo.txt):

    python3 -m src.main --config examples/test_ok.ini
    Граф зависимостей A (максимальная глубина 5)
      A -> B, C
      B -> D, E
      D -> (нет зависимостей)
      E -> G
      G -> (нет зависимостей)
      C -> E, F
      F -> (нет зависимостей)

Ограничение глубины (examples/test_depth.ini):

    python3 -m src.main --config examples/test_depth.ini
    Граф зависимостей A (максимальная глубина 1)
      A -> B, C
      B -> (достигнута максимальная глубина)
      C -> (достигнута максимальная глубина)

Цикл (examples/test_cycle.ini):

    python3 -m src.main --config examples/test_cycle.ini
    ...
      Цикл: A -> B -> C -> A

Обратные зависимости (examples/test_ok.ini, пакет G):

    python3 -m src.main --config examples/test_ok.ini --reverse G
    Обратные зависимости G (максимальная глубина 5)
      G <- E
      E <- B, C
      B <- A
      A <- (от него никто не зависит)
      C <- A

Другие конфиги в examples: test_leaf.ini (пакет без зависимостей),
test_missing.ini (пакета нет в репозитории, будет ошибка).

Настоящий Maven-репозиторий: в config.ini укажите test_mode = false,
пакет, версию и URL https://repo1.maven.org/maven2.

## Описание функций

Файлы лежат в папке src.

config.py (настройки):

- load_config: читает INI-файл и возвращает проверенные настройки
- read_value: достаёт значение по ключу, ругается на отсутствие и пустоту
- parse_bool, parse_depth: превращают текст в true/false и в число
- check_package_name, check_repository: проверяют имя пакета и адрес
  репозитория (или файл в тестовом режиме)
- Config.as_pairs: настройки в виде пар ключ-значение

pom.py (разбор pom.xml):

- parse_pom: превращает текст XML в дерево, убирает пространства имён
- child_text: текст дочернего тега или None
- parent_coordinates: данные родительского pom
- collect_properties: собирает свойства из pom (в том числе project.version)
- resolve, resolved_text: подставляют значения вместо `${имя}`
- managed_entries: версии из dependencyManagement
- import_boms: BOM-файлы, подключённые через scope import
- parse_dependency, root_dependencies: собирают список зависимостей

maven.py (получение зависимостей из репозитория):

- pom_url: адрес pom-файла в репозитории Maven
- fetch_text: скачивает текст по URL, сетевые ошибки превращает в понятные
- load_chain: скачивает pom пакета и всех его родителей
- merge_properties, merge_managed, bom_managed: объединяют свойства и
  версии родителей и BOM
- dependencies_of, get_direct_dependencies: прямые зависимости пакета
- graph_children: оставляет для графа только compile и runtime без optional
- load_children, make_children: зависимости узла для графа, с кэшем

graph.py (граф):

- build_graph: рекурсивный DFS с глубиной и поиском циклов
- record_cycle: запоминает найденный цикл
- invert_edges: переворачивает граф (кто от кого зависит)
- format_graph, format_cycles: вывод графа и циклов

test_repo.py (тестовый репозиторий):

- parse_test_repo: читает файл и возвращает граф
- read_lines, parse_line, check_name: чтение и проверка строк файла
- known_packages: все имена пакетов в файле

reverse.py (обратные зависимости):

- reverse_graph: переворачивает граф и запускает тот же DFS
- find_target: ищет пакет по имени (можно без версии)
- all_nodes: все узлы графа

main.py (запуск):

- main: читает настройки, выбирает режим, возвращает код выхода
- parse_args: разбор аргументов командной строки
- make_source: выбирает источник зависимостей (файл или Maven)
- run, run_forward, run_reverse: обычный режим и режим --reverse
- print_graph, print_reverse: вывод на экран

## История этапов

- Этап 1: config.py, main.py, тесты проверки параметров. Программа
  печатала параметры.
- Этап 2: pom.py (разбор XML), maven.py (скачивание, родительские pom),
  tests/test_pom.py. Вывод параметров убран, печатались прямые
  зависимости.
- Этап 3: graph.py (рекурсивный DFS, глубина, циклы), test_repo.py
  (тестовый режим), в maven.py добавлены зависимости для графа с кэшем,
  main.py теперь строит и печатает граф. tests/test_graph.py.
- Этап 4: reverse.py (переворот графа и поиск пакета), флаг --reverse
  в main.py, в graph.py добавлены invert_edges и параметры стрелки для
  вывода. Алгоритм обхода остался тем же. tests/test_reverse.py.
