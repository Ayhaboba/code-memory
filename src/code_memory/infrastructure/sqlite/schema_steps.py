import sqlite3
from datetime import UTC, datetime


class SchemaStepsMixin:
    def _columns(self, table):
        return {row[1] for row in self.connection.execute(f"PRAGMA table_info({table})")}

    def _repetition_schema(self):
        db = self.connection
        tables = {row[0] for row in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        version = 0
        if "course_meta" in tables:
            row = db.execute("SELECT version FROM course_meta").fetchone()
            version = row[0] if row else 0
        migrate = version < 5
        if migrate:
            backup_path = self.path.with_name(self.path.name + ".before-repetition.bak")
            if self.path.is_file() and not backup_path.exists():
                backup = sqlite3.connect(backup_path)
                try:
                    db.backup(backup)
                finally:
                    backup.close()
        now = datetime.now(UTC).isoformat()
        with db:
            if "snippet_progress" in tables and "ever_mastered" not in self._columns(
                "snippet_progress"
            ):
                db.execute(
                    "ALTER TABLE snippet_progress ADD COLUMN ever_mastered INTEGER NOT NULL "
                    "DEFAULT 0"
                )
                db.execute("UPDATE snippet_progress SET ever_mastered=mastered")
            if "tasks" in tables:
                columns = self._columns("tasks")
                for name, definition in (
                    ("solve_limit_minutes", "INTEGER NOT NULL DEFAULT 30"),
                    ("timer_started_at", "TEXT"),
                    ("timer_elapsed_seconds", "INTEGER NOT NULL DEFAULT 0"),
                    ("timer_status", "TEXT NOT NULL DEFAULT 'not_started'"),
                    ("attempts", "INTEGER NOT NULL DEFAULT 0"),
                ):
                    if name not in columns:
                        db.execute(f"ALTER TABLE tasks ADD COLUMN {name} {definition}")
            if "solutions" in tables:
                columns = self._columns("solutions")
                for name, definition in (
                    ("name", "TEXT NOT NULL DEFAULT ''"),
                    ("notes", "TEXT NOT NULL DEFAULT ''"),
                    ("solved", "INTEGER NOT NULL DEFAULT 0"),
                    ("analyzed", "INTEGER NOT NULL DEFAULT 0"),
                ):
                    if name not in columns:
                        db.execute(f"ALTER TABLE solutions ADD COLUMN {name} {definition}")
            db.execute(
                "CREATE TABLE IF NOT EXISTS repetition_cards(snippet_id INTEGER PRIMARY KEY "
                "REFERENCES snippets(id) ON DELETE CASCADE, stability REAL NOT NULL, "
                "target_retention REAL NOT NULL, status TEXT NOT NULL, repetition_no INTEGER "
                "NOT NULL, lapses INTEGER NOT NULL, last_review_at TEXT, next_review_at TEXT, "
                "created_at TEXT NOT NULL)"
            )
            db.execute(
                "CREATE TABLE IF NOT EXISTS repetition_events(id INTEGER PRIMARY KEY "
                "AUTOINCREMENT, snippet_id INTEGER NOT NULL REFERENCES snippets(id) ON DELETE "
                "CASCADE, reviewed_at TEXT NOT NULL, grade TEXT NOT NULL, stability_before "
                "REAL NOT NULL, stability_after REAL NOT NULL, interval_days REAL NOT NULL, "
                "target_retention REAL NOT NULL, repetition_no INTEGER NOT NULL, lapses "
                "INTEGER NOT NULL, typed_code TEXT NOT NULL DEFAULT '')"
            )
            db.execute(
                "CREATE INDEX IF NOT EXISTS idx_repetition_events_snippet ON "
                "repetition_events(snippet_id, id)"
            )
            db.execute(
                "CREATE TABLE IF NOT EXISTS snippet_time(snippet_id INTEGER PRIMARY KEY "
                "REFERENCES snippets(id) ON DELETE CASCADE, total_seconds INTEGER NOT NULL "
                "DEFAULT 0, last_opened_at TEXT)"
            )
            if migrate and "deck_cards" in tables:
                db.execute(
                    (
                        "INSERT OR IGNORE INTO repetition_cards(snippet_id,stability,"
                        "target_retention,status,repetition_no,lapses,last_review_at,"
                        "next_review_at,created_at) SELECT snippet_id,0.5,0.7,'new',0,0,NULL,?,? "
                        "FROM deck_cards"
                    ),
                    (now, now),
                )
            if migrate and "snippet_progress" in tables:
                db.execute(
                    (
                        "INSERT OR IGNORE INTO repetition_cards(snippet_id,stability,"
                        "target_retention,status,repetition_no,lapses,last_review_at,"
                        "next_review_at,created_at) SELECT snippet_id,0.5,0.7,'new',0,0,NULL,?,? "
                        "FROM snippet_progress WHERE mastered=1 OR ever_mastered=1"
                    ),
                    (now, now),
                )
                db.execute(
                    "UPDATE snippet_progress SET stage=0,attempt=0,fails=0,mastered=0,"
                    "started=0 WHERE mastered=1"
                )
            db.execute("DROP TABLE IF EXISTS deck_cards")
            db.execute("DROP TABLE IF EXISTS review_states")
            db.execute("DROP TABLE IF EXISTS legacy_review_states")
            if migrate and "course_meta" in tables:
                db.execute("UPDATE course_meta SET version=?", (self.VERSION,))

    def _problem_schema(self):
        with self.connection:
            self.connection.execute(
                "CREATE TABLE IF NOT EXISTS error_hotspots(snippet_id INTEGER NOT NULL "
                "REFERENCES snippets(id) ON DELETE CASCADE,line INTEGER NOT NULL,column_index "
                "INTEGER NOT NULL,attempts INTEGER NOT NULL,PRIMARY KEY(snippet_id,line,"
                "column_index))"
            )
            self.connection.execute(
                "CREATE TABLE IF NOT EXISTS problem_details(task_id INTEGER PRIMARY KEY "
                "REFERENCES tasks(id) ON DELETE CASCADE,slug TEXT NOT NULL,difficulty TEXT NOT "
                "NULL,statement_html TEXT NOT NULL,tags TEXT NOT NULL,examples TEXT NOT NULL,"
                "python_template TEXT NOT NULL)"
            )
            self.connection.execute("UPDATE course_meta SET version=?", (self.VERSION,))
