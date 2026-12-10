from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)


class RepetitionScreen(QWidget):
    start_requested = Signal(int)

    def __init__(self, service):
        super().__init__()
        self.service = service
        self.view = None
        self.title = QLabel("ПОВТОРЕНИЕ")
        self.title.setObjectName("title")
        self.meta = QLabel()
        self.meta.setWordWrap(True)
        self.result = QLabel()
        self.result.setWordWrap(True)
        self.start = QPushButton("ПИСАТЬ КОД")
        self.start.setObjectName("primary")
        self.start.clicked.connect(self.start_current)
        self.next = QPushButton("ОБНОВИТЬ")
        self.next.clicked.connect(self.refresh)
        buttons = QHBoxLayout()
        buttons.addWidget(self.start)
        buttons.addWidget(self.next)
        layout = QVBoxLayout(self)
        layout.addWidget(self.title)
        layout.addWidget(self.meta)
        layout.addWidget(self.result)
        layout.addStretch()
        layout.addLayout(buttons)

    def refresh(self):
        self.result.clear()
        self.view = self.service.next_card()
        if self.view.due:
            self.title.setText(self.view.title)
            self.meta.setText(
                f"{self.view.language} · {self.view.status} · S = {self.view.stability:.2f} дн · "
                f"серия {self.view.repetition_no} · срывов {self.view.lapses}\n"
                f"К повторению: {self.view.due_count} · следующее: {self.view.next_review_at}"
            )
        else:
            self.title.setText("НЕТ КАРТОЧЕК К ПОВТОРЕНИЮ")
            self.meta.setText(
                "Все карточки на сегодня закрыты. Можно посмотреть график в разделе «Прогресс»."
            )
        self.start.setVisible(self.view.due and bool(self.view.snippet_id))

    def start_current(self):
        if self.view and self.view.due:
            self.start_requested.emit(self.view.snippet_id)

    def show_result(self, result):
        labels = {
            "again": "НЕ ПОМНЮ",
            "hard": "ТРУДНО",
            "good": "ХОРОШО",
            "easy": "ЛЕГКО",
        }
        self.result.setText(
            f"{result.title}: {labels.get(result.grade, result.grade.upper())} · "
            f"S {result.stability:.2f} дн · следующий через "
            f"{result.interval_days:.2f} дн ({result.next_review_at})"
        )
