# Code Memory

Тренажёр запоминания кода: библиотека задач, пословная/посимвольная тренировка,
карточки, статистика и импорт задач LeetCode.

## Запуск

```bash
python main.py
```

Зависимости: Python 3.12+, PySide6, Pygments. База по умолчанию:
`data/code_memory.db`, иначе `~/.local/share/code-memory/code_memory.db`.
Путь можно задать через `--database` или `CODE_MEMORY_DB`.

Лексер: по умолчанию Pygments, старый ручной можно включить так:

```bash
python main.py --lexer builtin
```

## Фактическая архитектура

```
main.py
└── src/code_memory/main.py      сборка приложения, SQLite, DI
    ├── domain/                  бизнес-модель без Qt и SQLite
    │   ├── values.py            константы стадий, LearningStatus, CharacterState
    │   ├── entities.py          Student, Task, Solution, Snippet, SnippetProgress, Mask
    │   ├── session.py           TrainingSession, Metrics (ввод, страйки, LineDrill)
    │   ├── comparison.py        CodeComparator, SimilarityResult
    │   ├── fail_rules.py        Verdict, FailRule, StrikeFailRule, AccuracyFailRule
    │   ├── repetition.py        карточки, события, настройки, RepetitionScheduler
    │   ├── remediation.py       ErrorMemory, ErrorHotspot, LineDrill
    │   ├── forecast.py          прогноз освоения
    │   └── ports.py             ClockPort, LexerPort, Lexeme
    ├── application/             сценарии
    │   ├── library.py           LibraryService
    │   ├── training.py          TrainService
    │   ├── training_result.py   TrainingResultMixin: результат, история, повторение
    │   ├── repetition.py        RepetitionService
    │   ├── stats.py             StatsService
    │   ├── settings.py          SettingsService, repetition_settings()
    │   ├── importing.py         TaskImportService, IdeaImportService
    │   ├── dto.py               view-модели для GUI
    │   └── ports.py             репозитории, UnitOfWork, провайдеры
    ├── infrastructure/          SQLite, Pygments, LeetCode
    │   ├── sqlite/migrator.py   SchemaMigrator: версия, бэкапы, миграции
    │   ├── sqlite/schema_steps.py  SchemaStepsMixin: шаги схемы (повторение, условия)
    │   ├── sqlite/rows.py       stamp()/moment(): строки БД ↔ datetime
    │   ├── sqlite/unit_of_work.py             SQLiteUnitOfWork
    │   ├── sqlite/library_repository.py       SQLiteLibraryRepository
    │   ├── sqlite/learning_repository.py      SQLiteLearningRepository
    │   ├── sqlite/repetition_repository.py    SQLiteRepetitionRepository
    │   ├── sqlite/profile_repository.py       SQLiteProfileRepository
    │   ├── sqlite/problems.py   SQLiteProblemRepository
    │   ├── adapters.py          SystemClock, CodeLexer
    │   ├── leetcode.py          LeetCodeProvider
    │   └── lexer/               ручной лексер (--lexer builtin)
    │       ├── keywords.py      таблица ключевых слов по языкам
    │       ├── symbols.py       пунктуация, операторы, правила комментариев
    │       └── tokenizer.py     Token, tokenize()
    └── gui/                     Qt
        ├── window.py            MainWindow: навигация, меню, сборка
        ├── library.py           LibraryScreen
        ├── library_menu.py      LibraryContextMenuMixin (контекстное меню)
        ├── library_dialogs.py   LibraryDialogsMixin (диалоги задачи/решения/сниппета)
        ├── train.py             TrainScreen
        ├── repetition.py        RepetitionScreen
        ├── progress.py          RepetitionProgressScreen
        ├── stats.py             StatsScreen
        ├── settings.py          SettingsScreen
        ├── dialogs.py           EntityDialog, SolutionDialog, RepetitionProgressDialog
        ├── charts/              speed.py, repetition.py, workload.py, keyboard.py
        ├── controller.py        ApplicationController
        ├── canvas.py            CodeCanvas
        ├── ideas.py             IdeaImportScreen
        ├── importing.py         ImportDialog, ProblemDialog
        ├── attachments.py       SnippetPickerDialog
        └── theme.py             THEMES, ThemeManager
```

Файлов больше 400 строк в проекте нет: домен, сервисы, экраны и графики
разрезаны по смыслу. Слои и запреты на импорты зафиксированы в `.importlinter`
(`gui → infrastructure → application → domain`; `domain` без Qt/SQLite/Pygments;
`sqlite3` только в `infrastructure`).

