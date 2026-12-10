import random
from dataclasses import dataclass
from datetime import datetime
from zoneinfo import ZoneInfo

from .fail_rules import FailRule, StrikeFailRule, Verdict
from .ports import LexerPort
from .values import MAX_STAGE, STAGE_PERCENTS, LearningStatus, normalize_code


class Student:
    def __init__(
        self,
        id: int,
        name: str,
        timezone: str = "UTC",
        daily_goal_minutes: int = 25,
        fail_rule: FailRule | None = None,
    ):
        if not name.strip() or not 1 <= daily_goal_minutes <= 240:
            raise ValueError("Некорректный профиль студента")
        ZoneInfo(timezone)
        self.id = id
        self.name = name.strip()
        self.timezone = timezone
        self.daily_goal_minutes = daily_goal_minutes
        self._fail_rule = fail_rule or StrikeFailRule()

    @property
    def fail_rule(self) -> FailRule:
        return self._fail_rule


class Task:
    def __init__(
        self,
        id: int,
        platform: str,
        external_id: str,
        title: str,
        url: str = "",
        rating: int | None = None,
        solve_limit_minutes: int = 30,
        timer_started_at: datetime | None = None,
        timer_elapsed_seconds: int = 0,
        timer_status: str = "not_started",
        attempts: int = 0,
    ):
        if not title.strip():
            raise ValueError("Название задачи обязательно")
        if not 1 <= solve_limit_minutes <= 600:
            raise ValueError("Лимит решения должен быть 1–600 минут")
        self.id, self.platform, self.external_id = id, platform, external_id
        self.title, self.url, self.rating = title.strip(), url, rating
        self.solve_limit_minutes = solve_limit_minutes
        self.timer_started_at = timer_started_at
        self.timer_elapsed_seconds = max(0, timer_elapsed_seconds)
        self.timer_status = timer_status
        self.attempts = max(0, attempts)
        self._solutions: dict[int, Solution] = {}

    def add_solution(self, sol: "Solution"):
        if sol.task_id != self.id:
            raise ValueError("Решение принадлежит другой задаче")
        self._solutions[sol.id] = sol

    def get_solutions(self) -> tuple["Solution", ...]:
        return tuple(self._solutions.values())

    def elapsed_seconds(self, now: datetime) -> int:
        elapsed = self.timer_elapsed_seconds
        if self.timer_status == "running" and self.timer_started_at is not None:
            elapsed += max(0, int((now - self.timer_started_at).total_seconds()))
        return elapsed

    def start_timer(self, now: datetime):
        if self.timer_status == "running":
            return
        self.timer_started_at = now
        self.timer_status = "running"

    def pause_timer(self, now: datetime):
        if self.timer_status != "running":
            return
        self.timer_elapsed_seconds = self.elapsed_seconds(now)
        self.timer_started_at = None
        self.timer_status = "paused"

    def get_status(self) -> LearningStatus:
        snippets = [
            snippet for sol in self._solutions.values() for snippet in sol.get_all_snippets()
        ]
        if snippets and all(snippet.progress.ever_mastered for snippet in snippets):
            return LearningStatus.LEARNED
        if any(snippet.progress.started or snippet.progress.ever_mastered for snippet in snippets):
            return LearningStatus.PROGRESS
        return LearningStatus.NEW


class Solution:
    def __init__(
        self,
        id: int,
        task_id: int,
        text: str,
        language: str,
        name: str = "",
        notes: str = "",
        solved: bool = False,
        analyzed: bool = False,
    ):
        self.id, self.task_id, self.text, self.language = (
            id,
            task_id,
            normalize_code(text),
            language,
        )
        self.name = name.strip() or f"Решение {id}" if id else name.strip()
        self.notes = notes
        self.solved = bool(solved)
        self.analyzed = bool(analyzed)
        self._snippets: dict[int, Snippet] = {}

    def attach_snippet(self, snippet: "Snippet"):
        self._snippets[snippet.id] = snippet

    def get_all_snippets(self) -> tuple["Snippet", ...]:
        return tuple(self._snippets.values())


