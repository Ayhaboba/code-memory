from dataclasses import dataclass

from PySide6.QtCore import QObject, Signal
from PySide6.QtGui import QColor, QFont, QPalette
from PySide6.QtWidgets import QApplication


@dataclass(frozen=True)
class Theme:
    name: str
    background: str
    secondary: str
    tertiary: str
    text: str
    muted: str
    border: str
    success: str
    error: str
    warning: str
    tokens: tuple[str, ...]


THEMES = {
    "light": Theme(
        "Light",
        "#ffffff",
        "#f5f5f5",
        "#e8e8e8",
        "#000000",
        "#555555",
        "#000000",
        "#00aa33",
        "#dd2222",
        "#cc8800",
        ("#a626a4", "#4078f2", "#50a14f", "#986801", "#a0a1a7", "#e45649", "#383a42"),
    ),
    "monokai": Theme(
        "Monokai",
        "#272822",
        "#1e1f1c",
        "#3e3d32",
        "#f8f8f2",
        "#b3b3a6",
        "#75715e",
        "#a6e22e",
        "#f92672",
        "#e6db74",
        ("#f92672", "#a6e22e", "#e6db74", "#ae81ff", "#75715e", "#f92672", "#f8f8f2"),
    ),
    "dracula": Theme(
        "Dracula",
        "#282a36",
        "#21222c",
        "#44475a",
        "#f8f8f2",
        "#bfbfbf",
        "#6272a4",
        "#50fa7b",
        "#ff5555",
        "#f1fa8c",
        ("#ff79c6", "#50fa7b", "#f1fa8c", "#bd93f9", "#6272a4", "#ff79c6", "#f8f8f2"),
    ),
    "onedark": Theme(
        "One Dark",
        "#282c34",
        "#21252b",
        "#3e4451",
        "#abb2bf",
        "#8b929e",
        "#5c6370",
        "#98c379",
        "#e06c75",
        "#e5c07b",
        ("#c678dd", "#e06c75", "#98c379", "#d19a66", "#5c6370", "#56b6c2", "#abb2bf"),
    ),
    "solarized": Theme(
        "Solarized Dark",
        "#002b36",
        "#073642",
        "#094959",
        "#839496",
        "#93a1a1",
        "#586e75",
        "#859900",
        "#dc322f",
        "#b58900",
        ("#859900", "#268bd2", "#2aa198", "#d33682", "#586e75", "#cb4b16", "#839496"),
    ),
    "nord": Theme(
        "Nord",
        "#2e3440",
        "#292e39",
        "#3b4252",
        "#d8dee9",
        "#b0b8c8",
        "#616e88",
        "#a3be8c",
        "#bf616a",
        "#ebcb8b",
        ("#81a1c1", "#88c0d0", "#a3be8c", "#b48ead", "#616e88", "#81a1c1", "#eceff4"),
    ),
    "github": Theme(
        "GitHub Dark",
        "#0d1117",
        "#161b22",
        "#21262d",
        "#c9d1d9",
        "#8b949e",
        "#30363d",
        "#56d364",
        "#f85149",
        "#e3b341",
        ("#ff7b72", "#d2a8ff", "#a5d6ff", "#79c0ff", "#8b949e", "#ff7b72", "#c9d1d9"),
    ),
    "gruvbox": Theme(
        "Gruvbox",
        "#282828",
        "#1d2021",
        "#3c3836",
        "#ebdbb2",
        "#bdae93",
        "#928374",
        "#b8bb26",
        "#fb4934",
        "#fabd2f",
        ("#fb4934", "#b8bb26", "#b8bb26", "#d3869b", "#928374", "#fe8019", "#ebdbb2"),
    ),
    "tokyonight": Theme(
        "Tokyo Night",
        "#1a1b26",
        "#16161e",
        "#24283b",
        "#a9b1d6",
        "#7982a9",
        "#565f89",
        "#9ece6a",
        "#f7768e",
        "#e0af68",
        ("#bb9af7", "#7aa2f7", "#9ece6a", "#ff9e64", "#565f89", "#89ddff", "#a9b1d6"),
    ),
}


