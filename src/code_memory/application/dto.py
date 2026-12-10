from dataclasses import dataclass


@dataclass(frozen=True)
class CharacterView:
    text: str
    state: str
    kind: str = "identifier"


@dataclass(frozen=True)
class TrainView:
    session_id: str
    snippet_id: int
    title: str
    stage: int
    attempt: int
    mode: str
    rule: str
    characters: tuple[CharacterView, ...]
    cursor: int
    wpm: float
    cpm: float
    accuracy: float
    seconds: float
    strikes: int
    finished: bool
    aborted: bool
    drill_line: int = 0
    drill_repetitions: int = 0


@dataclass(frozen=True)
class CompleteRep:
    session_id: str
    abort: bool = False


@dataclass(frozen=True)
class ResultView:
    passed: bool
    reason: str
    accuracy: float
    expected: str
    actual: str
    diff: str
    mastered: bool


@dataclass(frozen=True)
class SnippetView:
    id: int
    title: str
    code: str
    language: str
    tags: tuple[str, ...]
    status: str
    open_seconds: int = 0


@dataclass(frozen=True)
class SolutionView:
    id: int
    task_id: int
    text: str
    language: str
    snippets: tuple[SnippetView, ...]
    name: str = ""
    notes: str = ""
    solved: bool = False
    analyzed: bool = False


@dataclass(frozen=True)
class TaskView:
    id: int
    title: str
    platform: str
    external_id: str
    url: str
    rating: int | None
    status: str
    solutions: tuple[SolutionView, ...]
    solve_limit_minutes: int = 30
    timer_elapsed_seconds: int = 0
    timer_status: str = "not_started"
    attempts: int = 0


@dataclass(frozen=True)
class LibraryView:
    tasks: tuple[TaskView, ...]
    snippets: tuple[SnippetView, ...]


@dataclass(frozen=True)
class RepetitionCardView:
    snippet_id: int
    title: str
    language: str
    status: str
    stability: float
    target_retention: float
    repetition_no: int
    lapses: int
    next_review_at: str
    due: bool
    due_count: int
    event_count: int = 0


@dataclass(frozen=True)
class RepetitionAttempt:
    session_id: str
    snippet_id: int
    title: str
    typed_code: str
    seconds: float
    finished: bool
    aborted: bool


@dataclass(frozen=True)
class RepetitionResultView:
    snippet_id: int
    title: str
    grade: str
    interval_days: float
    next_review_at: str
    stability: float
    repetition_no: int
    lapses: int
    status: str


@dataclass(frozen=True)
class RepetitionEventView:
    reviewed_at: str
    grade: str
    stability_before: float
    stability_after: float
    interval_days: float
    target_retention: float
    repetition_no: int
    lapses: int
    typed_code: str = ""


@dataclass(frozen=True)
class RepetitionForecastPointView:
    review_at: str
    next_review_at: str
    interval_days: float
    stability: float
    repetition_no: int


@dataclass(frozen=True)
class RepetitionForecastView:
    grade: str
    points: tuple[RepetitionForecastPointView, ...]


@dataclass(frozen=True)
class RepetitionProgressView:
    snippet_id: int
    title: str
    language: str
    status: str
    stability: float
    target_retention: float
    repetition_no: int
    lapses: int
    next_review_at: str
    open_seconds: int
    events: tuple[RepetitionEventView, ...]
    forecasts: tuple[RepetitionForecastView, ...] = ()


@dataclass(frozen=True)
class WorkloadPointView:
    day: str
    count: int


@dataclass(frozen=True)
class WorkloadView:
    points: tuple[WorkloadPointView, ...]
    total: int
    projected: bool


@dataclass(frozen=True)
class RepetitionListView:
    cards: tuple[RepetitionCardView, ...]


@dataclass(frozen=True)
class HistoryRecord:
    snippet_id: int
    mode: str
    stage: int
    passed: bool
    aborted: bool
    wpm: float
    cpm: float
    accuracy: float
    duration_ms: int
    strikes: int
    errors: dict[str, int]
    completed_at: str


@dataclass(frozen=True)
class StatsView:
    sessions: int
    avg_wpm: float
    avg_accuracy: float
    minutes: float
    mastered: int
    total: int
    speed_points: tuple[tuple[str, float], ...]
    heatmap: tuple[tuple[str, int], ...]
    forecast_low: float
    forecast_mid: float
    forecast_high: float


@dataclass(frozen=True)
class SettingsView:
    name: str
    timezone: str
    daily_goal_minutes: int
    fail_mode: str
    strikes: int
    accuracy: float
    theme: str
    language: str
    repetition_initial_stability: float = 0.5
    repetition_target: float = 0.7
    repetition_min_hours: float = 1.0
    repetition_hard: float = 1.2
    repetition_good: float = 2.5
    repetition_easy: float = 3.5
    repetition_max_days: float = 365.0
    task_limit_minutes: int = 30


@dataclass(frozen=True)
class ImportedProblem:
    platform: str
    external_id: str
    slug: str
    title: str
    url: str
    difficulty: str
    statement_html: str
    tags: tuple[str, ...]
    examples: str
    python_template: str


@dataclass(frozen=True)
class IdeaDraft:
    name: str
    code: str
    language: str
    category: str = ""
    tags: tuple[str, ...] = ()
    mechanism: str = ""
    score: float = 0.0


@dataclass(frozen=True)
class IdeaBatch:
    ideas: tuple[IdeaDraft, ...]
    warnings: tuple[str, ...] = ()


@dataclass(frozen=True)
class IdeaImportResult:
    created: int
    skipped: int
    failed: int
    messages: tuple[str, ...] = ()
