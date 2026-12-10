from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPlainTextEdit,
    QVBoxLayout,
)

from .charts import RepetitionChart


class EntityDialog(QDialog):
    def __init__(self, title, fields, parent=None):
        super().__init__(parent)
        self.setWindowTitle(title)
        self.resize(720, 520)
        self.fields = {}
        form = QFormLayout()
        for key, label, value, multiline in fields:
            editor = QPlainTextEdit(str(value or "")) if multiline else QLineEdit(str(value or ""))
            self.fields[key] = editor
            form.addRow(label, editor)
        buttons = QDialogButtonBox(QDialogButtonBox.Save | QDialogButtonBox.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout = QVBoxLayout(self)
        layout.addLayout(form)
        layout.addWidget(buttons)

    def values(self):
        return {
            key: field.toPlainText() if isinstance(field, QPlainTextEdit) else field.text()
            for key, field in self.fields.items()
        }


class SolutionDialog(QDialog):
    def __init__(self, task_id, solution=None, template="", parent=None):
        super().__init__(parent)
        self.task_id = task_id
        self.setWindowTitle("Решение")
        self.resize(800, 620)
        self.name = QLineEdit(solution.name if solution else "")
        self.language = QComboBox()
        self.language.setEditable(True)
        self.language.addItems(
            ["python", "cpp", "java", "javascript", "typescript", "go", "rust", "csharp", "bash"]
        )
        if solution:
            self.language.setCurrentText(solution.language)
        self.text = QPlainTextEdit(solution.text if solution else template)
        self.notes = QPlainTextEdit(solution.notes if solution else "")
        self.solved = QCheckBox("Решено")
        self.solved.setChecked(solution.solved if solution else False)
        self.analyzed = QCheckBox("Разобрано")
        self.analyzed.setChecked(solution.analyzed if solution else False)
        form = QFormLayout()
        form.addRow("Название", self.name)
        form.addRow("Язык", self.language)
        form.addRow("Код", self.text)
        form.addRow("Заметки", self.notes)
        flags = QHBoxLayout()
        flags.addWidget(self.solved)
        flags.addWidget(self.analyzed)
        form.addRow("Статус", flags)
        buttons = QDialogButtonBox(QDialogButtonBox.Save | QDialogButtonBox.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout = QVBoxLayout(self)
        layout.addLayout(form)
        layout.addWidget(buttons)

    def values(self):
        return {
            "task_id": self.task_id,
            "name": self.name.text(),
            "language": self.language.currentText().strip() or "python",
            "text": self.text.toPlainText(),
            "notes": self.notes.toPlainText(),
            "solved": self.solved.isChecked(),
            "analyzed": self.analyzed.isChecked(),
        }


class RepetitionProgressDialog(QDialog):
    def __init__(self, repetition, snippet_id, parent=None):
        super().__init__(parent)
        self.action = None
        self.setWindowTitle("Прогресс повторения")
        self.resize(820, 560)
        progress = repetition.progress(snippet_id)
        chart = RepetitionChart()
        chart.set_progress(progress)
        summary = QLabel(
            f"{progress.title} · {progress.language} · {progress.status}\n"
            f"S = {progress.stability:.2f} дн · цель {progress.target_retention:.0%} · "
            f"серия {progress.repetition_no} · срывов {progress.lapses}\n"
            f"Следующее повторение: {progress.next_review_at or '—'} · "
            f"открыт {progress.open_seconds // 60} мин {progress.open_seconds % 60} с"
        )
        summary.setWordWrap(True)
        explanation = QLabel(
            "Код сниппета изменился.\n"
            "«Сохранить прогресс» — оставить S, дату следующего повторения и историю.\n"
            "«Сбросить карточку» — начать повторения заново: stage 0, S = начальная, "
            "история событий удалится."
        )
        explanation.setWordWrap(True)
        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        buttons.button(QDialogButtonBox.Ok).setText("СОХРАНИТЬ ПРОГРЕСС")
        reset = buttons.addButton("СБРОСИТЬ КАРТОЧКУ", QDialogButtonBox.DestructiveRole)
        buttons.accepted.connect(self.keep)
        reset.clicked.connect(self.reset)
        buttons.rejected.connect(self.reject)
        layout = QVBoxLayout(self)
        layout.addWidget(summary)
        layout.addWidget(explanation)
        layout.addWidget(chart, 1)
        layout.addWidget(buttons)

    def keep(self):
        self.action = "keep"
        self.accept()

    def reset(self):
        self.action = "reset"
        self.accept()
