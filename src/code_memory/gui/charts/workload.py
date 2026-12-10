from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QPainter, QPen
from PySide6.QtWidgets import QWidget


class WorkloadChart(QWidget):
    def __init__(self):
        super().__init__()
        self.view = None
        self.setMinimumHeight(150)

    def set_workload(self, view):
        self.view = view
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.setPen(self.palette().text().color())
        mode = "ПРОГНОЗ" if self.view and self.view.projected else "ФАКТ"
        painter.drawText(10, 20, f"НАГРУЗКА ПО ВСЕМ КАРТОЧКАМ · 30 ДНЕЙ · {mode}")
        rect = QRectF(42, 34, max(1, self.width() - 55), max(1, self.height() - 66))
        painter.drawLine(rect.bottomLeft(), rect.bottomRight())
        painter.drawLine(rect.bottomLeft(), rect.topLeft())
        if self.view is None or not self.view.points:
            painter.drawText(rect, Qt.AlignCenter, "Нет данных")
            painter.end()
            return
        counts = [point.count for point in self.view.points]
        maximum = max([1, *counts])
        grid = QColor(self.palette().text().color())
        grid.setAlpha(127)
        for index in range(5):
            y = rect.bottom() - rect.height() * index / 4
            painter.setPen(QPen(grid, 1))
            painter.drawLine(QPointF(rect.left(), y), QPointF(rect.right(), y))
            painter.setPen(QPen(self.palette().text().color(), 1))
            painter.drawText(
                QRectF(rect.left() - 34, y - 8, 28, 16),
                Qt.AlignRight | Qt.AlignVCenter,
                str(round(maximum * index / 4)),
            )
        width = rect.width() / len(self.view.points)
        bar_width = max(1.0, width * 0.62)
        bar_color = QColor(self.palette().highlight().color())
        bar_color.setAlpha(210)
        painter.setBrush(bar_color)
        painter.setPen(Qt.NoPen)
        label_step = 1 if len(self.view.points) <= 31 else max(1, len(self.view.points) // 12)
        base_font = painter.font()
        label_font = painter.font()
        label_font.setPointSize(7)
        for index, point in enumerate(self.view.points):
            height = rect.height() * point.count / maximum
            x = rect.left() + index * width + (width - bar_width) / 2
            painter.fillRect(QRectF(x, rect.bottom() - height, bar_width, height), bar_color)
            if index % label_step == 0 or index == len(self.view.points) - 1:
                painter.setPen(QPen(self.palette().text().color(), 1))
                painter.setFont(label_font)
                painter.drawText(
                    QRectF(
                        rect.left() + index * width - 10,
                        rect.bottom() + 4,
                        width + 20,
                        16,
                    ),
                    Qt.AlignCenter,
                    point.day[8:],
                )
        painter.setFont(base_font)
        painter.setPen(QPen(self.palette().text().color(), 1))
        painter.drawText(
            QRectF(rect.right() - 160, 6, 150, 16),
            Qt.AlignRight | Qt.AlignVCenter,
            f"всего: {self.view.total}",
        )
        painter.end()
