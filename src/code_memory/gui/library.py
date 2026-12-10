import time

from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtWidgets import (
    QHBoxLayout,
    QHeaderView,
    QMessageBox,
    QPushButton,
    QTreeWidget,
    QTreeWidgetItem,
    QVBoxLayout,
    QWidget,
)

from .importing import ImportDialog, ProblemDialog
from .library_dialogs import LibraryDialogsMixin
from .library_menu import LibraryContextMenuMixin


class LibraryScreen(QWidget, LibraryDialogsMixin, LibraryContextMenuMixin):
    start_requested = Signal(int)

    def __init__(self, service, importer=None, repetition=None):
        super().__init__()
        self.service = service
        self.importer = importer
        self.repetition = repetition
        self.view = None
        self.tree = QTreeWidget()
        self.tree.setHeaderLabels(["Задача → Решение → Сниппет", ("Язык / статус")])
        self.tree.header().setSectionResizeMode(0, QHeaderView.Stretch)
        self.tree.setContextMenuPolicy(Qt.CustomContextMenu)
        self.tree.customContextMenuRequested.connect(self.show_context_menu)
        self.tree.itemDoubleClicked.connect(lambda item, col: self.train())
        self.time_snippet_id = None
        self.time_started = 0.0
        self.time_timer = QTimer(self)
        self.time_timer.setInterval(10000)
        self.time_timer.timeout.connect(self.flush_snippet_time)
        buttons = QHBoxLayout()
        if importer:
            button = QPushButton("Импорт LeetCode")
            button.clicked.connect(self.import_problem)
            buttons.addWidget(button)
        for label, action in (
            ("+ Задача", self.add_task),
            ("Тренировать", self.train),
        ):
            button = QPushButton(label)
            button.clicked.connect(lambda checked=False, callback=action: self.guard(callback))
            buttons.addWidget(button)
        layout = QVBoxLayout(self)
        layout.addWidget(self.tree)
        layout.addLayout(buttons)

    def guard(self, callback):
        try:
            callback()
        except (ValueError, LookupError, KeyError) as error:
            QMessageBox.warning(self, "Библиотека", str(error))

    def _task(self, task_id):
        task = next((item for item in self.view.tasks if item.id == task_id), None)
        if task is None:
            raise LookupError("Задача не найдена")
        return task

    def _solution(self, solution_id):
        solution = next(
            (
                solution
                for task in self.view.tasks
                for solution in task.solutions
                if solution.id == solution_id
            ),
            None,
        )
        if solution is None:
            raise LookupError("Решение не найдено")
        return solution

    def _snippet(self, snippet_id):
        snippet = next((item for item in self.view.snippets if item.id == snippet_id), None)
        if snippet is None:
            raise LookupError("Сниппет не найден")
        return snippet

    def import_problem(self):
        dialog = ImportDialog(self.importer, self)
        dialog.saved.connect(lambda id: self.refresh())
        dialog.exec()

    def show_problem(self, task_id):
        try:
            if self.importer is None:
                raise ValueError("Импорт условий не настроен")
            problem = self.importer.get_problem(task_id)
            if problem is None:
                raise ValueError("У этой задачи нет импортированного условия")
            ProblemDialog(problem, self).exec()
        except (ValueError, LookupError) as error:
            QMessageBox.information(self, "Условие", str(error))

    def refresh(self):
        self.view = self.service.get_library()
        self.tree.clear()
        for task in self.view.tasks:
            minutes, seconds = divmod(task.timer_elapsed_seconds, 60)
            timer = f"{minutes:02d}:{seconds:02d}" if task.timer_status != "not_started" else "—"
            limit = (
                " · ЛИМИТ" if task.timer_elapsed_seconds >= task.solve_limit_minutes * 60 else ""
            )
            parent = QTreeWidgetItem(
                [
                    task.title,
                    f"{task.status} · попыток {task.attempts} · {task.timer_status} {timer}{limit}",
                ]
            )
            parent.setData(0, Qt.UserRole, ("task", task.id, 0))
            self.tree.addTopLevelItem(parent)
            for solution in task.solutions:
                flags = " · решено" if solution.solved else ""
                flags += " · разобрано" if solution.analyzed else ""
                child = QTreeWidgetItem(
                    [solution.name or f"Решение {solution.id}", solution.language + flags]
                )
                child.setData(0, Qt.UserRole, ("solution", solution.id, task.id))
                parent.addChild(child)
                for snippet in solution.snippets:
                    leaf = QTreeWidgetItem(
                        [
                            snippet.title,
                            self._snippet_meta(snippet),
                        ]
                    )
                    leaf.setData(0, Qt.UserRole, ("snippet", snippet.id, solution.id))
                    child.addChild(leaf)
        pool = QTreeWidgetItem(["Все сниппеты", ""])
        self.tree.addTopLevelItem(pool)
        for snippet in self.view.snippets:
            item = QTreeWidgetItem(
                [
                    snippet.title,
                    self._snippet_meta(snippet),
                ]
            )
            item.setData(0, Qt.UserRole, ("snippet", snippet.id, 0))
            pool.addChild(item)
        self.tree.expandAll()

    @staticmethod
    def _snippet_meta(snippet):
        tags = f" · {', '.join(snippet.tags)}" if snippet.tags else ""
        return f"{snippet.language}{tags} · {snippet.status} · {snippet.open_seconds // 60} мин"

    def flush_snippet_time(self):
        if self.time_snippet_id is None or self.repetition is None:
            return
        now = time.monotonic()
        elapsed = max(0.0, now - self.time_started)
        self.time_started = now
        if elapsed:
            self.repetition.record_open_time(self.time_snippet_id, elapsed)

    def delete_item(self, kind, id):
        if QMessageBox.question(self, "Удаление", "Удалить выбранную запись?") == QMessageBox.Yes:
            self.service.delete(kind, id)
            self.refresh()

    def reset_item(self, snippet_id):
        self.service.reset(snippet_id)
        self.refresh()

    def train(self):
        item = self.tree.currentItem()
        if item is None or not item.data(0, Qt.UserRole):
            return
        kind, id, _parent = item.data(0, Qt.UserRole)
        if kind == "snippet":
            self.start_requested.emit(id)
