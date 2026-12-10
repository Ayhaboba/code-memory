from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QCheckBox,
    QDialog,
    QDialogButtonBox,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QTreeWidget,
    QTreeWidgetItem,
    QVBoxLayout,
)


class SnippetPickerDialog(QDialog):
    """Чекер сниппетов для привязки/отвязки у решения."""

    def __init__(self, title, snippets, action, parent=None):
        super().__init__(parent)
        self.setWindowTitle(title)
        self.resize(720, 520)
        self.tree = QTreeWidget()
        self.tree.setHeaderLabels(["Сниппет", "Язык", "Теги"])
        self.tree.header().setSectionResizeMode(0, QHeaderView.Stretch)
        for snippet in snippets:
            item = QTreeWidgetItem(
                [snippet.title, snippet.language, ", ".join(snippet.tags) or "—"]
            )
            item.setFlags(item.flags() | Qt.ItemIsUserCheckable)
            item.setCheckState(0, Qt.Unchecked)
            item.setData(0, Qt.UserRole, snippet.id)
            self.tree.addTopLevelItem(item)

        self.select_all = QCheckBox("Выбрать все")
        self.select_all.stateChanged.connect(self.toggle_all)
        header = QHBoxLayout()
        header.addWidget(QLabel(f"Доступно сниппетов: {len(snippets)}"))
        header.addStretch()
        header.addWidget(self.select_all)

        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        buttons.button(QDialogButtonBox.Ok).setText(action)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)

        layout = QVBoxLayout(self)
        layout.addLayout(header)
        layout.addWidget(self.tree, 1)
        layout.addWidget(buttons)

    def toggle_all(self, state):
        checked = bool(state.value) if hasattr(state, "value") else bool(state)
        for index in range(self.tree.topLevelItemCount()):
            self.tree.topLevelItem(index).setCheckState(0, Qt.Checked if checked else Qt.Unchecked)

    def selected_ids(self):
        return tuple(
            self.tree.topLevelItem(index).data(0, Qt.UserRole)
            for index in range(self.tree.topLevelItemCount())
            if self.tree.topLevelItem(index).checkState(0) == Qt.Checked
        )
