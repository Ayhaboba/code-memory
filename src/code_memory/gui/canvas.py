from PySide6.QtCore import QRectF, Qt, Signal
from PySide6.QtGui import QColor, QFont, QFontMetricsF, QKeySequence, QPainter, QPen, QShortcut
from PySide6.QtWidgets import QAbstractScrollArea

from ..application.dto import TrainView

TOKEN_KINDS = ("keyword", "identifier", "string", "number", "comment", "operator", "punctuation")
DEFAULT_TOKEN_COLORS = (
    "#a626a4",
    "#4078f2",
    "#50a14f",
    "#986801",
    "#a0a1a7",
    "#e45649",
    "#383a42",
)


class CodeCanvas(QAbstractScrollArea):
    key_requested = Signal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFocusPolicy(Qt.StrongFocus)
        self.setFont(QFont("DejaVu Sans Mono", 12))
        metrics = QFontMetricsF(self.font())
        self._advance, self._height = metrics.horizontalAdvance("M"), metrics.height() + 8
        self._view = None
        self._lines = []
        self._indents = []
        self._background, self._text = "#ffffff", "#000000"
        self._muted, self._success, self._error, self._mask = (
            "#777777",
            "#00aa33",
            "#dd2222",
            "#e8e8e8",
        )
        self._token_colors = dict(zip(TOKEN_KINDS, DEFAULT_TOKEN_COLORS, strict=True))
        self.verticalScrollBar().valueChanged.connect(self.viewport().update)
        self.horizontalScrollBar().valueChanged.connect(self.viewport().update)
        self._font_size = 16
        self._zoom_shortcuts = []
        for sequence, delta in (("Ctrl++", 1), ("Ctrl+=", 1), ("Ctrl+-", -1)):
            shortcut = QShortcut(QKeySequence(sequence), self)
            shortcut.setContext(Qt.WidgetWithChildrenShortcut)
            shortcut.activated.connect(lambda step=delta: self.zoom(step))
            self._zoom_shortcuts.append(shortcut)
        self.zoom(0)

    def zoom(self, delta):
        self._font_size = min(40, max(8, self._font_size + delta))
        self.setStyleSheet(f"font-family: 'DejaVu Sans Mono'; font-size: {self._font_size}pt;")
        self.setFont(QFont("DejaVu Sans Mono", self._font_size))
        metrics = QFontMetricsF(self.font())
        self._advance = metrics.horizontalAdvance("M")
        self._height = metrics.height() + 8
        self._ranges()
        if self._view is not None:
            self.set_view(self._view)
        self.viewport().update()

    def set_theme(self, theme):
        self._background, self._text = theme.background, theme.text
        self._muted, self._success, self._error, self._mask = (
            theme.muted,
            theme.success,
            theme.error,
            theme.tertiary,
        )
        self._token_colors = dict(zip(TOKEN_KINDS, theme.tokens, strict=True))
        self.viewport().update()

    def set_view(self, view: TrainView):
        reset = self._view is None or self._view.session_id != view.session_id
        self._view = view
        self._lines = [[]]
        column, self._cursor_line, self._cursor_column = 0, 0, 0
        for index, char in enumerate(view.characters):
            if index == view.cursor:
                self._cursor_line, self._cursor_column = len(self._lines) - 1, column
            if char.text == "\n":
                self._lines.append([])
                column = 0
            else:
                text = "    " if char.text == "\t" else char.text
                runs = self._lines[-1]
                if runs and runs[-1][1] == char.state and runs[-1][3] == char.kind:
                    previous = runs[-1]
                    runs[-1] = (previous[0] + text, previous[1], previous[2], previous[3])
                else:
                    runs.append((text, char.state, column, char.kind))
                column += len(text)
        if view.cursor >= len(view.characters):
            self._cursor_line, self._cursor_column = len(self._lines) - 1, column
        self._indents = []
        for runs in self._lines:
            text = "".join(run[0] for run in runs)
            self._indents.append(len(text) - len(text.lstrip(" ")))
        self._ranges()
        if reset:
            self.verticalScrollBar().setValue(0)
            self.horizontalScrollBar().setValue(0)
        top = self._cursor_line * self._height
        if top < self.verticalScrollBar().value():
            self.verticalScrollBar().setValue(int(top))
        elif top + self._height > self.verticalScrollBar().value() + self.viewport().height():
            self.verticalScrollBar().setValue(int(top + self._height - self.viewport().height()))
        x = self._cursor_column * self._advance
        if x < self.horizontalScrollBar().value():
            self.horizontalScrollBar().setValue(int(x))
        elif x + self._advance > self.horizontalScrollBar().value() + self.viewport().width() - 70:
            self.horizontalScrollBar().setValue(
                int(x + self._advance - self.viewport().width() + 70)
            )
        self.viewport().update()

    def _ranges(self):
        self.verticalScrollBar().setRange(
            0, max(0, int(len(self._lines) * self._height) - self.viewport().height())
        )
        width = max((sum(len(run[0]) for run in line) for line in self._lines), default=0)
        self.horizontalScrollBar().setRange(
            0, max(0, int(width * self._advance + 80) - self.viewport().width())
        )

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._ranges()

    def paintEvent(self, event):
        painter = QPainter(self.viewport())
        painter.fillRect(self.viewport().rect(), QColor(self._background))
        painter.setFont(self.font())
        first = max(0, int(self.verticalScrollBar().value() // self._height))
        last = min(len(self._lines), first + int(self.viewport().height() / self._height) + 2)
        palette = {
            "correct": self._success,
            "masked_revealed": self._success,
            "wrong": self._error,
            "masked": self._muted,
        }
        for row in range(first, last):
            y = row * self._height - self.verticalScrollBar().value()
            painter.setPen(QColor(self._muted))
            painter.drawText(
                QRectF(0, y, 46, self._height), Qt.AlignRight | Qt.AlignVCenter, str(row + 1)
            )
            painter.save()
            painter.setClipRect(
                QRectF(60, 0, self.viewport().width() - 60, self.viewport().height())
            )
            for text, state, column, kind in self._lines[row]:
                rect = QRectF(
                    64 + column * self._advance - self.horizontalScrollBar().value(),
                    y,
                    len(text) * self._advance,
                    self._height,
                )
                if state in ("wrong", "masked"):
                    color = QColor(self._error if state == "wrong" else self._mask)
                    if state == "wrong":
                        color.setAlpha(45)
                    painter.fillRect(rect, color)
                painter.setPen(QColor(palette.get(state, self._token_colors.get(kind, self._text))))
                painter.drawText(rect, Qt.AlignLeft | Qt.AlignVCenter, text)
            guide_color = QColor(self._muted)
            guide_color.setAlpha(100)
            painter.setPen(QPen(guide_color, 1))
            for column in range(0, self._indents[row], 4):
                x = 64 + column * self._advance - self.horizontalScrollBar().value()
                painter.drawLine(int(x), int(y), int(x), int(y + self._height))
            if self._view and not self._view.finished and row == self._cursor_line:
                x = 64 + self._cursor_column * self._advance - self.horizontalScrollBar().value()
                painter.setPen(QPen(QColor(self._text), 2))
                painter.drawRect(QRectF(x, y + 1, self._advance, self._height - 2))
                painter.fillRect(QRectF(x, y + 2, 2, self._height - 4), QColor(self._text))
            painter.restore()
        painter.end()

    def event(self, event):
        if event.type() == event.Type.KeyPress and event.key() == Qt.Key_Tab:
            self.key_requested.emit("TAB")
            event.accept()
            return True
        return super().event(event)

    def keyPressEvent(self, event):
        if event.modifiers() & (Qt.ControlModifier | Qt.AltModifier | Qt.MetaModifier):
            event.ignore()
            return
        special = {Qt.Key_Backspace: "BACKSPACE", Qt.Key_Return: "ENTER", Qt.Key_Enter: "ENTER"}
        if event.key() in special:
            self.key_requested.emit(special[event.key()])
        elif len(event.text()) == 1 and event.text().isprintable():
            self.key_requested.emit(event.text())
        else:
            event.ignore()
