# Архитектура Code Memory

Актуальная схема приложения: слои, зависимости, запуск, БД, тренировка,
повторение, прогнозы, статистика, импорт LeetCode и GUI.

Документ использует **Mermaid**. Он рендерится в GitHub, GitLab, Obsidian,
VS Code и большинстве Markdown-просмотрщиков.

---

## 1. Слои и зависимости

```mermaid
flowchart TB
    subgraph GUI["GUI · PySide6"]
        MW["MainWindow"]
        SCREENS["Library / Train / Repetition / Progress / Stats / Settings"]
        CTRL["ApplicationController"]
        CANVAS["CodeCanvas"]
        CHARTS["RepetitionChart / WorkloadChart / SpeedChart / KeyboardHeatmap"]
        DIALOGS["EntityDialog / SolutionDialog / ImportDialog / ProblemDialog"]
    end

    subgraph APP["Application"]
        SVC["library.py / training.py / repetition.py / stats.py / settings.py · сервисы"]
        IS["importing.py · TaskImportService, IdeaImportService"]
        DTO["dto.py · view-модели"]
        APORTS["ports.py · репозитории и UnitOfWork"]
    end

    subgraph DOM["Domain"]
        ENT["entities.py · Student, Task, Solution, Snippet, SnippetProgress, Mask"]
        SESS["session.py · TrainingSession, Metrics"]
        CMP["comparison.py · CodeComparator"]
        RULES["fail_rules.py · Verdict, FailRule"]
        REPDOM["repetition.py · RepetitionCard, RepetitionScheduler"]
        VALUES["values.py · MAX_STAGE, LearningStatus, CharacterState"]
        REM["remediation.py · ErrorMemory, LineDrill"]
        FC["forecast.py · build_forecast"]
        DPORTS["ports.py · ClockPort, LexerPort"]
    end

    subgraph INFRA["Infrastructure"]
        STORE["sqlite/migrator.py, unit_of_work.py, *_repository.py · схема, UoW, репозитории"]
        PROBLEMS["sqlite/problems.py · SQLiteProblemRepository"]
        ADAPTERS["adapters.py · SystemClock, CodeLexer"]
        LC["leetcode.py · LeetCodeProvider"]
        LEXER["lexer/ · keywords.py, symbols.py, tokenizer.py"]
    end

    DB[("SQLite · code_memory.db")]
    MAIN["main.py · DI-сборка"]

    GUI --> APP
    CTRL --> APP
    APP --> DOM
    APP --> APORTS
    APP --> DTO
    INFRA -.->|реализует| APORTS
    INFRA -.->|реализует| DPORTS
    STORE --> DB
    PROBLEMS --> DB
    MAIN --> GUI
    MAIN --> APP
    MAIN --> INFRA
```

### Правило зависимостей

- **GUI** знает только прикладные сервисы и DTO.
- **Application** оркестрирует сценарии и зависит от домена и портов.
- **Domain** не знает ни о Qt, ни о SQLite, ни о Pygments.
- **Infrastructure** реализует порты и работает с SQLite/сетью/лексером.
- **main.py** — единственное место, где всё собирается вместе.

Правило проверяется машинно: `.importlinter` (6 контрактов) —
слои `gui → infrastructure → application → domain`, чистота `domain` и
`application`, запрет `gui → infrastructure`, запрет `sqlite3` вне
`infrastructure`, запрет импорта `code_memory.main` из слоёв.

### Проверки

```bash
.venv/bin/ruff check src main.py      # линт
.venv/bin/ruff format --check src     # форматирование
.venv/bin/lint-imports                # контракты слоёв
.venv/bin/pytest                      # тесты (сейчас отсутствуют)
```

Состояние: `lint-imports` — 6/6 KEPT, `ruff format --check` — чисто,
`ruff check` — 39 замечаний дизайн-уровня (PLR0913/0917 24, PLR0912 6,
PLR0915 5, BLE001 3, PLR0911 1). E501 и RUF001 закрыты: длинные SQL/строки
разбиты неявной конкатенацией, для кириллицы задан `allowed-confusables`.
Тестов нет.

---

## 2. Карта модулей

