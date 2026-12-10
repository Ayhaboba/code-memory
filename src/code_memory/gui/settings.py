from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QComboBox,
    QDoubleSpinBox,
    QFormLayout,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from ..application.dto import SettingsView
from .theme import THEMES


class SettingsScreen(QWidget):
    saved = Signal()

    def __init__(self, service):
        super().__init__()
        self.service = service
        self.name, self.zone = QLineEdit(), QLineEdit()
        self.goal, self.strikes = QSpinBox(), QSpinBox()
        self.goal.setRange(1, 240)
        self.strikes.setRange(1, 50)
        self.accuracy = QDoubleSpinBox()
        self.accuracy.setRange(50, 100)
        self.rep_initial = QDoubleSpinBox()
        self.rep_initial.setRange(0.01, 100)
        self.rep_initial.setDecimals(2)
        self.rep_target = QDoubleSpinBox()
        self.rep_target.setRange(0.10, 0.99)
        self.rep_target.setDecimals(2)
        self.rep_target.setSingleStep(0.01)
        self.rep_min = QDoubleSpinBox()
        self.rep_min.setRange(0.1, 168)
        self.rep_min.setDecimals(1)
        self.rep_hard = QDoubleSpinBox()
        self.rep_hard.setRange(1.01, 20)
        self.rep_hard.setDecimals(2)
        self.rep_good = QDoubleSpinBox()
        self.rep_good.setRange(1.01, 20)
        self.rep_good.setDecimals(2)
        self.rep_easy = QDoubleSpinBox()
        self.rep_easy.setRange(1.01, 20)
        self.rep_easy.setDecimals(2)
        self.rep_max = QDoubleSpinBox()
        self.rep_max.setRange(1, 3650)
        self.rep_max.setDecimals(0)
        self.task_limit = QSpinBox()
        self.task_limit.setRange(1, 600)
        self.mode, self.theme, self.language = QComboBox(), QComboBox(), QComboBox()
        for title, key in (("Страйки", "strikes"), ("Точность", "accuracy")):
            self.mode.addItem(title, key)
        for key, theme in THEMES.items():
            self.theme.addItem(theme.name, key)
        self.language.addItem("Русский", "ru")
        self.language.addItem("English", "en")
        self.mode.currentIndexChanged.connect(self.update_fields)
        form = QFormLayout()
        for label, widget in (
            ("Студент", self.name),
            ("Часовой пояс", self.zone),
            ("Минут в день", self.goal),
            ("Правило", self.mode),
            ("Страйки", self.strikes),
            ("Точность", self.accuracy),
            ("S начальная, дней", self.rep_initial),
            ("Цель памяти", self.rep_target),
            ("Мин. интервал, часов", self.rep_min),
            ("Множитель Hard", self.rep_hard),
            ("Множитель Good", self.rep_good),
            ("Множитель Easy", self.rep_easy),
            ("Макс. интервал, дней", self.rep_max),
            ("Лимит задачи, минут", self.task_limit),
            ("Тема", self.theme),
            ("Язык", self.language),
        ):
            form.addRow(label, widget)
        save = QPushButton("СОХРАНИТЬ")
        save.clicked.connect(self.save)
        layout = QVBoxLayout(self)
        layout.addLayout(form)
        layout.addWidget(save)
        layout.addStretch()

    def update_fields(self):
        self.strikes.setEnabled(self.mode.currentData() == "strikes")
        self.accuracy.setEnabled(self.mode.currentData() == "accuracy")

    def refresh(self):
        view = self.service.get_settings()
        self.name.setText(view.name)
        self.zone.setText(view.timezone)
        self.goal.setValue(view.daily_goal_minutes)
        self.strikes.setValue(view.strikes)
        self.accuracy.setValue(view.accuracy)
        self.rep_initial.setValue(view.repetition_initial_stability)
        self.rep_target.setValue(view.repetition_target)
        self.rep_min.setValue(view.repetition_min_hours)
        self.rep_hard.setValue(view.repetition_hard)
        self.rep_good.setValue(view.repetition_good)
        self.rep_easy.setValue(view.repetition_easy)
        self.rep_max.setValue(view.repetition_max_days)
        self.task_limit.setValue(view.task_limit_minutes)
        for combo, value in (
            (self.mode, view.fail_mode),
            (self.theme, view.theme),
            (self.language, view.language),
        ):
            combo.setCurrentIndex(max(0, combo.findData(value)))
        self.update_fields()

    def save(self):
        try:
            self.service.save(
                SettingsView(
                    self.name.text(),
                    self.zone.text(),
                    self.goal.value(),
                    self.mode.currentData(),
                    self.strikes.value(),
                    self.accuracy.value(),
                    self.theme.currentData(),
                    self.language.currentData(),
                    self.rep_initial.value(),
                    self.rep_target.value(),
                    self.rep_min.value(),
                    self.rep_hard.value(),
                    self.rep_good.value(),
                    self.rep_easy.value(),
                    self.rep_max.value(),
                    self.task_limit.value(),
                )
            )
            self.saved.emit()
        except (ValueError, KeyError) as error:
            QMessageBox.warning(self, "Настройки", str(error))
