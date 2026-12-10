from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QMenu,
)


class LibraryContextMenuMixin:
    def show_context_menu(self, position):
        if self.view is None:
            self.refresh()
        item = self.tree.itemAt(position)
        menu = QMenu(self)
        if item is None or not item.data(0, Qt.UserRole):
            self._empty_menu(menu)
        else:
            self.tree.setCurrentItem(item)
            kind, id, _parent = item.data(0, Qt.UserRole)
            if kind == "task":
                self._task_menu(menu, id)
            elif kind == "solution":
                self._solution_menu(menu, id)
            else:
                self._snippet_menu(menu, id)
        menu.exec(self.tree.viewport().mapToGlobal(position))

    def _action(self, menu, label, callback):
        action = menu.addAction(label)
        action.triggered.connect(lambda checked=False, function=callback: self.guard(function))
        return action

    def _empty_menu(self, menu):
        if self.importer:
            self._action(menu, "Импорт LeetCode", self.import_problem)
        self._action(menu, "+ Задача", self.add_task)
        menu.addSeparator()
        self._action(menu, "Развернуть всё", self.tree.expandAll)
        self._action(menu, "Свернуть всё", self.tree.collapseAll)

    def _task_menu(self, menu, task_id):
        self._action(menu, "Открыть условие", lambda: self.show_problem(task_id))
        self._action(menu, "+ Решение", lambda: self.solution_dialog(task_id))
        menu.addSeparator()
        self._action(menu, "Изменить", lambda: self.task_dialog(self._task(task_id)))
        self._action(menu, "Удалить", lambda: self.delete_item("task", task_id))

    def _solution_menu(self, menu, solution_id):
        self._action(menu, "+ Сниппет", self.snippet_dialog)
        self._action(
            menu,
            "Связать сниппеты",
            lambda: self.attach_snippets(solution_id),
        )
        self._action(
            menu,
            "Отвязать сниппеты",
            lambda: self.detach_snippets(solution_id),
        )
        menu.addSeparator()
        self._action(
            menu,
            "Изменить",
            lambda: self.edit_solution(solution_id),
        )
        self._action(
            menu,
            "Удалить",
            lambda: self.delete_item("solution", solution_id),
        )

    def _snippet_menu(self, menu, snippet_id):
        self._action(
            menu,
            "Тренировать",
            lambda: self.start_requested.emit(snippet_id),
        )
        self._action(
            menu,
            "Изменить код",
            lambda: self.snippet_dialog(self._snippet(snippet_id)),
        )
        self._action(
            menu,
            "Сброс прогресса",
            lambda: self.reset_item(snippet_id),
        )
        menu.addSeparator()
        self._action(
            menu,
            "Удалить",
            lambda: self.delete_item("snippet", snippet_id),
        )