```mermaid
flowchart LR
    MAIN["src/code_memory/main.py"]

    MAIN --> APP_LIB["application/library.py"]
    MAIN --> APP_TRAIN["application/training.py"]
    MAIN --> APP_REP["application/repetition.py"]
    MAIN --> APP_STATS["application/stats.py"]
    MAIN --> APP_SET["application/settings.py"]
    MAIN --> APP_IMPORT["application/importing.py"]
    MAIN --> GUI_WINDOW["gui/window.py"]
    MAIN --> INFRA_STORE["infrastructure/sqlite/migrator.py + *_repository.py"]
    MAIN --> INFRA_PROBLEMS["infrastructure/sqlite/problems.py"]
    MAIN --> INFRA_ADAPTERS["infrastructure/adapters.py"]
    MAIN --> INFRA_LEETCODE["infrastructure/leetcode.py"]

    APP_LIB --> DTO["application/dto.py"]
    APP_LIB --> APORTS["application/ports.py"]
    APP_LIB --> ENTITIES["domain/entities.py"]
    APP_LIB --> APP_SET
    APP_TRAIN --> DTO
    APP_TRAIN --> ENTITIES
    APP_TRAIN --> SESSION["domain/session.py"]
    APP_TRAIN --> RULES["domain/fail_rules.py"]
    APP_TRAIN --> CMP["domain/comparison.py"]
    APP_TRAIN --> REMEDIATION["domain/remediation.py"]
    APP_TRAIN --> APP_SET
    APP_REP --> RULES
    APP_REP --> REPDOM["domain/repetition.py"]
    APP_REP --> APP_TRAIN
    APP_REP --> APP_SET
    APP_STATS --> FORECAST["domain/forecast.py"]
    APP_SET --> REPDOM

    GUI_WINDOW --> GUI_LIB["gui/library.py"]
    GUI_WINDOW --> GUI_TRAIN["gui/train.py"]
    GUI_WINDOW --> GUI_REP["gui/repetition.py"]
    GUI_WINDOW --> GUI_PROG["gui/progress.py"]
    GUI_WINDOW --> GUI_STATS["gui/stats.py"]
    GUI_WINDOW --> GUI_SET["gui/settings.py"]
    GUI_WINDOW --> GUI_CTRL["gui/controller.py"]
    GUI_WINDOW --> GUI_CANVAS["gui/canvas.py"]
    GUI_WINDOW --> GUI_CHARTS["gui/charts/"]
    GUI_WINDOW --> GUI_THEME["gui/theme.py"]
    GUI_WINDOW --> GUI_IMPORT["gui/importing.py"]
    GUI_LIB --> GUI_MENU["gui/library_menu.py"]
    GUI_LIB --> GUI_DLG["gui/library_dialogs.py"]
    GUI_LIB --> GUI_DIALOGS["gui/dialogs.py"]

    INFRA_STORE --> APORTS
    INFRA_STORE --> ENTITIES
    INFRA_PROBLEMS --> APORTS
    INFRA_ADAPTERS --> DPORTS["domain/ports.py"]
    INFRA_LEETCODE --> APORTS
```

### Ответственность модулей

