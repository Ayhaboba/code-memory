from PySide6.QtCore import Signal
from PySide6.QtGui import QKeySequence, QShortcut
from PySide6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from ..domain.values import MAX_STAGE
from .canvas import CodeCanvas


class TrainScreen(QWidget):
    next_requested = Signal()
    repeat_requested = Signal()
    rating_requested = Signal(str)

    def __init__(self, controller):
        super().__init__()
        self.controller = controller
        self.header, self.rule = QLabel(), QLabel()
        self.canvas = CodeCanvas()
        self.canvas.key_requested.connect(controller.press)
        self.finish = QPushButton("ЗАВЕРШИТЬ")
        self.finish.clicked.connect(self.advance)
        self.abort = QPushButton("СДАТЬСЯ / ESC")
        self.abort.clicked.connect(self.abort_current)
        footer = QHBoxLayout()
        footer.addWidget(self.rule, 1)
        footer.addWidget(self.finish)
        footer.addWidget(self.abort)
        self.rating_bar = QWidget()
        ratings = QHBoxLayout(self.rating_bar)
        ratings.setContentsMargins(0, 0, 0, 0)
        self.rate_buttons = {}
        for grade, label in (
            ("again", "НЕ ПОМНЮ"),
            ("hard", "ТРУДНО"),
            ("good", "ХОРОШО"),
            ("easy", "ЛЕГКО"),
        ):
            button = QPushButton(label)
            button.clicked.connect(
                lambda checked=False, value=grade: self.rating_requested.emit(value)
            )
            self.rate_buttons[grade] = button
            ratings.addWidget(button)
        self.rating_bar.hide()
        layout = QVBoxLayout(self)
        layout.addWidget(self.header)
        layout.addWidget(self.canvas, 1)
        self.result = QLabel()
        self.result.setObjectName("result")
        self.result.setWordWrap(True)
        layout.addWidget(self.result)
        layout.addLayout(footer)
        layout.addWidget(self.rating_bar)
        controller.train_changed.connect(self.render)
        controller.result_ready.connect(self.display_result)
        QShortcut(QKeySequence("Escape"), self, activated=self.abort_current)
        QShortcut(QKeySequence("Ctrl+Return"), self, activated=self.advance)
        QShortcut(QKeySequence("Ctrl+Enter"), self, activated=self.advance)

    def advance(self):
        if self.controller.current and self.controller.current.mode == "repetition":
            self.controller.finish_repetition()
            return
        if self.controller.current and self.controller.current.finished:
            self.repeat_requested.emit()
        else:
            self.controller.complete()

    def abort_current(self):
        if self.controller.current and self.controller.current.mode == "repetition":
            self.controller.cancel()
            self.repeat_requested.emit()
        else:
            self.controller.complete(True)

    def display_result(self, result):
        self.result.setText(
            f"{'ПРОЙДЕНО' if result.passed else 'ПРОВАЛ'} · {result.accuracy:.1f}% · "
            f"{result.reason} · Ctrl+Enter — ещё попытка"
        )
        self.result.setToolTip(result.diff)
        self.result.setProperty("tone", "ok" if result.passed else "bad")
        self.result.style().unpolish(self.result)
        self.result.style().polish(self.result)
        self.canvas.setFocus()

    def render(self, view):
        repetition = view.mode == "repetition"
        finished = view.finished
        self.finish.setVisible(not repetition or not finished)
        self.abort.setVisible(not repetition or not finished)
        self.rating_bar.setVisible(repetition and finished)
        if repetition:
            if finished:
                self.header.setText(f"ПОВТОРЕНИЕ · {view.title}")
            else:
                self.header.setText(
                    f"ПОВТОРЕНИЕ · {view.title}\n"
                    f"Введи код по памяти · символов: {view.cursor} · время: {view.seconds:.1f}s"
                )
            self.rule.clear()
            self.finish.setText("ЗАВЕРШИТЬ · CTRL+ENTER")
            self.finish.setEnabled(True)
            for grade, button in self.rate_buttons.items():
                visible = finished and (grade == "again" or view.cursor > 0)
                button.setVisible(visible)
                button.setEnabled(visible)
            if not finished:
                self.result.clear()
                self.result.setToolTip("")
            self.canvas.set_view(view)
            return
        accuracy = f"{view.accuracy:.1f}%" if view.accuracy >= 0 else "—"
        self.header.setText(
            f"{view.title} · Этап {view.stage}/{MAX_STAGE} · "
            f"Попытка {view.attempt}/3 · {view.mode}\n"
            f"WPM {view.wpm:.1f} · CPM {view.cpm:.1f} · Accuracy {accuracy} · "
            f"Time {view.seconds:.1f}s"
        )
        self.rule.setText(f"{view.rule} · Ошибок: {view.strikes}")
        if view.drill_line:
            self.rule.setText(
                f"ОТРАБОТКА СТРОКИ {view.drill_line} · Чистых подряд: "
                f"{view.drill_repetitions}/3 · Ошибка сбрасывает серию"
            )
        self.canvas.set_view(view)
        self.finish.setText(
            "ЕЩЁ ПОПЫТКА · CTRL+ENTER" if view.finished else "ЗАВЕРШИТЬ · CTRL+ENTER"
        )
        self.finish.setEnabled(True)
        self.abort.setEnabled(not view.finished)
        if not view.finished:
            self.result.clear()
            self.result.setToolTip("")
