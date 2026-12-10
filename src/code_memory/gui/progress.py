from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QComboBox,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QSlider,
    QTreeWidget,
    QTreeWidgetItem,
    QVBoxLayout,
    QWidget,
)

from ..domain.repetition import RepetitionDistribution
from .charts import RepetitionChart, WorkloadChart


class RepetitionProgressScreen(QWidget):
    def __init__(self, service):
        super().__init__()
        self.service = service
        self.distribution = RepetitionDistribution()
        self.tree = QTreeWidget()
        self.tree.setHeaderLabels(["Сниппет", "Статус", "S", "Серия", "Следующее"])
        self.tree.header().setSectionResizeMode(0, QHeaderView.Stretch)
        self.tree.itemSelectionChanged.connect(self.load_current)
        self.chart = RepetitionChart()
        self.horizon = QComboBox()
        for label, days in (("7 дней", 7), ("14 дней", 14), ("30 дней", 30)):
            self.horizon.addItem(label, days)
        self.horizon.setCurrentIndex(1)
        self.horizon.currentIndexChanged.connect(
            lambda _index: self.chart.set_horizon_days(self.horizon.currentData())
        )
        self.workload = WorkloadChart()
        self.workload_mode = QComboBox()
        self.workload_mode.addItem("Факт", "actual")
        self.workload_mode.addItem("Прогноз", "forecast")
        self.workload_mode.currentIndexChanged.connect(lambda _index: self.load_workload())
        self.summary = QLabel()
        self.summary.setWordWrap(True)
        self.weight_sliders = {}
        self.weight_values = {}
        self.weights_sum = QLabel()
        self.weights_panel = self._build_weights()
        layout = QVBoxLayout(self)
        layout.addWidget(self.summary)
        layout.addWidget(self.weights_panel)
        split = QHBoxLayout()
        split.addWidget(self.tree, 1)
        right = QWidget()
        right_layout = QVBoxLayout(right)
        right_layout.setContentsMargins(0, 0, 0, 0)
        right_layout.addWidget(self.chart, 2)
        controls = QHBoxLayout()
        controls.addWidget(QLabel("Горизонт"))
        controls.addWidget(self.horizon)
        controls.addWidget(QLabel("Нагрузка по всем"))
        controls.addWidget(self.workload_mode)
        controls.addStretch()
        right_layout.addLayout(controls)
        right_layout.addWidget(self.workload, 1)
        self.right = right
        split.addWidget(right, 2)
        layout.addLayout(split, 1)
        self.right.setVisible(False)

    def _build_weights(self):
        panel = QWidget()
        row = QHBoxLayout(panel)
        row.setContentsMargins(0, 0, 0, 0)
        for grade, label in (
            ("again", "Again"),
            ("hard", "Hard"),
            ("good", "Good"),
            ("easy", "Easy"),
        ):
            box = QVBoxLayout()
            title = QLabel(label)
            slider = QSlider(Qt.Horizontal)
            slider.setRange(0, 100)
            value = QLabel()
            box.addWidget(title)
            box.addWidget(slider)
            box.addWidget(value)
            row.addLayout(box)
            self.weight_sliders[grade] = slider
            self.weight_values[grade] = value
            slider.valueChanged.connect(lambda _value: self.preview_weights())
            slider.sliderReleased.connect(self.save_weights)
        row.addWidget(self.weights_sum)
        return panel

    def _slider_values(self):
        return {grade: slider.value() for grade, slider in self.weight_sliders.items()}

    def set_weights(self, distribution):
        self.distribution = distribution
        values = {
            "again": distribution.again,
            "hard": distribution.hard,
            "good": distribution.good,
            "easy": distribution.easy,
        }
        for grade, slider in self.weight_sliders.items():
            value = round(values[grade])
            slider.blockSignals(True)
            slider.setValue(value)
            slider.blockSignals(False)
            self.weight_values[grade].setText(str(value))
        total = sum(round(value) for value in values.values())
        self.weights_sum.setText(f"сумма {total}%" + ("" if total == 100 else (" · нормализуется")))

    def preview_weights(self):
        values = self._slider_values()
        total = sum(values.values())
        for grade, value in values.items():
            self.weight_values[grade].setText(str(value))
        if total <= 0:
            self.weights_sum.setText("сумма 0% — задай больше 0")
            return
        self.distribution = RepetitionDistribution(
            values["again"], values["hard"], values["good"], values["easy"]
        )
        self.weights_sum.setText(f"сумма {total}%" + ("" if total == 100 else (" · нормализуется")))
        if self.tree.currentItem() is not None:
            self.load_current()
        if self.workload_mode.currentData() == "forecast":
            self.load_workload()

    def save_weights(self):
        if sum(self._slider_values().values()) <= 0:
            return
        self.service.save_distribution(self.distribution)
        self.weights_sum.setText(f"сумма {sum(self._slider_values().values())}% · сохранено")

    def refresh(self):
        self.set_weights(self.service.distribution())
        view = self.service.list_cards()
        self.tree.clear()
        active_item = None
        for card in view.cards:
            item = QTreeWidgetItem(
                [
                    card.title,
                    card.status,
                    f"{card.stability:.2f}",
                    str(card.repetition_no),
                    card.next_review_at or "—",
                ]
            )
            item.setData(0, Qt.UserRole, (card.snippet_id, card.event_count))
            if card.event_count == 0:
                item.setFlags(item.flags() & ~Qt.ItemIsEnabled & ~Qt.ItemIsSelectable)
                item.setToolTip(0, "Нет повторений — карточка станет активной после первой оценки")
            elif active_item is None:
                active_item = item
            self.tree.addTopLevelItem(item)
        if active_item is not None:
            self.right.setVisible(True)
            self.tree.setCurrentItem(active_item)
            self.load_current()
            self.load_workload()
        elif view.cards:
            self.summary.setText(
                "Нет карточек с повторениями. Они появятся в списке, но станут "
                "активными после первой оценки."
            )
            self.chart.set_progress(None)
            self.workload.set_workload(None)
            self.right.setVisible(False)
        else:
            self.summary.setText(
                "Пока нет карточек повторения. Освой сниппет до конца — карточка появится здесь."
            )
            self.chart.set_progress(None)
            self.workload.set_workload(None)
            self.right.setVisible(False)

    def load_workload(self):
        projected = self.workload_mode.currentData() == "forecast"
        self.workload.set_workload(self.service.workload(30, self.distribution, projected))

    def load_current(self):
        item = self.tree.currentItem()
        if item is None:
            self.right.setVisible(False)
            return
        data = item.data(0, Qt.UserRole)
        if not data or not data[1]:
            self.right.setVisible(False)
            return
        self.right.setVisible(True)
        snippet_id = data[0]
        try:
            progress = self.service.progress(snippet_id, self.distribution)
        except LookupError as error:
            self.summary.setText(str(error))
            return
        self.chart.set_progress(progress)
        self.summary.setText(
            f"{progress.title} · {progress.language} · {progress.status}\n"
            f"S = {progress.stability:.2f} дн · цель {progress.target_retention:.0%} · "
            f"серия {progress.repetition_no} · срывов {progress.lapses}\n"
            f"Следующее повторение: {progress.next_review_at or '—'} · "
            f"всего открыт: {progress.open_seconds // 60} мин {progress.open_seconds % 60} с"
        )