## Проверки

```bash
.venv/bin/ruff check src main.py      # линтер
.venv/bin/ruff format --check src     # форматирование
.venv/bin/lint-imports                # контракты слоёв
.venv/bin/pytest                      # тесты (сейчас отсутствуют)
```

Установка инструментов: `.venv/bin/pip install -e ".[dev]"`.
Текущий долг: 39 замечаний `ruff` — только дизайн-уровень
(`PLR0913/0917` — длинные списки аргументов у сервисов и конструкторов,
`PLR0912/0915/0911` — крупные функции, `BLE001` — широкие `except` на
границах импорта). Стиль, длина строк и кириллица закрыты. Тестов нет.

## Импорт идей из JSON

Раздел «Идеи» принимает JSON экстрактора прямо из буфера обмена.
Формат — объект с `atomic_ideas`:

```json
{
  "input_summary": {"language": "Python"},
  "atomic_ideas": [
    {
      "name": "Название идеи",
      "canonical_code": "x = 1",
      "usefulness": {"type": "complexity"},
      "one_sentence_mechanism": "Что делает механизм"
    }
  ]
}
```

Можно вставлять JSON в Markdown-ограждении ` ```json ... ``` `, список идей
или одну идею. Для каждой идеи создаётся обычный сниппет:

- `name` → название;
- `canonical_code` → код;
- `input_summary.language` или `language` → язык;
- `usefulness.type` → тег `usefulness:<тип>`;
- всем сниппетам добавляется тег `atomic-idea`.

Дубликаты по коду пропускаются. Язык нормализуется: `Python 3` → `python`,
`C++` → `cpp`, `C#` → `csharp`, `JS` → `javascript` и т.д.

Перед созданием код можно править прямо в предпросмотре или кнопкой
«РЕДАКТИРОВАТЬ» (там же меняются название и язык). В сниппет попадёт
исправленный вариант. В «Библиотеке» уже добавленный сниппет редактируется
кнопкой «Изменить», а новый создаётся кнопкой «+ Сниппет» — поле кода там
тоже редактируемое.

## Правила тренировки

- Стадии: `0 → 1 → 2 → 3`, маски `0% / 35% / 75% / 100%`.
- На стадии 3 маска 100%, затем проходы по памяти.
- 3 попытки на стадию; 3 провала подряд откатывают стадию назад.
- После успешной попытки на стадии 3 (третья попытка) сниппет становится `mastered`.
  Сразу после этого создаётся карточка повторения, а тренировочный прогресс
  сбрасывается до stage 0.
- `FailRule` задаёт правило зачёта: страйки или порог точности.
- В режиме `masked` ввод посимвольный, ошибки считаются сразу.
- В режиме `memory` ввод свободный, итог сравнивается через `CodeComparator`.
- В повторении ввод свободный, ошибки не считаются, оценка ставится вручную.
- `LineDrill` включается для строк с накопленными ошибками.

## Повторение

- Один сниппет = одна карточка повторения.
- Когда сниппет впервые становится `mastered`, создаётся карточка, а
  `SnippetProgress` сбрасывается до stage 0 с флагом `ever_mastered`.
- Карточка показывает только название сниппета. Код нужно ввести с нуля.
- После ввода нужно нажать `Ctrl+Enter` (или «ЗАВЕРШИТЬ»), чтобы
  программа поняла, что код дописан. Только после этого появляются оценки.
- Ошибки не считаются. Оценки: `НЕ ПОМНЮ` (`again`), `ТРУДНО`,
  `ХОРОШО`, `ЛЕГКО`.
- Если ничего не введено, после завершения доступна только кнопка `НЕ ПОМНЮ`.
- После оценки сразу показывается следующая карточка к повторению.
- Интервал: `t = -S * ln(target)`, минимум 1 час, максимум 365 дней.
- `target = 0.7` по умолчанию; `S` и множители `hard/good/easy`
  настраиваются в разделе «Настройки».
- `Again` сбрасывает `S` к начальной, `repetition_no` в 0, увеличивает
  `lapses`. Остальные оценки растят `S` и `repetition_no`. В интерфейсе
  `repetition_no` называется «Серия» — это успешные повторения подряд,
  а не общее число когда-либо сделанных повторений.
- История повторений пишется в `repetition_events`, поэтому в разделе
  «Прогресс» видна кривая Эббингауза по каждому сниппету.
- Если повторений ещё не было, вместо графика показывается заглушка:
  «Пока нет повторений — график появится после первой оценки».
