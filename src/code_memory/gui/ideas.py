from dataclasses import replace

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QApplication,
    QCheckBox,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPlainTextEdit,
    QPushButton,
    QTreeWidget,
    QTreeWidgetItem,
    QVBoxLayout,
    QWidget,
)


class IdeaEditDialog(QDialog):
    def __init__(self, idea, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Идея")
        self.resize(820, 620)
        self.name = QLineEdit(idea.name)
        self.language = QLineEdit(idea.language)
        self.code = QPlainTextEdit(idea.code)
        form = QFormLayout()
        form.addRow("Название", self.name)
        form.addRow("Язык", self.language)
        form.addRow("Код", self.code)
        buttons = QDialogButtonBox(QDialogButtonBox.Save | QDialogButtonBox.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout = QVBoxLayout(self)
        layout.addLayout(form)
        layout.addWidget(buttons)

    def values(self):
        return (
            self.name.text().strip(),
            self.language.text().strip() or "python",
            self.code.toPlainText(),
        )


class IdeaImportScreen(QWidget):
    """Вставка JSON из буфера и создание сниппетов из atomic_ideas."""

    imported = Signal(int)

    def __init__(self, service):
        super().__init__()
        self.service = service
        self.batch = None
        self._loading = False

        self.editor = QPlainTextEdit()
        self.editor.setPlaceholderText(
            "Вставь JSON экстрактора, например:\n"
            '{"atomic_ideas": [{"name": "...", "canonical_code": "..."}]}'
        )
        self.editor.setMinimumHeight(190)

        self.paste = QPushButton("ВСТАВИТЬ ИЗ БУФЕРА")
        self.paste.clicked.connect(self.paste_clipboard)
        self.parse_button = QPushButton("РАЗОБРАТЬ")
        self.parse_button.clicked.connect(self.parse)
        self.clear_button = QPushButton("ОЧИСТИТЬ")
        self.clear_button.clicked.connect(self.clear)
        self.select_all = QCheckBox("Выбрать все")
        self.select_all.setChecked(True)
        self.select_all.stateChanged.connect(self.toggle_all)
        self.create_button = QPushButton("СОЗДАТЬ СНИППЕТЫ")
        self.create_button.setObjectName("primary")
        self.create_button.clicked.connect(self.create)

        top = QHBoxLayout()
        top.addWidget(self.paste)
        top.addWidget(self.parse_button)
        top.addWidget(self.clear_button)
        top.addStretch()
        top.addWidget(self.select_all)
        top.addWidget(self.create_button)

        self.summary = QLabel("Вставь JSON — идеи появятся в списке ниже.")
        self.summary.setWordWrap(True)
        self.tree = QTreeWidget()
        self.tree.setHeaderLabels(["Идея", "Язык", "Категория", "Строк"])
        self.tree.header().setSectionResizeMode(0, QHeaderView.Stretch)
        self.tree.currentItemChanged.connect(self.show_code)

        self.mechanism = QLabel()
        self.mechanism.setWordWrap(True)
        self.preview = QPlainTextEdit()
        self.preview.setReadOnly(False)
        self.preview.setMaximumHeight(220)
        self.preview.textChanged.connect(self.code_changed)
        self.edit_button = QPushButton("РЕДАКТИРОВАТЬ")
        self.edit_button.clicked.connect(self.edit_selected)
        code_header = QHBoxLayout()
        code_header.addWidget(QLabel("Код — можно править прямо здесь"))
        code_header.addStretch()
        code_header.addWidget(self.edit_button)
        self.status = QLabel()
        self.status.setWordWrap(True)

        layout = QVBoxLayout(self)
        layout.addWidget(QLabel("Импорт идей: JSON из буфера → сниппеты в библиотеке"))
        layout.addWidget(self.editor)
        layout.addLayout(top)
        layout.addWidget(self.summary)
        layout.addWidget(self.tree, 1)
        layout.addWidget(self.mechanism)
        layout.addLayout(code_header)
        layout.addWidget(self.preview)
        layout.addWidget(self.status)

    def refresh(self):
        pass

    def paste_clipboard(self):
        text = QApplication.clipboard().text()
        if not text.strip():
            QMessageBox.information(self, "Импорт идей", "Буфер обмена пуст")
            return
        self.editor.setPlainText(text)
        self.parse()

    def parse(self):
        try:
            self.batch = self.service.parse(self.editor.toPlainText())
        except ValueError as error:
            self.batch = None
            self.tree.clear()
            self.summary.setText(str(error))
            self.status.clear()
            QMessageBox.warning(self, "Импорт идей", str(error))
            return
        self.populate()

    def populate(self):
        self.tree.clear()
        for idea in self.batch.ideas:
            item = QTreeWidgetItem(
                [
                    idea.name,
                    idea.language,
                    idea.category or "—",
                    str(len(idea.code.splitlines())),
                ]
            )
            item.setFlags(item.flags() | Qt.ItemIsUserCheckable)
            item.setCheckState(0, Qt.Checked if self.select_all.isChecked() else Qt.Unchecked)
            item.setData(0, Qt.UserRole, idea)
            item.setToolTip(0, idea.mechanism or idea.code)
            self.tree.addTopLevelItem(item)
        if self.tree.topLevelItemCount():
            self.tree.setCurrentItem(self.tree.topLevelItem(0))
        self.summary.setText(
            f"Идей: {len(self.batch.ideas)} · предупреждений: {len(self.batch.warnings)}"
        )
        self.status.setText("\n".join(self.batch.warnings[:3]))
        self.status.setToolTip("\n".join(self.batch.warnings))

    def toggle_all(self, state):
        checked = state == Qt.Checked.value if hasattr(state, "value") else bool(state)
        for index in range(self.tree.topLevelItemCount()):
            self.tree.topLevelItem(index).setCheckState(0, Qt.Checked if checked else Qt.Unchecked)

    def show_code(self, item, _previous=None):
        idea = item.data(0, Qt.UserRole) if item else None
        self._loading = True
        self.mechanism.setText(idea.mechanism if idea else "")
        self.preview.setPlainText(idea.code if idea else "")
        self._loading = False

    def code_changed(self):
        if self._loading:
            return
        item = self.tree.currentItem()
        idea = item.data(0, Qt.UserRole) if item else None
        if idea is None:
            return
        idea = replace(idea, code=self.preview.toPlainText())
        item.setData(0, Qt.UserRole, idea)
        item.setText(3, str(len(idea.code.splitlines())))

    def edit_selected(self):
        item = self.tree.currentItem()
        idea = item.data(0, Qt.UserRole) if item else None
        if idea is None:
            QMessageBox.information(self, "Идея", "Выбери идею в списке")
            return
        dialog = IdeaEditDialog(idea, self)
        if dialog.exec() != QDialog.Accepted:
            return
        name, language, code = dialog.values()
        if not code.strip():
            QMessageBox.warning(self, "Идея", "Код не может быть пустым")
            return
        idea = replace(
            idea,
            name=name or idea.name,
            language=language,
            code=code,
        )
        item.setData(0, Qt.UserRole, idea)
        item.setText(0, idea.name)
        item.setText(1, idea.language)
        item.setText(3, str(len(idea.code.splitlines())))
        self.show_code(item)

    def checked_ideas(self):
        ideas = []
        for index in range(self.tree.topLevelItemCount()):
            item = self.tree.topLevelItem(index)
            if item.checkState(0) == Qt.Checked:
                ideas.append(item.data(0, Qt.UserRole))
        return tuple(ideas)

    def create(self):
        if not self.batch or not self.batch.ideas:
            QMessageBox.information(self, "Импорт идей", "Сначала вставь и разбери JSON")
            return
        ideas = self.checked_ideas()
        if not ideas:
            QMessageBox.information(self, "Импорт идей", "Выбери хотя бы одну идею")
            return
        result = self.service.create(ideas)
        message = (
            f"Создано: {result.created} · "
            f"пропущено дубликатов: {result.skipped} · "
            f"ошибок: {result.failed}"
        )
        self.status.setText(message)
        self.status.setToolTip("\n".join(result.messages))
        if result.failed:
            QMessageBox.warning(
                self,
                "Импорт идей",
                message + "\n\n" + "\n".join(result.messages[:5]),
            )
        else:
            QMessageBox.information(self, "Импорт идей", message)
        if result.created:
            self.imported.emit(result.created)

    def clear(self):
        self.editor.clear()
        self.batch = None
        self.tree.clear()
        self._loading = True
        self.preview.clear()
        self._loading = False
        self.mechanism.clear()
        self.summary.setText("Вставь JSON — идеи появятся в списке ниже.")
        self.status.clear()
