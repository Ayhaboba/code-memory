import time

from PySide6.QtWidgets import (
    QDialog,
)

from .attachments import SnippetPickerDialog
from .dialogs import EntityDialog, RepetitionProgressDialog, SolutionDialog


class LibraryDialogsMixin:
    def add_task(self):
        self.task_dialog()

    def task_dialog(self, task=None):
        dialog = EntityDialog(
            "Задача",
            [
                (key, label, getattr(task, key, default), False)
                for key, label, default in (
                    ("title", "Название", ""),
                    ("platform", "Платформа", "codeforces"),
                    ("external_id", "Внешний ID", ""),
                    ("url", "URL", ""),
                    ("rating", "Рейтинг", ""),
                    (
                        "solve_limit_minutes",
                        "Лимит решения, минут",
                        task.solve_limit_minutes if task else "",
                    ),
                )
            ],
            self,
        )
        if dialog.exec() == QDialog.Accepted:
            values = dialog.values()
            values["rating"] = int(values["rating"]) if values["rating"].strip() else None
            values["solve_limit_minutes"] = (
                int(values["solve_limit_minutes"])
                if values["solve_limit_minutes"].strip()
                else None
            )
            self.service.save_task(**values, id=task.id if task else 0)
            self.refresh()

    def solution_dialog(self, task_id, solution=None):
        problem = self.importer.get_problem(task_id) if self.importer and not solution else None
        template = problem.python_template if problem else ""
        dialog = SolutionDialog(task_id, solution, template, self)
        if dialog.exec() == QDialog.Accepted:
            self.service.save_solution(**dialog.values(), id=solution.id if solution else 0)
            self.refresh()

    def snippet_dialog(self, snippet=None):
        self.time_snippet_id = snippet.id if snippet else None
        self.time_started = time.monotonic()
        if self.time_snippet_id is not None:
            self.time_timer.start()
        dialog = EntityDialog(
            "Сниппет",
            [
                ("name", "Название", snippet.title if snippet else "", False),
                ("language", "Язык", snippet.language if snippet else "python", False),
                (
                    "tags",
                    "Теги через запятую",
                    ", ".join(snippet.tags) if snippet else "",
                    False,
                ),
                ("code", "Код", snippet.code if snippet else "", True),
            ],
            self,
        )
        try:
            if dialog.exec() == QDialog.Accepted:
                values = dialog.values()
                values["tags"] = tuple(
                    tag.strip() for tag in values["tags"].split(",") if tag.strip()
                )
                action = "keep"
                changed = bool(
                    snippet
                    and (values["code"] != snippet.code or values["language"] != snippet.language)
                )
                if changed and self.repetition:
                    try:
                        self.repetition.progress(snippet.id)
                    except LookupError:
                        pass
                    else:
                        progress = RepetitionProgressDialog(self.repetition, snippet.id, self)
                        if progress.exec() != QDialog.Accepted:
                            return
                        action = progress.action or "keep"
                self.service.save_snippet(
                    **values,
                    id=snippet.id if snippet else 0,
                    repetition_action=action,
                )
                self.refresh()
        finally:
            self.time_timer.stop()
            self.flush_snippet_time()
            self.time_snippet_id = None

    def edit_solution(self, solution_id):
        solution = self._solution(solution_id)
        self.solution_dialog(solution.task_id, solution)

    def attach_snippets(self, solution_id):
        linked = {
            snippet.id
            for task in self.view.tasks
            for solution in task.solutions
            for snippet in solution.snippets
        }
        available = [snippet for snippet in self.view.snippets if snippet.id not in linked]
        if not available:
            raise ValueError("Нет несвязанных сниппетов")
        dialog = SnippetPickerDialog("Связать сниппеты", available, "СВЯЗАТЬ", self)
        if dialog.exec() != QDialog.Accepted:
            return
        ids = dialog.selected_ids()
        if ids:
            self.service.attach_snippets(solution_id, ids)
            self.refresh()

    def detach_snippets(self, solution_id):
        solution = self._solution(solution_id)
        if not solution.snippets:
            raise ValueError("У решения нет привязанных сниппетов")
        dialog = SnippetPickerDialog("Отвязать сниппеты", solution.snippets, ("ОТВЯЗАТЬ"), self)
        if dialog.exec() != QDialog.Accepted:
            return
        ids = dialog.selected_ids()
        if ids:
            self.service.detach_snippets(solution_id, ids)
            self.refresh()
