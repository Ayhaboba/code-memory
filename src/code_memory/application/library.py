from ..domain.entities import (
    Snippet,
    SnippetProgress,
    Solution,
    Task,
)
from ..domain.ports import ClockPort
from ..domain.remediation import ErrorMemory
from ..domain.repetition import (
    RepetitionCard,
    RepetitionScheduler,
)
from .dto import (
    LibraryView,
    SnippetView,
    SolutionView,
    TaskView,
)
from .ports import (
    LearningRepository,
    LibraryRepository,
    ProfileRepository,
    RepetitionRepository,
    UnitOfWork,
)
from .settings import repetition_settings


class LibraryService:
    def __init__(
        self,
        library: LibraryRepository,
        learning: LearningRepository,
        uow: UnitOfWork,
        repetition: RepetitionRepository | None = None,
        profile: ProfileRepository | None = None,
        scheduler: RepetitionScheduler | None = None,
        clock: ClockPort | None = None,
    ):
        self._library, self._learning, self._uow = library, learning, uow
        self._repetition, self._profile = repetition, profile
        self._scheduler = scheduler or RepetitionScheduler()
        self._clock = clock

    def _snippet_view(self, snippet):
        status = (
            "learned"
            if snippet.progress.mastered
            else "repetition"
            if snippet.progress.ever_mastered
            else "progress"
            if snippet.progress.started
            else "new"
        )
        seconds = self._repetition.snippet_time(snippet.id) if self._repetition else 0
        return SnippetView(
            snippet.id,
            snippet.name,
            snippet.code,
            snippet.language,
            snippet.tags,
            status,
            seconds,
        )

    def _task_view(self, task):
        return TaskView(
            task.id,
            task.title,
            task.platform,
            task.external_id,
            task.url,
            task.rating,
            task.get_status().value,
            tuple(
                SolutionView(
                    sol.id,
                    sol.task_id,
                    sol.text,
                    sol.language,
                    tuple(self._snippet_view(s) for s in sol.get_all_snippets()),
                    sol.name,
                    sol.notes,
                    sol.solved,
                    sol.analyzed,
                )
                for sol in task.get_solutions()
            ),
            task.solve_limit_minutes,
            task.elapsed_seconds(self._clock.now()) if self._clock else task.timer_elapsed_seconds,
            task.timer_status,
            task.attempts,
        )

    def get_library(self) -> LibraryView:
        tasks = tuple(self._task_view(task) for task in self._library.tasks())
        return LibraryView(tasks, tuple(self._snippet_view(s) for s in self._library.snippets()))

    def save_task(
        self,
        title,
        platform="codeforces",
        external_id="",
        url="",
        rating=None,
        id=0,
        solve_limit_minutes=None,
    ):
        old = next((task for task in self._library.tasks() if task.id == id), None)
        if solve_limit_minutes is None:
            solve_limit_minutes = (
                int(self._profile.preference("task_limit_minutes", 30)) if self._profile else 30
            )
        task = Task(id, platform, external_id, title, url, rating, int(solve_limit_minutes))
        if old is not None:
            task.timer_started_at = old.timer_started_at
            task.timer_elapsed_seconds = old.timer_elapsed_seconds
            task.timer_status = old.timer_status
            task.attempts = old.attempts
        with self._uow:
            return self._library.save_task(task)

    def save_solution(
        self,
        task_id,
        text,
        language,
        id=0,
        name="",
        notes="",
        solved=False,
        analyzed=False,
    ):
        solution = Solution(id, task_id, text, language, name, notes, solved, analyzed)
        with self._uow:
            return self._library.save_solution(solution)

    def save_snippet(self, name, code, language, tags=(), id=0, repetition_action="keep"):
        if not name.strip():
            raise ValueError("Название обязательно")
        old = self._library.snippet(id) if id else None
        changed = bool(old and (old.code != code or old.language != language))
        progress = old.progress if old and not changed else None
        if old and changed:
            progress = SnippetProgress(ever_mastered=old.progress.ever_mastered)
        snippet = Snippet(id, code, language, tags, name, progress)
        with self._uow:
            result = self._library.save_snippet(snippet)
            self._learning.save_progress(snippet)
            if old and changed:
                self._learning.save_error_memory(id, ErrorMemory())
                if repetition_action == "reset" and self._repetition:
                    self._repetition.reset_card(id)
                    if self._profile and self._clock:
                        self._repetition.save_card(
                            RepetitionCard.new(
                                id,
                                repetition_settings(self._profile),
                                self._clock.now(),
                            )
                        )
            return result

    def attach_snippets(self, solution_id, snippet_ids):
        with self._uow:
            for snippet_id in snippet_ids:
                self._library.attach(solution_id, snippet_id)

    def detach_snippets(self, solution_id, snippet_ids):
        with self._uow:
            for snippet_id in snippet_ids:
                self._library.detach(solution_id, snippet_id)

    def delete(self, entity, id):
        with self._uow:
            self._library.delete(entity, id)

    def toggle_task_timer(self, id):
        task = next((task for task in self._library.tasks() if task.id == id), None)
        if task is None:
            raise LookupError("Задача не найдена")
        now = self._clock.now()
        if task.timer_status == "running":
            task.pause_timer(now)
        else:
            task.start_timer(now)
            if task.timer_status == "running" and task.timer_elapsed_seconds == 0:
                task.attempts += 1
        with self._uow:
            self._library.save_task(task)
        return self._task_view(task)

    def persist_task_timers(self):
        if self._clock is None:
            return
        now = self._clock.now()
        running = [task for task in self._library.tasks() if task.timer_status == "running"]
        if not running:
            return
        with self._uow:
            for task in running:
                task.timer_elapsed_seconds = task.elapsed_seconds(now)
                task.timer_started_at = now
                self._library.save_task(task)

    def pause_running_timers(self):
        if self._clock is None:
            return
        now = self._clock.now()
        running = [task for task in self._library.tasks() if task.timer_status == "running"]
        if not running:
            return
        with self._uow:
            for task in running:
                task.pause_timer(now)
                self._library.save_task(task)

    def reset(self, id):
        snippet = self._library.snippet(id)
        snippet.progress = SnippetProgress(ever_mastered=snippet.progress.ever_mastered)
        with self._uow:
            self._learning.save_error_memory(id, ErrorMemory())
            self._learning.save_progress(snippet)