| Модуль | Ответственность |
|---|---|
| `main.py` | CLI-аргументы, SQLite, миграция, DI, запуск Qt |
| `application/library.py` | `LibraryService`: задачи, решения, сниппеты, таймеры |
| `application/training.py` | `TrainService`: старт сессии, ввод, завершение, отбрасывание |
| `application/training_result.py` | `TrainingResultMixin`: результат попытки, история, `RepetitionAttempt` |
| `application/repetition.py` | `RepetitionService`: карточки, оценки, прогноз, нагрузка |
| `application/stats.py` | `StatsService`: статистика и прогноз на 7 дней |
| `application/settings.py` | `SettingsService` + `repetition_settings()` |
| `application/importing.py` | `TaskImportService` (LeetCode), `IdeaImportService` (JSON идей) |
| `application/dto.py` | frozen dataclasses для передачи данных в GUI |
| `application/ports.py` | абстракции репозиториев, `UnitOfWork`, провайдера задач |
| `domain/entities.py` | `Student`, `Task`, `Solution`, `Snippet`, `SnippetProgress`, `Mask` |
| `domain/session.py` | `TrainingSession`, `Metrics`: ввод, страйки, `LineDrill` |
| `domain/comparison.py` | `CodeComparator`, `SimilarityResult` |
| `domain/fail_rules.py` | `Verdict`, `FailRule`, `StrikeFailRule`, `AccuracyFailRule` |
| `domain/repetition.py` | карточки, события, настройки и `RepetitionScheduler` |
| `domain/values.py` | `MAX_STAGE`, `STAGE_PERCENTS`, `normalize_code`, `LearningStatus`, `CharacterState` |
| `domain/remediation.py` | `ErrorMemory`, `ErrorHotspot`, `LineDrill` |
| `domain/forecast.py` | прогноз темпа освоения на 7 дней |
| `domain/ports.py` | `ClockPort`, `LexerPort`, `Lexeme` |
| `infrastructure/sqlite/migrator.py` | `SchemaMigrator`: схема, версия, миграции и бэкапы |
| `infrastructure/sqlite/schema_steps.py` | `SchemaStepsMixin`: шаги схемы — повторение, условия задач |
| `infrastructure/sqlite/rows.py` | `stamp()`, `moment()`: строки БД ↔ `datetime` |
| `infrastructure/sqlite/unit_of_work.py` | `SQLiteUnitOfWork` |
| `infrastructure/sqlite/library_repository.py` | `SQLiteLibraryRepository` |
| `infrastructure/sqlite/learning_repository.py` | `SQLiteLearningRepository` |
| `infrastructure/sqlite/repetition_repository.py` | `SQLiteRepetitionRepository` |
| `infrastructure/sqlite/profile_repository.py` | `SQLiteProfileRepository` |
| `infrastructure/sqlite/problems.py` | хранение условий LeetCode |
| `infrastructure/adapters.py` | `SystemClock`, `CodeLexer` |
| `infrastructure/leetcode.py` | GraphQL-загрузка задачи LeetCode |
| `infrastructure/lexer/keywords.py` | таблица ключевых слов по языкам |
| `infrastructure/lexer/symbols.py` | пунктуация, операторы, правила комментариев |
| `infrastructure/lexer/tokenizer.py` | `Token`, `tokenize()` — ручной лексер для fallback |
| `gui/window.py` | `MainWindow`: навигация, меню, сборка экранов |
| `gui/library.py` | `LibraryScreen`: дерево задач/решений/сниппетов, таймер сниппета |
| `gui/library_menu.py` | `LibraryContextMenuMixin`: контекстное меню библиотеки |
| `gui/library_dialogs.py` | `LibraryDialogsMixin`: диалоги задачи, решения, сниппета |
| `gui/train.py` | `TrainScreen`: ввод, маски, результат попытки |
| `gui/repetition.py` | `RepetitionScreen`: карточка, ввод, 4 оценки |
| `gui/progress.py` | `RepetitionProgressScreen`: список карточек, графики, what-if |
| `gui/stats.py` | `StatsScreen`: WPM, точность, heatmap, прогноз |
| `gui/settings.py` | `SettingsScreen`: профиль, правило зачёта, повторение, тема |
| `gui/dialogs.py` | `EntityDialog`, `SolutionDialog`, `RepetitionProgressDialog` |
| `gui/charts/` | `speed.py`, `repetition.py`, `workload.py`, `keyboard.py` — по одному графику на файл |
| `gui/controller.py` | жизненный цикл тренировки и повторения |
| `gui/canvas.py` | ввод и отрисовка кода |
| `gui/ideas.py` | экран «Идеи»: JSON из буфера → сниппеты |
| `gui/importing.py` | диалоги импорта и просмотра условия |
| `gui/attachments.py` | `SnippetPickerDialog`: связывание/отвязывание сниппетов |
| `gui/theme.py` | темы и стили |

---

## 3. Запуск и DI-сборка

