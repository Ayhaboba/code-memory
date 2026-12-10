import math
from datetime import datetime, timedelta

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QPainter, QPen
from PySide6.QtWidgets import QWidget


class RepetitionChart(QWidget):
    def __init__(self):
        super().__init__()
        self.progress = None
        self.horizon_days = 14
        self.setMinimumHeight(300)

    def set_progress(self, progress):
        self.progress = progress
        self.update()

    def set_horizon_days(self, days):
        self.horizon_days = max(1, int(days))
        self.update()

    @staticmethod
    def _moment(value):
        return datetime.fromisoformat(value) if value else None

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        base_font = painter.font()
        title_font = painter.font()
        title_font.setPointSize(16)
        title_font.setBold(True)
        painter.setFont(title_font)
        painter.setPen(self.palette().text().color())
        painter.drawText(10, 30, "ГРАФИК ЗАБЫВАНИЯ по формуле ЭББИНГАУЗА")
        painter.setFont(base_font)
        rect = QRectF(72, 70, max(1, self.width() - 104), max(1, self.height() - 130))
        if self.progress is None:
            painter.drawText(rect, Qt.AlignCenter, "Выберите сниппет")
            painter.end()
            return
        events = [e for e in self.progress.events if self._moment(e.reviewed_at)]
        if not events:
            painter.drawText(
                rect,
                Qt.AlignCenter,
                "Пока нет повторений — график появится после первой оценки",
            )
            painter.end()
            return
        painter.drawLine(rect.bottomLeft(), rect.bottomRight())
        painter.drawLine(rect.bottomLeft(), rect.topLeft())
        target = self.progress.target_retention
        now = datetime.now().astimezone()
        points = [self._moment(e.reviewed_at) for e in events]
        next_review = self._moment(self.progress.next_review_at)
        start = min(points) if points else now
        forecast_end = max(
            [
                self._moment(point.next_review_at)
                for forecast in getattr(self.progress, "forecasts", ())
                for point in forecast.points
                if self._moment(point.next_review_at)
            ]
            or [now]
        )
        horizon = max(start, now) + timedelta(days=self.horizon_days)
        end = min(
            horizon,
            max([start, next_review or now, now, min(forecast_end, horizon)]),
        )
        if end <= start:
            end = start + timedelta(days=1)
        span = max(1.0, (end - start).total_seconds() / 86400)
        span = float(max(1, math.ceil(span)))
        end = start + timedelta(days=span)
        y_min = max(0.0, math.floor((target - 0.10) * 10) / 10)
        y_span = max(0.05, 1.0 - y_min)

        def y_of(value):
            return rect.bottom() - (value - y_min) / y_span * rect.height()

        curve_color = QColor(self.palette().highlight().color())
        expected_color = QColor(self.palette().text().color())
        grid = QColor(self.palette().text().color())
        grid.setAlpha(127)
        for percent in range(round(y_min * 100), 101, 10):
            y = y_of(percent / 100)
            painter.setPen(QPen(grid, 1))
            painter.drawLine(QPointF(rect.left(), y), QPointF(rect.right(), y))
            painter.setPen(QPen(self.palette().text().color(), 1))
            painter.drawText(
                QRectF(rect.left() - 46, y - 8, 40, 16),
                Qt.AlignRight | Qt.AlignVCenter,
                f"{percent}%",
            )
        days_total = max(1, round(span))
        original_font = painter.font()
        tick_font = painter.font()
        tick_font.setPointSize(6 if days_total > 20 else 7)
        light_grid = QColor(self.palette().text().color())
        light_grid.setAlpha(45)
        for day in range(days_total + 1):
            x = rect.left() + rect.width() * day / days_total
            if day % 7 == 0:
                painter.setPen(QPen(grid, 1))
            else:
                painter.setPen(QPen(light_grid, 1))
            painter.drawLine(QPointF(x, rect.top()), QPointF(x, rect.bottom()))
            if day >= 1:
                painter.setPen(QPen(self.palette().text().color(), 1))
                painter.drawLine(QPointF(x, rect.bottom()), QPointF(x, rect.bottom() + 4))
                painter.setFont(tick_font)
                painter.drawText(
                    QRectF(x - 10, rect.bottom() + 4, 20, 12),
                    Qt.AlignCenter,
                    str(day),
                )
        painter.setFont(original_font)
        painter.setPen(QPen(self.palette().text().color(), 1))
        painter.drawText(QRectF(rect.left() - 46, rect.top() - 22, 60, 16), "R, %")
        painter.drawText(QRectF(rect.right() - 34, rect.bottom() + 24, 50, 16), "дни")
        target_y = y_of(target)
        target_color = QColor(self.palette().text().color())
        target_color.setAlpha(90)
        painter.setPen(QPen(target_color, 1, Qt.DashLine))
        painter.drawLine(QPointF(rect.left(), target_y), QPointF(rect.right(), target_y))
        painter.setPen(QPen(curve_color, 2))
        segments = []
        if events:
            for index, item in enumerate(events):
                segment_start = self._moment(item.reviewed_at)
                segment_end = (
                    self._moment(events[index + 1].reviewed_at)
                    if index + 1 < len(events)
                    else max(next_review or now, now)
                )
                segments.append((segment_start, segment_end, item.stability_after))
        else:
            segments.append((start, end, self.progress.stability))
        for segment_start, segment_end, raw_stability in segments:
            if segment_end <= segment_start:
                continue
            stability = max(0.001, raw_stability)
            steps = 80
            previous = None
            for step in range(steps + 1):
                moment = segment_start + (segment_end - segment_start) * (step / steps)
                elapsed = (moment - segment_start).total_seconds() / 86400
                retention = math.exp(-elapsed / stability)
                if retention < y_min:
                    previous = None
                    continue
                point = QPointF(
                    rect.left() + (moment - start).total_seconds() / 86400 / span * rect.width(),
                    y_of(retention),
                )
                if previous is not None:
                    painter.drawLine(previous, point)
                previous = point
        expected_labels = []
        for forecast in getattr(self.progress, "forecasts", ()):
            if forecast.grade != "expected":
                continue
            color = QColor(expected_color)
            color.setAlpha(210)
            painter.setPen(QPen(color, 2, Qt.DashDotLine))
            for point in forecast.points:
                segment_start = self._moment(point.review_at)
                segment_end = self._moment(point.next_review_at)
                if (
                    segment_start is None
                    or segment_end is None
                    or segment_end <= segment_start
                    or segment_start >= end
                ):
                    continue
                actual_end = segment_end
                segment_end = min(actual_end, end)
                stability = max(0.001, point.stability)
                previous = None
                for step in range(31):
                    moment = segment_start + (segment_end - segment_start) * (step / 30)
                    elapsed = (moment - segment_start).total_seconds() / 86400
                    retention = math.exp(-elapsed / stability)
                    if retention < y_min:
                        previous = None
                        continue
                    current = QPointF(
                        rect.left()
                        + (moment - start).total_seconds() / 86400 / span * rect.width(),
                        y_of(retention),
                    )
                    if previous is not None:
                        painter.drawLine(previous, current)
                    previous = current
                if actual_end >= end:
                    continue
                x = rect.left() + (actual_end - start).total_seconds() / 86400 / span * rect.width()
                painter.setBrush(color)
                painter.drawEllipse(QPointF(x, target_y), 3, 3)
                painter.setBrush(Qt.NoBrush)
                expected_labels.append((x, actual_end))
        next_x = None
        if next_review and next_review < end:
            next_point = max(next_review, start)
            next_x = (
                rect.left() + (next_point - start).total_seconds() / 86400 / span * rect.width()
            )
            expected_labels.append((next_x, next_review))
        if expected_labels:
            label_font = painter.font()
            label_font.setPointSize(7)
            painter.setFont(label_font)
            painter.setPen(QPen(self.palette().text().color(), 1))
            expected_labels.sort(key=lambda item: item[0])
            row_pattern = (0, 1, 1, 0, 0, 1)
            for index, (x, moment) in enumerate(expected_labels):
                text = moment.strftime("%d.%m %H:%M")
                width = painter.fontMetrics().horizontalAdvance(text)
                left = min(max(x - width / 2, rect.left()), rect.right() - width)
                row = row_pattern[index % len(row_pattern)]
                painter.drawText(QPointF(left, target_y + 17 + row * 15), text)
            painter.setFont(original_font)
        last_start = self._moment(events[-1].reviewed_at) if events else start
        last_stability = max(
            0.001, events[-1].stability_after if events else self.progress.stability
        )
        elapsed_now = max(0.0, (now - last_start).total_seconds() / 86400)
        retention_now = math.exp(-elapsed_now / last_stability)
        now_x = rect.left() + (now - start).total_seconds() / 86400 / span * rect.width()
        if retention_now >= y_min:
            now_y = y_of(retention_now)
            current_color = QColor(self.palette().highlight().color())
            current_color.setAlpha(220)
            painter.setPen(QPen(current_color, 2))
            painter.setBrush(current_color)
            painter.drawEllipse(QPointF(now_x, now_y), 4, 4)
            painter.setBrush(Qt.NoBrush)
        for moment in points:
            days = (moment - start).total_seconds() / 86400
            x = rect.left() + days / span * rect.width()
            painter.setBrush(curve_color)
            painter.drawEllipse(QPointF(x, target_y), 4, 4)
            painter.setBrush(Qt.NoBrush)
        if next_x is not None:
            painter.setPen(QPen(curve_color, 2))
            painter.setBrush(QColor(self.palette().base().color()))
            painter.drawEllipse(QPointF(next_x, target_y), 5, 5)
            painter.setBrush(Qt.NoBrush)
        painter.end()
