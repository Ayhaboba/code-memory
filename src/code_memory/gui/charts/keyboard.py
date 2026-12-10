from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QColor, QPainter
from PySide6.QtWidgets import QWidget


class KeyboardHeatmap(QWidget):
    ROWS = ("1234567890-=", "qwertyuiop[]", "asdfghjkl;'", "zxcvbnm,./", "␣⇥↵")

    def __init__(self):
        super().__init__()
        self.errors = {}
        self.setMinimumHeight(190)

    def set_errors(self, errors):
        self.errors = dict(errors)
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        maximum = max(self.errors.values(), default=1)
        size = min(44, max(20, (self.width() - 40) / 13))
        for row, keys in enumerate(self.ROWS):
            for col, key in enumerate(keys):
                rect = QRectF(15 + (col + row * 0.25) * size, 8 + row * 34, size - 4, 30)
                value = self.errors.get(key, 0) + self.errors.get(key.upper(), 0)
                color = QColor("#dd2222")
                color.setAlpha(int(25 + 180 * min(1, value / max(1, maximum))))
                painter.fillRect(rect, color)
                painter.setPen(self.palette().text().color())
                painter.drawRect(rect)
                painter.drawText(rect, Qt.AlignCenter, key)
        painter.end()
