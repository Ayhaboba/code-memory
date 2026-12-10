from statistics import median

from PySide6.QtCore import QDateTime, QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QPainter, QPen
from PySide6.QtWidgets import QWidget


def nice_step(rough):
    """Красивый шаг сетки: 1/2/5 × 10^n."""
    if rough <= 0:
        return 1.0
    power = 10 ** (len(str(int(rough))) - 1)
    for mult in (1, 2, 5, 10):
        step = mult * power
        if step >= rough:
            return step
    return 10 * power


class SpeedChart(QWidget):
    """WPM по дням: линия медиан за день + приглушённые точки отдельных сессий."""

    def __init__(self):
        super().__init__()
        self.points = ()
        self.setMinimumHeight(220)

    def set_points(self, points):
        self.points = points
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        color = self.palette().text().color()
        grid = QColor(color)
        grid.setAlpha(40)
        painter.drawText(10, 16, "WPM / TIME")
        left, top = 45, 30
        bottom = self.height() - 28
        rect = QRectF(left, top, max(1, self.width() - left - 12), max(1, bottom - top))
        painter.setPen(QPen(color, 1))
        painter.drawLine(rect.bottomLeft(), rect.bottomRight())
        painter.drawLine(rect.bottomLeft(), rect.topLeft())
        if not self.points:
            painter.drawText(rect, Qt.AlignCenter, "Нет сессий")
            painter.end()
            return

        days = {}  # дата -> список wpm за день
        for stamp, value in self.points:
            date = QDateTime.fromString(stamp, Qt.ISODate).date()
            days.setdefault(date, []).append(value)

        daily = sorted((date, median(vals)) for date, vals in days.items())
        means = [value for _date, value in daily]
        high = max(means) * 1.1
        low = max(0.0, min(means) * 0.9)
        span = max(1.0, high - low)
        start, end = daily[0][0], daily[-1][0]
        days_span = max(1, start.daysTo(end))

        def x(date):
            return rect.left() + start.daysTo(date) / days_span * rect.width()

        def y(value):
            return rect.bottom() - (value - low) / span * rect.height()

        grid_font = painter.font()
        grid_font.setPointSizeF(max(7, grid_font.pointSizeF() - 1))
        painter.setFont(grid_font)

        # сетка по Y с подписями
        step = nice_step(span / 5)
        tick = (low // step + 1) * step
        while tick <= high:
            yy = y(tick)
            painter.setPen(QPen(grid, 1))
            painter.drawLine(QPointF(rect.left(), yy), QPointF(rect.right(), yy))
            painter.setPen(color)
            painter.drawText(QRectF(0, yy - 7, left - 6, 14), Qt.AlignRight | Qt.AlignVCenter, str(round(tick)))
            tick += step

        # подписи по X: даты, шаг подобран чтобы влезли
        label_days = max(1, days_span // max(1, int(rect.width() / 60)))
        tick_date = start
        while tick_date <= end:
            if start.daysTo(tick_date) % label_days == 0:
                xx = x(tick_date)
                painter.setPen(grid)
                painter.drawLine(QPointF(xx, rect.bottom()), QPointF(xx, rect.top()))
                painter.setPen(color)
                painter.drawText(QRectF(xx - 30, rect.bottom() + 6, 60, 14), Qt.AlignHCenter, tick_date.toString("dd.MM"))
            tick_date = tick_date.addDays(1)

        # сырые сессии — бледные точки
        faded = QColor(color)
        faded.setAlpha(50)
        painter.setPen(QPen(faded, 1))
        for stamp, value in self.points:
            date = QDateTime.fromString(stamp, Qt.ISODate).date()
            if low <= value <= high:
                painter.drawEllipse(QPointF(x(date), y(value)), 1.5, 1.5)

        # медианы за день — линия и точки
        painter.setPen(QPen(color, 2))
        previous = None
        for date, value in daily:
            point = QPointF(x(date), y(value))
            if previous is not None:
                painter.drawLine(previous, point)
            painter.drawEllipse(point, 3, 3)
            previous = point
        painter.end()