```mermaid
sequenceDiagram
    autonumber
    participant CLI as main.py
    participant DB as SQLite
    participant MG as SchemaMigrator
    participant REP as SQLite-репозитории
    participant UOW as SQLiteUnitOfWork
    participant SVC as Application services
    participant QT as QApplication
    participant WIN as MainWindow

    CLI->>DB: sqlite3.connect(path)
    CLI->>DB: PRAGMA foreign_keys / WAL / busy_timeout
    CLI->>MG: migrate()
    MG->>DB: backup + CREATE / ALTER до VERSION=5
    CLI->>REP: создать Library / Learning / Repetition / Profile / Problem
    CLI->>UOW: создать UnitOfWork(connection)
    CLI->>SVC: собрать LibraryService, TrainService, RepetitionService, StatsService, SettingsService
    CLI->>SVC: собрать TaskImportService(LeetCodeProvider, ProblemRepository, UoW)
    CLI->>QT: QApplication(sys.argv[:1])
    CLI->>WIN: MainWindow(services, importer)
    WIN-->>CLI: app.exec()
```

### Что важно в сборке

- Одно SQLite-соединение передаётся всем репозиториям.
- `PRAGMA foreign_keys=ON` включает каскадные удаления.
- `WAL` и `busy_timeout=5000` уменьшают блокировки.
- `RepetitionScheduler` и `CodeComparator` — чистые доменные объекты, создаются один раз.
- `SystemClock` и `CodeLexer` — адаптеры портов.
- GUI не создаёт репозитории сам.

---

## 4. Модель данных

```mermaid
erDiagram
    TASKS ||--o{ SOLUTIONS : has
    SOLUTIONS ||--o{ SOLUTION_SNIPPETS : links
    SNIPPETS ||--o{ SOLUTION_SNIPPETS : linked
    SNIPPETS ||--|| SNIPPET_PROGRESS : progress
    SNIPPETS ||--o{ SNIPPET_TAGS : tags
    SNIPPETS ||--o{ TRAINING_HISTORY : history
    SNIPPETS ||--o{ ERROR_HOTSPOTS : errors
    SNIPPETS ||--o| REPETITION_CARDS : card
    SNIPPETS ||--o{ REPETITION_EVENTS : events
    SNIPPETS ||--o| SNIPPET_TIME : time
    TASKS ||--o| PROBLEM_DETAILS : details

    TASKS {
        INTEGER id PK
        TEXT platform
        TEXT external_id
        TEXT title
        TEXT url
        INTEGER rating
        INTEGER solve_limit_minutes
        TEXT timer_started_at
        INTEGER timer_elapsed_seconds
        TEXT timer_status
        INTEGER attempts
    }

    SOLUTIONS {
        INTEGER id PK
        INTEGER task_id FK
        TEXT text
        TEXT language
        TEXT name
        TEXT notes
        INTEGER solved
        INTEGER analyzed
    }

    SOLUTION_SNIPPETS {
        INTEGER solution_id PK
        INTEGER snippet_id PK
    }

    SNIPPETS {
        INTEGER id PK
        TEXT name
        TEXT language
        TEXT code
        TEXT created_at
    }

    SNIPPET_TAGS {
        INTEGER snippet_id PK
        TEXT tag PK
    }

    SNIPPET_PROGRESS {
        INTEGER snippet_id PK
        INTEGER stage
        INTEGER attempt
        INTEGER fails
        INTEGER gate_pending
        INTEGER gate_fails
        INTEGER mastered
        INTEGER started
        INTEGER ever_mastered
    }

    TRAINING_HISTORY {
        INTEGER id PK
        INTEGER snippet_id FK
        TEXT mode
        INTEGER stage
        INTEGER passed
        INTEGER aborted
        REAL wpm
        REAL cpm
        REAL accuracy
        INTEGER duration_ms
        INTEGER strikes
        TEXT errors
        TEXT completed_at
    }

    ERROR_HOTSPOTS {
        INTEGER snippet_id PK
        INTEGER line PK
        INTEGER column_index PK
        INTEGER attempts
    }

    REPETITION_CARDS {
        INTEGER snippet_id PK
        REAL stability
        REAL target_retention
        TEXT status
        INTEGER repetition_no
        INTEGER lapses
        TEXT last_review_at
        TEXT next_review_at
        TEXT created_at
    }

    REPETITION_EVENTS {
        INTEGER id PK
        INTEGER snippet_id FK
        TEXT reviewed_at
        TEXT grade
        REAL stability_before
        REAL stability_after
        REAL interval_days
        REAL target_retention
        INTEGER repetition_no
        INTEGER lapses
        TEXT typed_code
    }

    SNIPPET_TIME {
        INTEGER snippet_id PK
        INTEGER total_seconds
        TEXT last_opened_at
    }

    PROBLEM_DETAILS {
        INTEGER task_id PK
        TEXT slug
        TEXT difficulty
        TEXT statement_html
        TEXT tags
        TEXT examples
        TEXT python_template
    }

    STUDENTS {
        INTEGER id PK
        TEXT name
        TEXT timezone
        INTEGER goal
        TEXT fail_mode
        INTEGER strikes
        REAL accuracy
    }

    SETTINGS {
        TEXT key PK
        TEXT value
    }

    COURSE_META {
        INTEGER version
    }
```

