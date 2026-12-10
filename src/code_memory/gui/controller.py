from PySide6.QtCore import QObject, Signal

from ..application.dto import CompleteRep
from ..application.library import LibraryService
from ..application.repetition import RepetitionService
from ..application.settings import SettingsService
from ..application.stats import StatsService
from ..application.training import TrainService
from ..domain.repetition import RepetitionGrade


class ApplicationController(QObject):
    train_changed = Signal(object)
    result_ready = Signal(object)
    repetition_rated = Signal(object)
    failed = Signal(str)

    def __init__(
        self,
        library: LibraryService,
        train: TrainService,
        repetition: RepetitionService,
        stats: StatsService,
        settings: SettingsService,
    ):
        super().__init__()
        self.library, self.train = library, train
        self.repetition, self.stats, self.settings = repetition, stats, settings
        self.current = None
        self.repetition_attempt = None

    def start(self, snippet_id):
        try:
            if self.current:
                self.train.discard(self.current.session_id)
            self.current = None
            self.repetition_attempt = None
            self.current = self.train.start(snippet_id)
            self.train_changed.emit(self.current)
        except (ValueError, LookupError) as error:
            self.failed.emit(str(error))

    def start_repetition(self, snippet_id):
        try:
            if self.current:
                self.train.discard(self.current.session_id)
            self.repetition_attempt = None
            self.current = self.repetition.start_typing(snippet_id)
            self.train_changed.emit(self.current)
        except (ValueError, LookupError) as error:
            self.failed.emit(str(error))

    def press(self, key):
        if self.current is None or self.current.finished:
            return
        try:
            self.current = self.train.press_key(self.current.session_id, key)
            self.train_changed.emit(self.current)
            if self.current.finished:
                self.complete()
        except (ValueError, LookupError) as error:
            self.failed.emit(str(error))

    def tick(self):
        if self.current and not self.current.finished:
            self.current = self.train.get_view(self.current.session_id)
            self.train_changed.emit(self.current)

    def complete(self, abort=False):
        if self.current is None:
            return
        if self.current.mode == "repetition":
            if abort:
                self.cancel()
            else:
                self.finish_repetition()
            return
        try:
            command = CompleteRep(self.current.session_id, abort)
            result = self.train.complete(command)
            self.current = self.train.get_view(self.current.session_id)
            self.train_changed.emit(self.current)
            self.result_ready.emit(result)
        except (ValueError, LookupError) as error:
            self.failed.emit(str(error))

    def cancel(self):
        if self.current is not None:
            self.train.discard(self.current.session_id)
            self.current = None
        self.repetition_attempt = None

    def finish_repetition(self):
        if self.current is None or self.current.mode != "repetition":
            return
        if self.repetition_attempt is not None:
            return
        try:
            self.repetition_attempt = self.train.complete_repetition(
                CompleteRep(self.current.session_id)
            )
            self.current = self.train.get_view(self.current.session_id)
            self.train_changed.emit(self.current)
        except (ValueError, LookupError) as error:
            self.failed.emit(str(error))

    def rate(self, grade):
        if self.current is None or self.current.mode != "repetition":
            return
        try:
            if self.repetition_attempt is None:
                self.finish_repetition()
            attempt = self.repetition_attempt
            if attempt is None:
                return
            result = self.repetition.rate(
                attempt.snippet_id, RepetitionGrade(grade), attempt.typed_code
            )
            self.repetition.record_open_time(attempt.snippet_id, attempt.seconds)
            self.train.discard(self.current.session_id)
            self.current = None
            self.repetition_attempt = None
            self.repetition_rated.emit(result)
        except (ValueError, LookupError) as error:
            self.failed.emit(str(error))