class SnippetProgress:
    def __init__(
        self,
        stage=0,
        attempt=0,
        fails=0,
        mastered=False,
        started=False,
        ever_mastered=False,
    ):
        if not 0 <= stage <= MAX_STAGE or not 0 <= attempt <= 2 or not 0 <= fails <= 2:
            raise ValueError("Некорректное состояние лестницы")
        self._stage, self._attempt, self._fails = stage, attempt, fails
        self._mastered = bool(mastered)
        self._ever_mastered = bool(ever_mastered or mastered)
        self._started = bool(started or stage or attempt or fails or mastered)

    @property
    def stage(self):
        return self._stage

    @property
    def attempt(self):
        return self._attempt

    @property
    def fails(self):
        return self._fails

    @property
    def mastered(self):
        return self._mastered

    @property
    def ever_mastered(self):
        return self._ever_mastered

    @property
    def started(self):
        return self._started

    def register_pass(self, rep: Verdict):
        if not rep.passed or self._mastered:
            raise ValueError("Проход недопустим для текущего состояния")
        self._started = True
        self._fails = 0
        if self._attempt == 2:
            if self._stage == MAX_STAGE:
                self._mastered = True
                self._ever_mastered = True
            else:
                self._stage = min(self._stage + 1, MAX_STAGE)
            self._attempt = self._fails = 0
        else:
            self._attempt += 1

    def register_fail(self):
        self._started = True
        self._fails += 1
        if self._fails == 3:
            self._stage = max(0, self._stage - 1)
            self._attempt = self._fails = 0

    def reset_for_repetition(self):
        self._stage = 0
        self._attempt = 0
        self._fails = 0
        self._mastered = False
        self._started = False


@dataclass(frozen=True)
class Mask:
    hidden: tuple[bool, ...]
    kinds: tuple[str, ...]


class Snippet:
    PERCENTS = tuple(STAGE_PERCENTS[stage] for stage in range(MAX_STAGE + 1))

    def __init__(self, id: int, code: str, language: str, tags=(), name="", progress=None):
        if not code.strip():
            raise ValueError("Код сниппета обязателен")
        self.id, self.code, self.language = id, normalize_code(code), language
        self.tags, self.name = tuple(tags), name or f"Snippet {id}"
        self.progress = progress or SnippetProgress()
        self._tokens = ()

    def tokenize(self, lexer_port: LexerPort):
        self._tokens = lexer_port.tokenize(self.code, self.language)
        if "".join(token.text for token in self._tokens) != self.code:
            raise ValueError("Лексер изменил исходный код")
        return self._tokens

    def get_mask(self, stage: int, attempt: int) -> Mask:
        if not 0 <= stage <= MAX_STAGE:
            raise ValueError("Неизвестная стадия")
        if not self._tokens:
            raise ValueError("Сначала выполните tokenize")
        kinds = tuple(token.kind for token in self._tokens for _ in token.text)
        groups = {}
        for token in self._tokens:
            if token.kind not in ("whitespace", "newline", "punctuation"):
                key = (token.text, token.kind)
                groups[key] = groups.get(key, 0) + len(token.text)
        generator = random.Random(self.id * 1000 + stage * 10 + attempt)
        priority = {
            "identifier": 0,
            "keyword": 1,
            "string": 2,
            "number": 3,
            "operator": 4,
            "comment": 5,
        }
        ranked = sorted(groups, key=lambda key: (priority.get(key[1], 6), generator.random()))
        target = sum(groups.values()) * max(0, self.PERCENTS[stage]) / 100
        selected, size = set(), 0
        for key in ranked:
            if size >= target:
                break
            selected.add(key)
            size += groups[key]
        hidden = tuple(
            (token.text, token.kind) in selected and char != "\n"
            for token in self._tokens
            for char in token.text
        )
        return Mask(hidden, kinds)