### Замечания по схеме

- `SNIPPET_PROGRESS` — одна строка на сниппет.
- `REPETITION_CARDS` — одна карточка на сниппет; может отсутствовать, пока сниппет не освоен.
- `REPETITION_EVENTS` — полная история оценок и изменения `S`.
- `SNIPPET_TIME` — суммарное время открытия сниппета.
- `TRAINING_HISTORY` — история тренировок для статистики.
- `ERROR_HOTSPOTS` — координаты ошибок для `LineDrill`.
- `SETTINGS` — key/value: тема, язык, параметры повторения, вероятности what-if, лимит задачи.
- `STUDENTS` — одна строка профиля (id = 1).
- `gate_pending` и `gate_fails` — legacy-колонки, оставлены для совместимости старой схемы.
- `deck_cards` и `review_states` в актуальной версии удаляются миграцией.

---

## 5. Миграция БД

```mermaid
flowchart TD
    A["main.py: SchemaMigrator.migrate()"] --> B{"Есть таблица course_meta?"}

    B -- "нет" --> C["Создать базовую схему"]
    C --> D["Бэкап: *.before-oop.bak"]
    D --> E["Перенести legacy sessions / recalls / card_reviews"]
    E --> F["Создать course_meta"]

    B -- "да" --> G{"version < 5?"}
    F --> G

    G -- "да" --> H["Бэкап: *.before-repetition.bak"]
    H --> I["ALTER snippet_progress: ever_mastered"]
    I --> J["ALTER tasks: таймер и attempts"]
    J --> K["ALTER solutions: name, notes, solved, analyzed"]
    K --> L["CREATE repetition_cards / repetition_events / snippet_time"]
    L --> M["Перенести deck_cards и mastered-сниппеты"]
    M --> N["DROP deck_cards / review_states"]

    G -- "нет" --> O["Пропустить миграцию повторения"]

    N --> P["_problem_schema()"]
    O --> P
    P --> Q["CREATE error_hotspots / problem_details"]
    Q --> R["course_meta.version = 5"]
```

### Правила миграции

- Существующая БД перед изменением схемы копируется в `.bak`.
- Миграция идемпотентна: повторный запуск не ломает схему.
- `deck_cards` → `repetition_cards` при переходе на версию 5.
- `review_states` больше не используется.
- После миграции `snippet_progress` для освоенных сниппетов сбрасывается
  в stage 0, а факт освоения хранится в `ever_mastered`.

---

## 6. Тренировка

```mermaid
sequenceDiagram
    autonumber
    participant UI as LibraryScreen / TrainScreen
    participant C as ApplicationController
    participant T as TrainService
    participant S as TrainingSession
    participant SP as SnippetProgress
    participant LR as LibraryRepository
    participant L as LearningRepository
    participant R as RepetitionRepository
    participant F as FailRule

    UI->>C: start(snippet_id)
    C->>T: start(snippet_id)
    T->>LR: snippet(id)
    T->>T: tokenize + mask + ErrorMemory
    T->>S: new TrainingSession(...)
    T-->>C: TrainView
    C-->>UI: train_changed(view)

    loop ввод символов
        UI->>C: press(key)
        C->>T: press_key(session_id, key)
        T->>S: press_key(char)
        S-->>T: состояние
        T-->>C: TrainView
        C-->>UI: train_changed(view)
    end

    C->>T: complete(CompleteRep)
    T->>S: finish()
    T->>F: evaluate(session)

    alt passed
        T->>SP: register_pass(verdict)
        opt достигнут MAX_STAGE
            T->>R: save_card(RepetitionCard.new)
            T->>SP: reset_for_repetition()
        end
    else failed
        T->>SP: register_fail()
    end

    T->>L: save_error_memory + record(HistoryRecord)
    T->>L: save_progress(snippet)
    T->>R: save_snippet_time(...)
    T-->>C: ResultView
    C-->>UI: result_ready(result)
```

