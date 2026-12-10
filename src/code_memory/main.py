import argparse
import os
import sqlite3
import sys
from pathlib import Path

from PySide6.QtWidgets import QApplication

from .application.importing import IdeaImportService, TaskImportService
from .application.library import LibraryService
from .application.repetition import RepetitionService
from .application.settings import SettingsService
from .application.stats import StatsService
from .application.training import TrainService
from .domain.comparison import CodeComparator
from .domain.repetition import RepetitionScheduler
from .gui.window import MainWindow
from .infrastructure.adapters import CodeLexer, SystemClock
from .infrastructure.leetcode import LeetCodeProvider
from .infrastructure.sqlite.learning_repository import SQLiteLearningRepository
from .infrastructure.sqlite.library_repository import SQLiteLibraryRepository
from .infrastructure.sqlite.migrator import SchemaMigrator
from .infrastructure.sqlite.problems import SQLiteProblemRepository
from .infrastructure.sqlite.profile_repository import SQLiteProfileRepository
from .infrastructure.sqlite.repetition_repository import SQLiteRepetitionRepository
from .infrastructure.sqlite.unit_of_work import SQLiteUnitOfWork


def main():
    parser = argparse.ArgumentParser(prog="code-memory")
    root = Path(__file__).resolve().parents[2]
    source = root / "data" / "code_memory.db"
    default = (
        source if source.is_file() else Path.home() / ".local/share/code-memory/code_memory.db"
    )
    parser.add_argument(
        "--database",
        type=Path,
        default=Path(os.environ.get("CODE_MEMORY_DB", str(default))),
    )
    parser.add_argument(
        "--lexer",
        choices=("pygments", "builtin"),
        default=os.environ.get("CODE_MEMORY_LEXER", "pygments"),
        help="pygments — новый лексер, builtin — старый ручной (для сравнения)",
    )
    arguments = parser.parse_args()
    arguments.database.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(arguments.database)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys=ON")
    connection.execute("PRAGMA journal_mode=WAL")
    connection.execute("PRAGMA busy_timeout=5000")
    try:
        SchemaMigrator(connection, arguments.database).migrate()
        library_repo = SQLiteLibraryRepository(connection)
        learning_repo = SQLiteLearningRepository(connection)
        repetition_repo = SQLiteRepetitionRepository(connection)
        profile_repo = SQLiteProfileRepository(connection)
        uow = SQLiteUnitOfWork(connection)
        clock, lexer = SystemClock(), CodeLexer()
        comparator, scheduler = CodeComparator(), RepetitionScheduler()
        library = LibraryService(
            library_repo, learning_repo, uow, repetition_repo, profile_repo, scheduler, clock
        )
        train = TrainService(
            library_repo,
            learning_repo,
            profile_repo,
            repetition_repo,
            scheduler,
            comparator,
            lexer,
            clock,
            uow,
        )
        repetition = RepetitionService(
            library_repo, repetition_repo, train, profile_repo, scheduler, clock, uow
        )
        stats = StatsService(library_repo, learning_repo, profile_repo, clock)
        settings = SettingsService(profile_repo, uow)
        idea_import = IdeaImportService(library, library_repo)
        importer = TaskImportService(LeetCodeProvider(), SQLiteProblemRepository(connection), uow)
        app = QApplication(sys.argv[:1])
        app.setApplicationName("CODE MEMORY")
        window = MainWindow(library, train, repetition, stats, settings, importer, idea_import)
        window.show()
        return app.exec()
    finally:
        connection.close()