- На графике есть сетка с прозрачностью 50%, подписи оси X идут по
  каждому дню от 1 до конца горизонта, вертикальные линии тоже дневные
  (недельные чуть заметнее). Ось Y показывает диапазон от
  `target - 10%` до 100%. Подписаны оси `R, %` и `дни`.
  Всё, что ниже, не рисуется, чтобы кривая не прижималась к потолку.
- На графике остались только две линии: текущая кривая памяти и
  ожидаемая (штрихпунктирная) ветка. Четыре постоянных сценария
  `Again/Hard/Good/Easy` не рисуются, чтобы не было визуального шума.
- На точках ожидаемой ветки подписаны дата и время следующего
  повторения в формате `ДД.ММ ЧЧ:ММ`. Подписи идут под точками в две
  строки в шахматном порядке `0 1 1 0 0 1`.
- Ближайшее запланированное повторение отмечается отдельной точкой на
  линии цели; подпись с датой/временем стоит снизу, как у остальных
  точек.
- Точки, которые выходят за правую границу выбранного горизонта, не
  рисуются; линия при этом обрезается по границе.
- Горизонт графика переключается: 7 / 14 / 30 дней. По умолчанию 14.
- В разделе «Прогресс» есть what-if ползунки вероятностей оценок
  (`Again/Hard/Good/Easy`). Они задают ожидаемую ветку прогноза;
  сумма нормализуется, значения сохраняются в настройках.
- Ниже графика — нагрузка на 30 дней **по всем карточкам**: «Факт» по
  текущим `next_review_at` и «Прогноз» по распределению оценок из what-if.
  Это не нагрузка выбранного сниппета.
- Карточки без единого повторения остаются в списке, но неактивны: их
  нельзя выбрать, а правая часть экрана для них не рисуется.
- Если код сниппета изменился, при сохранении спрашивается: сохранить
  прогресс карточки или сбросить её. В диалоге показывается график и
  пояснение обоих вариантов.

## Задачи и решения

- В «Библиотеке» сверху остались только `+ Задача`, `Импорт LeetCode` и
  `Тренировать`. Остальные действия — по правой кнопке на задаче, решении
  или сниппете.
- Меню пустого места: импорт, `+ Задача`, развернуть/свернуть всё.
- У решения можно связать сразу несколько свободных сниппетов и отвязать
  несколько привязанных — открывается чекер.
- У задачи есть лимит решения (по умолчанию 30 минут), таймер, число
  попыток и статус таймера. Кнопка «Таймер» в библиотеке запускает/ставит
  на паузу выбранную задачу.
- У решения есть название, заметки, язык, код, чекбоксы «Решено» и
  «Разобрано». Решения на разных языках считаются разными.
- Время открытия сниппета пишется в `snippet_time` каждые 10 секунд,
  при закрытии диалога и при оценке карточки.

## База данных

Схема создаётся в `infrastructure/sqlite/migrator.py::SchemaMigrator`.
Актуальная версия — 5. При обновлении существующей БД создаётся бэкап
`code_memory.db.before-repetition.bak`, старые `deck_cards` и `review_states`
переносятся/удаляются, появляются `repetition_cards`, `repetition_events`,
`snippet_time`. Файл `schema.sql` не используется.

## Куда добавлять изменения

| Что | Куда |
|---|---|
| правило тренировки/маски | `domain/session.py`, `domain/fail_rules.py`, `application/training.py` |
| формула/оценки повторения | `domain/repetition.py::RepetitionScheduler`, `application/repetition.py` |
| экран повторения | `gui/repetition.py`, `gui/progress.py`, `gui/charts/repetition.py` |
| новый экран | новый файл в `gui/` + импорт в `gui/window.py::MainWindow` |
| новая настройка | `application/settings.py::SettingsService`, `gui/settings.py` |
| статистика/график | `domain/forecast.py`, `application/stats.py`, `gui/charts/` |
| новый импорт | `infrastructure/`, `application/importing.py`, `main.py` |
| новое поле в БД | `infrastructure/sqlite/migrator.py::SchemaMigrator` + репозиторий |

Любой новый сервис должен быть создан в `src/code_memory/main.py`.

## Старые документы

`docs/architecture.md` описывает актуальную схему (слои, БД, потоки
тренировки/повторения/импорта) и обновлён под текущую разбивку файлов.
Раздел `docs/` в корне — единственный источник схемы, кроме кода;
файл `src/code_memory/infrastructure/sqlite/schema.sql` не читается кодом.