### Режимы тренировки

```mermaid
flowchart LR
    A["Snippet"] --> B{"stage == MAX_STAGE?"}
    B -- "нет" --> C["masked"]
    B -- "да" --> D["memory"]
    C --> E["Mask: скрытые токены по стадии"]
    D --> F["Свободный ввод"]
    E --> G["TrainingSession"]
    F --> G
    G --> H["FailRule.evaluate()"]
    H --> I{"passed?"}
    I -- "да" --> J["register_pass"]
    I -- "нет" --> K["register_fail"]
    J --> L{"mastered?"}
    L -- "да" --> M["Создать repetition_card"]
    L -- "нет" --> N["Следующая стадия/попытка"]
    M --> O["reset_for_repetition"]
```

### Что происходит на стадиях

- `stage 0..3`, маски `0 / 35 / 75 / 100%`.
- `attempt 0..2`, три попытки на стадию.
- Три провала подряд откатывают стадию назад.
- На `stage 3` после успешной третьей попытки сниппет становится `mastered`.
- При первом `mastered` создаётся карточка повторения.
- После создания карточки `SnippetProgress` сбрасывается в stage 0,
  но `ever_mastered` остаётся `True`.

---

## 7. Повторение

```mermaid
sequenceDiagram
    autonumber
    participant UI as RepetitionScreen / ProgressScreen
    participant C as ApplicationController
    participant RS as RepetitionService
    participant TS as TrainService
    participant SCH as RepetitionScheduler
    participant RR as RepetitionRepository
    participant UOW as UnitOfWork

    UI->>C: start_repetition(snippet_id)
    C->>RS: start_typing(snippet_id)
    RS->>TS: start_repetition(snippet_id)
    TS-->>RS: TrainView
    RS-->>C: TrainView
    C-->>UI: train_changed(view)

    UI->>C: finish_repetition()
    C->>TS: complete_repetition(CompleteRep)
    TS-->>C: RepetitionAttempt

    UI->>C: rate(grade)
    C->>RS: rate(snippet_id, grade, typed_code)
    RS->>RR: card(snippet_id)

    alt карточки нет
        RS->>RS: RepetitionCard.new(...)
    end

    RS->>SCH: review(card, grade, now, settings)
    SCH-->>RS: updated_card + interval

    RS->>UOW: __enter__()
    RS->>RR: save_card(updated_card)
    RS->>RR: save_event(RepetitionEvent)
    RS->>UOW: commit

    RS-->>C: RepetitionResultView
    C-->>UI: repetition_rated(result)
```

### Оценки

| Оценка | Что происходит |
|---|---|
| `Again` | `S = initial`, серия = 0, `lapses += 1`, статус `relearning` |
| `Hard` | `S *= hard_factor`, серия += 1, статус `review` |
| `Good` | `S *= good_factor`, серия += 1, статус `review` |
| `Easy` | `S *= easy_factor`, серия += 1, статус `review` |

`repetition_no` в интерфейсе называется **«Серия»**: это успешные
повторения подряд, а не общее число всех повторений.

---

## 8. Планировщик повторений

```mermaid
flowchart TD
    A["RepetitionCard: S, series, lapses"] --> B{"grade?"}

    B -- "Again" --> C["S = initial_stability<br/>series = 0<br/>lapses += 1<br/>status = relearning"]
    B -- "Hard" --> D["S = S * hard_factor<br/>series += 1<br/>status = review"]
    B -- "Good" --> E["S = S * good_factor<br/>series += 1<br/>status = review"]
    B -- "Easy" --> F["S = S * easy_factor<br/>series += 1<br/>status = review"]

    C --> G["interval = -S * ln(target_retention)"]
    D --> G
    E --> G
    F --> G

    G --> H["clamp(interval,<br/>min_interval_hours / 24,<br/>max_interval_days)"]
    H --> I["next_review_at = now + interval"]
    I --> J["save repetition_card + repetition_event"]
```

