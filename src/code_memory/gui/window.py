from PySide6.QtCore import QTimer
from PySide6.QtWidgets import (
    QComboBox,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from ..application.library import LibraryService
from ..application.repetition import RepetitionService
from ..application.settings import SettingsService
from ..application.stats import StatsService
from ..application.training import TrainService
from .controller import ApplicationController
from .ideas import IdeaImportScreen
from .library import LibraryScreen
from .progress import RepetitionProgressScreen
from .repetition import RepetitionScreen
from .settings import SettingsScreen
from .stats import StatsScreen
from .theme import THEMES, ThemeManager
from .train import TrainScreen


class MainWindow(QMainWindow):
    def __init__(
        self,
        library: LibraryService,
        train: TrainService,
        repetition: RepetitionService,
        stats: StatsService,
        settings: SettingsService,
        importer=None,
        ideas=None,
    ):
        super().__init__()
        self.setWindowTitle("CODE MEMORY · OOP")
        self.resize(1280, 860)
        self.controller = ApplicationController(library, train, repetition, stats, settings)
        self.controller.failed.connect(lambda message: QMessageBox.warning(self, "Ошибка", message))
        self.library_service = library
        self.themes = ThemeManager(settings, self)
        self.stack = QStackedWidget()
        self.library = LibraryScreen(library, importer, repetition)
        self.train = TrainScreen(self.controller)
        self.repetition = RepetitionScreen(repetition)
        self.repetition_progress = RepetitionProgressScreen(repetition)
        self.stats, self.settings = StatsScreen(stats), SettingsScreen(settings)
        self.ideas = IdeaImportScreen(ideas) if ideas else None
        self.buttons = {}
        nav = QHBoxLayout()
        self.logo = QLabel("CODE MEMORY")
        self.logo.setObjectName("title")
        nav.addWidget(self.logo)
        nav.addStretch()
        self.sections = [
            ("Библиотека", "Library", self.library),
            ("Повторение", "Repetition", self.repetition),
            ("Прогресс", "Progress", self.repetition_progress),
            ("Статистика", "Stats", self.stats),
            ("Настройки", "Settings", self.settings),
        ]
        if self.ideas:
            self.sections.insert(3, ("Идеи", "Ideas", self.ideas))
        self.sections = tuple(self.sections)
        for ru, _en, screen in self.sections:
            self.stack.addWidget(screen)
            button = QPushButton(ru.upper())
            button.setObjectName("nav")
            button.setCheckable(True)
            button.clicked.connect(lambda checked=False, page=screen: self.show_screen(page))
            self.buttons[screen] = button
            nav.addWidget(button)
        self.stack.addWidget(self.train)
        self.theme_combo = QComboBox()
        for key, theme in THEMES.items():
            self.theme_combo.addItem(theme.name, key)
        self.theme_combo.setCurrentIndex(self.theme_combo.findData(self.themes.key))
        self.theme_combo.currentIndexChanged.connect(
            lambda: self.themes.apply(self.theme_combo.currentData())
        )
        nav.addWidget(self.theme_combo)
        header = QWidget()
        header.setObjectName("navigation")
        header.setLayout(nav)
        body, layout = QWidget(), QVBoxLayout()
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(header)
        layout.addWidget(self.stack)
        body.setLayout(layout)
        self.setCentralWidget(body)
        self.library.start_requested.connect(self.start)
        self.repetition.start_requested.connect(self.start_repetition)
        if self.ideas:
            self.ideas.imported.connect(self.ideas_imported)
        self.train.rating_requested.connect(self.controller.rate)
        self.train.repeat_requested.connect(self.repeat)
        self.train.next_requested.connect(self.next)
        self.controller.repetition_rated.connect(self.repetition_rated)
        self.settings.saved.connect(self.apply_preferences)
        self.themes.changed.connect(self.train.canvas.set_theme)
        self.themes.apply()
        self.timer = QTimer(self)
        self.timer.setInterval(250)
        self.timer.timeout.connect(self.controller.tick)
        self.autosave = QTimer(self)
        self.autosave.setInterval(10000)
        self.autosave.timeout.connect(self.library_service.persist_task_timers)
        self.autosave.start()
        self.apply_preferences()
        self.show_screen(self.library)

    def apply_preferences(self):
        view = self.controller.settings.get_settings()
        self.themes.apply(view.theme)
        self.theme_combo.blockSignals(True)
        self.theme_combo.setCurrentIndex(max(0, self.theme_combo.findData(view.theme)))
        self.theme_combo.blockSignals(False)
        for ru, en, screen in self.sections:
            self.buttons[screen].setText((en if view.language == "en" else ru).upper())

    def ideas_imported(self, count):
        if count:
            self.library.refresh()

    def show_screen(self, screen):
        if (
            self.stack.currentWidget() is self.train
            and self.controller.current
            and not self.controller.current.finished
        ):
            self.controller.cancel()
        self.timer.stop()
        screen.refresh()
        self.stack.setCurrentWidget(screen)
        for page, button in self.buttons.items():
            button.setChecked(page is screen)

    def start(self, id):
        if self.controller.current and not self.controller.current.finished:
            self.controller.cancel()
        self.controller.start(id)
        if self.controller.current:
            self.stack.setCurrentWidget(self.train)
            self.train.canvas.setFocus()
            self.timer.start()

    def repetition_rated(self, result):
        self.show_screen(self.repetition)
        self.repetition.show_result(result)

    def start_repetition(self, id):
        if self.controller.current and not self.controller.current.finished:
            self.controller.cancel()
        self.controller.start_repetition(id)
        if self.controller.current:
            self.stack.setCurrentWidget(self.train)
            self.train.canvas.setFocus()
            self.timer.start()

    def repeat(self):
        view = self.controller.current
        if view and view.mode == "repetition":
            self.show_screen(self.repetition)
        elif view:
            self.start(view.snippet_id)

    def next(self):
        view = self.controller.current
        self.show_screen(self.repetition if view and view.mode == "repetition" else self.library)

    def closeEvent(self, event):
        if self.controller.current and not self.controller.current.finished:
            self.controller.cancel()
        self.timer.stop()
        self.autosave.stop()
        self.library_service.pause_running_timers()
        super().closeEvent(event)