def stylesheet(theme):
    return f"""
        QWidget {{
        background: {theme.background};
        color: {theme.text};
        font-family: 'JetBrains Mono', 'DejaVu Sans Mono', monospace;
        font-size: 13px;
    }}
    QLabel#title {{ font-size: 22px; font-weight: 900; }}
    QLabel#subtitle, QLabel#meta, QStatusBar {{ color: {theme.muted}; }}
    QLabel#result[tone="ok"] {{ color: {theme.success}; }}
    QLabel#result[tone="bad"] {{ color: {theme.error}; }}
        QPushButton {{
        border: 2px solid {theme.border};
        border-radius: 0;
        padding: 8px 16px;
        background: {theme.background};
        color: {theme.text};
    }}
        QPushButton:hover, QPushButton:checked, QPushButton#primary {{
        background: {theme.text};
        color: {theme.background};
    }}
    QPushButton#primary:hover {{ background: {theme.background}; color: {theme.text}; }}
        QPushButton:disabled {{
        color: {theme.muted};
        border-color: {theme.tertiary};
        background: {theme.secondary};
    }}
    QPushButton#nav {{ border: 2px solid transparent; padding: 6px 12px; }}
    QPushButton#nav:hover, QPushButton#nav:checked {{ border-color: {theme.border}; }}
    QPushButton#nav:hover:!checked {{ background: {theme.background}; color: {theme.text}; }}
    QWidget#navigation {{ border-bottom: 2px solid {theme.border}; }}
        QLineEdit, QPlainTextEdit, QComboBox, QSpinBox, QDoubleSpinBox {{
        border: 2px solid {theme.border};
        border-radius: 0;
        background: {theme.secondary};
        padding: 8px;
        selection-background-color: {theme.text};
        selection-color: {theme.background};
    }}
    QLineEdit:focus, QPlainTextEdit:focus, QComboBox:focus {{ background: {theme.tertiary}; }}
        QComboBox QAbstractItemView {{
        background: {theme.secondary};
        color: {theme.text};
        selection-background-color: {theme.text};
        selection-color: {theme.background};
    }}
        QTableWidget {{
        border: 2px solid {theme.border};
        background: {theme.background};
        gridline-color: {theme.tertiary};
        selection-background-color: {theme.text};
        selection-color: {theme.background};
    }}
        QHeaderView::section {{
        background: {theme.secondary};
        color: {theme.text};
        border: 0;
        border-bottom: 2px solid {theme.border};
        padding: 10px;
        font-weight: bold;
    }}
    QScrollArea {{ border: 0; }}
    QScrollBar:vertical {{ background: {theme.secondary}; width: 10px; }}
    QScrollBar:horizontal {{ background: {theme.secondary}; height: 10px; }}
        QScrollBar::handle {{
        background: {theme.border};
        min-height: 20px;
        min-width: 20px;
        border-radius: 0;
    }}
    QScrollBar::add-line, QScrollBar::sub-line {{ width: 0; height: 0; }}
    QSplitter::handle {{ background: {theme.border}; height: 2px; }}
        QToolTip {{
        background: {theme.text};
        color: {theme.background};
        border: 1px solid {theme.border};
    }}
    QFrame#resultOverlay {{ border: 2px solid {theme.border}; background: {theme.background}; }}
        QTreeWidget {{
        border: 2px solid {theme.border};
        background: {theme.background};
        selection-background-color: {theme.text};
        selection-color: {theme.background};
    }}
        QMenu {{
        background: {theme.secondary};
        color: {theme.text};
        border: 2px solid {theme.border};
        padding: 4px;
    }}
    QMenu::item {{ padding: 8px 28px 8px 16px; background: transparent; }}
    QMenu::item:selected {{ background: {theme.text}; color: {theme.background}; }}
    QMenu::item:disabled {{ color: {theme.muted}; }}
    QMenu::separator {{ height: 1px; background: {theme.border}; margin: 4px 8px; }}
    """


class ThemeManager(QObject):
    changed = Signal(object)

    def __init__(self, settings_service, parent=None):
        super().__init__(parent)
        self.settings_service = settings_service
        key = settings_service.get_settings().theme
        self.key = key if key in THEMES else "light"

    def apply(self, key=None):
        key = key if key in THEMES else self.key
        self.key = key
        theme = THEMES[key]
        app = QApplication.instance()
        palette = QPalette()
        for role, color in (
            (QPalette.Window, theme.background),
            (QPalette.WindowText, theme.text),
            (QPalette.Base, theme.secondary),
            (QPalette.AlternateBase, theme.tertiary),
            (QPalette.Text, theme.text),
            (QPalette.Button, theme.background),
            (QPalette.ButtonText, theme.text),
            (QPalette.Highlight, theme.text),
            (QPalette.HighlightedText, theme.background),
        ):
            palette.setColor(role, QColor(color))
        app.setPalette(palette)
        app.setFont(QFont("DejaVu Sans Mono", 10))
        app.setStyleSheet(stylesheet(theme))
        self.settings_service.set_theme(key)
        self.changed.emit(theme)