### Формулы

```text
R(t) = exp(-t / S)
t    = -S * ln(target_retention)
```

- `R(t)` — вероятность вспомнить через `t` дней.
- `S` — устойчивость памяти.
- `target_retention` — целевая вероятность вспоминания, по умолчанию `0.7`.
- Интервал ограничен снизу `min_interval_hours` и сверху `max_interval_days`.

---

## 9. Прогноз, what-if и нагрузка

```mermaid
flowchart LR
    CARD["RepetitionCard"] --> F4["RepetitionScheduler.forecast()<br/>4 ветки: Again / Hard / Good / Easy"]
    SETTINGS["RepetitionSettings"] --> F4

    CARD --> EF["RepetitionScheduler.expected_forecast()"]
    DIST["RepetitionDistribution<br/>what-if"] --> W["weights()"]
    SETTINGS --> EF
    W --> EF

    F4 --> V4["4 × RepetitionForecastView"]
    EF --> VE["expected view"]

    V4 --> CHART["RepetitionChart"]
    VE --> CHART

    CARD --> WA["workload(projected=False)<br/>Факт"]
    CARD --> WP["workload(projected=True)<br/>Прогноз"]
    DIST --> WP
    SETTINGS --> WP
    EF --> WP

    WA --> LOAD["WorkloadChart"]
    WP --> LOAD
```

### Что считается

- `forecast()` — 5 шагов при постоянной одной оценке.
- `expected_forecast()` — на каждом шаге считаются все 4 исхода,
  затем берётся взвешенное среднее `S`, интервала, серии и срывов.
- `workload(projected=False)` — реальные `next_review_at` по дням.
- `workload(projected=True)` — будущие повторения по expected-ветке.
- Нагрузка считается **по всем карточкам**, а не по выбранному сниппету.
- На графике сейчас рисуется **только expected-ветка**, чтобы не было
  визуального шума из 4 пунктирных сценариев.
- Если у карточки ещё нет событий повторения, график показывает заглушку,
  а не пустые оси.

---

## 10. Статистика

```mermaid
flowchart LR
    H["training_history"] --> S["StatsService.get_stats()"]
    SN["snippets + snippet_progress"] --> S
    P["students + settings"] --> S
    S --> F["domain.forecast.build_forecast()"]
    F --> V["StatsView"]
    V --> UI["StatsScreen"]
    UI --> SC["SpeedChart"]
    UI --> HM["KeyboardHeatmap"]
```

### Что попадает в статистику

- количество сессий;
- средние WPM и accuracy;
- суммарное время;
- освоенные и всего сниппетов;
- точки скорости для графика;
- тепловая карта ошибок;
- прогноз на 7 дней: low / mid / high.

---

## 11. Импорт LeetCode

```mermaid
sequenceDiagram
    autonumber
    participant UI as LibraryScreen / ImportDialog
    participant IS as TaskImportService
    participant LP as LeetCodeProvider
    participant PR as SQLiteProblemRepository
    participant DB as SQLite

    UI->>IS: preview(reference)
    IS->>LP: fetch(reference)
    LP->>LP: проверить slug / URL
    LP->>LP: GraphQL questionData
    LP-->>IS: ImportedProblem
    IS-->>UI: preview

    UI->>IS: save(problem)
    IS->>IS: проверить platform/title/statement
    IS->>PR: save(problem)
    PR->>DB: UPSERT tasks
    PR->>DB: UPSERT problem_details
    PR-->>IS: task_id
    IS-->>UI: task_id
```

### Ограничения

- Принимается только `https://leetcode.com/problems/...` или slug.
- Ответ ограничен 2 МБ.
- Premium-задачи без условия отклоняются.
- `problem_details` хранит HTML условия, теги, примеры и Python-шаблон.

---

## 12. GUI: экраны и сигналы

