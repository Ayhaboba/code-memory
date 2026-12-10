from PySide6.QtWidgets import (
    QLabel,
    QVBoxLayout,
    QWidget,
)

from .charts import KeyboardHeatmap, SpeedChart


class StatsScreen(QWidget):
    def __init__(self, service):
        super().__init__()
        self.service = service
        self.summary = QLabel()
        self.summary.setWordWrap(True)
        self.chart, self.heat = SpeedChart(), KeyboardHeatmap()
        layout = QVBoxLayout(self)
        layout.addWidget(self.summary)
        layout.addWidget(self.chart, 1)
        layout.addWidget(self.heat)

    def refresh(self):
        view = self.service.get_stats()
        self.summary.setText(
            f"Сессий: {view.sessions} · WPM: {view.avg_wpm:.1f} · "
            f"Точность: {view.avg_accuracy:.1f}% · Время: {view.minutes:.1f} мин · "
            f"Освоено: {view.mastered}/{view.total}\n"
            f"Прогноз на 7 дней: {view.forecast_low:.1f} / {view.forecast_mid:.1f} / "
            f"{view.forecast_high:.1f}"
        )
        self.chart.set_points(view.speed_points)
        self.heat.set_errors(view.heatmap)