```mermaid
flowchart TB
    MW["MainWindow"] --> NAV["Навигация QStackedWidget"]
    MW --> CTRL["ApplicationController"]

    NAV --> LIB["LibraryScreen"]
    NAV --> REP["RepetitionScreen"]
    NAV --> PROG["RepetitionProgressScreen"]
    NAV --> STATS["StatsScreen"]
    NAV --> SET["SettingsScreen"]
    NAV --> TRAIN["TrainScreen"]

    LIB --> D1["EntityDialog"]
    LIB --> D2["SolutionDialog"]
    LIB --> D3["ImportDialog / ProblemDialog"]
    LIB --> D4["RepetitionProgressDialog"]

    TRAIN --> CANVAS["CodeCanvas"]
    TRAIN --> CTRL

    PROG --> C1["RepetitionChart"]
    PROG --> C2["WorkloadChart"]
    PROG --> SLIDERS["what-if QSlider"]

    STATS --> C3["SpeedChart"]
    STATS --> C4["KeyboardHeatmap"]

    CTRL -->|"train_changed / result_ready"| TRAIN
    CTRL -->|"repetition_rated"| REP
    CTRL -->|"failed"| MW
```

### Поток событий GUI

```mermaid
flowchart LR
    A["Пользователь"] --> B["Qt widget"]
    B --> C["ApplicationController"]
    C --> D["Application service"]
    D --> E["Domain"]
    D --> F["Repository / UnitOfWork"]
    F --> G["SQLite"]
    D --> H["DTO"]
    H --> C
    C --> I["Signal"]
    I --> J["Экран обновляется"]
```

### Экраны

| Экран | Файл | Назначение |
|---|---|---|
| `LibraryScreen` | `gui/library.py` (+`library_menu.py`, `library_dialogs.py`) | задачи, решения, сниппеты, таймер задачи, импорт LeetCode |
| `TrainScreen` | `gui/train.py` | ввод кода, маски, результат попытки |
| `RepetitionScreen` | `gui/repetition.py` | карточка к повторению, ввод, 4 оценки |
| `RepetitionProgressScreen` | `gui/progress.py` | список карточек, график, what-if, нагрузка; карточки без повторений видны, но неактивны |
| `StatsScreen` | `gui/stats.py` | WPM, точность, тепловая карта, прогноз |
| `SettingsScreen` | `gui/settings.py` | профиль, правило зачёта, параметры повторения, тема |
| `IdeaImportScreen` | `gui/ideas.py` | JSON идей из буфера → сниппеты |

---

## 13. Задачи, решения и таймеры

```mermaid
flowchart TD
    A["Task"] --> B["solve_limit_minutes"]
    A --> C["timer_started_at"]
    A --> D["timer_elapsed_seconds"]
    A --> E["timer_status"]
    A --> F["attempts"]

    C --> G["start_timer / pause_timer"]
    D --> H["elapsed_seconds(now)"]
    E --> G
    F --> I["+1 при первом старте"]

    G --> J["LibraryService.toggle_task_timer()"]
    H --> K["persist_task_timers()"]
    J --> L["LibraryRepository.save_task()"]
    K --> L
```

- Таймер задачи переживает перезапуск приложения.
- `persist_task_timers()` сохраняет накопленное время.
- `pause_running_timers()` ставит все запущенные таймеры на паузу.
- `Solution` хранит `name`, `notes`, `solved`, `analyzed`, язык и код.
- Один и тот же сниппет может быть привязан к разным решениям.

---

## 14. Ключевые инварианты

1. GUI не работает с SQL напрямую.
2. Все изменения БД проходят через `UnitOfWork`.
3. Один сниппет = одна карточка повторения.
4. `mastered` создаёт карточку только один раз; повторное освоение
   управляется через `ever_mastered`.
5. `Again` сбрасывает серию, но не удаляет историю событий.
6. `RepetitionEvent` хранит `stability_before` и `stability_after`,
   поэтому историю можно восстановить.
7. Прогнозы — детерминированные, без случайных чисел.
8. What-if-распределение нормализуется; нулевая сумма запрещена.
9. Реальная БД не изменяется при чтении; миграция — только при запуске.
10. Перед миграцией создаётся резервная копия.
