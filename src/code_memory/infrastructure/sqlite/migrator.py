import contextlib
import json
import sqlite3
from pathlib import Path

from .rows import moment
from .schema_steps import SchemaStepsMixin


class SchemaMigrator(SchemaStepsMixin):
    VERSION = 5

    def __init__(self, connection: sqlite3.Connection, path: Path):
        self.connection, self.path = connection, path

    def migrate(self):
        db = self.connection
        tables = {row[0] for row in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        if "course_meta" in tables:
            self._repetition_schema()
            self._problem_schema()
            return
        if tables and self.path.is_file():
            backup_path = self.path.with_name(self.path.name + ".before-oop.bak")
            if not backup_path.exists():
                backup = sqlite3.connect(backup_path)
                try:
                    db.backup(backup)
                finally:
                    backup.close()
        db.commit()
        db.execute("BEGIN IMMEDIATE")
        try:
            if "review_states" in tables:
                columns = {row[1] for row in db.execute("PRAGMA table_info(review_states)")}
                if "owner_type" not in columns:
                    db.execute("ALTER TABLE review_states RENAME TO legacy_review_states")
            statements = (
                "CREATE TABLE course_meta(version INTEGER NOT NULL)",
                "CREATE TABLE IF NOT EXISTS settings(key TEXT PRIMARY KEY, value TEXT NOT NULL)",
                (
                    "CREATE TABLE IF NOT EXISTS snippets(id INTEGER PRIMARY KEY AUTOINCREMENT, "
                    "name TEXT NOT NULL, language TEXT NOT NULL, code TEXT NOT NULL, created_at "
                    "TEXT NOT NULL)"
                ),
                (
                    "CREATE TABLE students(id INTEGER PRIMARY KEY, name TEXT NOT NULL, timezone "
                    "TEXT NOT NULL, goal INTEGER NOT NULL, fail_mode TEXT NOT NULL, strikes "
                    "INTEGER NOT NULL, accuracy REAL NOT NULL)"
                ),
                (
                    "CREATE TABLE tasks(id INTEGER PRIMARY KEY AUTOINCREMENT, platform TEXT NOT "
                    "NULL, external_id TEXT NOT NULL, title TEXT NOT NULL, url TEXT NOT NULL, "
                    "rating INTEGER)"
                ),
                (
                    "CREATE TABLE solutions(id INTEGER PRIMARY KEY AUTOINCREMENT, task_id INTEGER "
                    "NOT NULL REFERENCES tasks(id) ON DELETE CASCADE, text TEXT NOT NULL, language "
                    "TEXT NOT NULL)"
                ),
                (
                    "CREATE TABLE solution_snippets(solution_id INTEGER NOT NULL REFERENCES "
                    "solutions(id) ON DELETE CASCADE, snippet_id INTEGER NOT NULL REFERENCES "
                    "snippets(id) ON DELETE CASCADE, PRIMARY KEY(solution_id,snippet_id))"
                ),
                (
                    "CREATE TABLE snippet_tags(snippet_id INTEGER NOT NULL REFERENCES snippets(id) "
                    "ON DELETE CASCADE, tag TEXT NOT NULL, PRIMARY KEY(snippet_id,tag))"
                ),
                (
                    "CREATE TABLE snippet_progress(snippet_id INTEGER PRIMARY KEY REFERENCES "
                    "snippets(id) ON DELETE CASCADE, stage INTEGER NOT NULL CHECK(stage BETWEEN 0 "
                    "AND 6), attempt INTEGER NOT NULL CHECK(attempt BETWEEN 0 AND 2), fails "
                    "INTEGER NOT NULL CHECK(fails BETWEEN 0 AND 2), gate_pending INTEGER NOT NULL, "
                    "gate_fails INTEGER NOT NULL CHECK(gate_fails BETWEEN 0 AND 1), mastered "
                    "INTEGER NOT NULL, started INTEGER NOT NULL)"
                ),
                (
                    "CREATE TABLE review_states(owner_type TEXT NOT NULL "
                    "CHECK(owner_type='snippet'), owner_id INTEGER NOT NULL REFERENCES "
                    "snippets(id) ON DELETE CASCADE, ease REAL NOT NULL, interval REAL NOT NULL, "
                    "reps INTEGER NOT NULL, lapses INTEGER NOT NULL, due_at TEXT, last_review TEXT,"
                    " PRIMARY KEY(owner_type,owner_id))"
                ),
                (
                    "CREATE TABLE deck_cards(snippet_id INTEGER PRIMARY KEY REFERENCES "
                    "snippets(id) ON DELETE CASCADE, phase TEXT NOT NULL, streak INTEGER NOT NULL, "
                    "days INTEGER NOT NULL, last_day TEXT)"
                ),
                (
                    "CREATE TABLE training_history(id INTEGER PRIMARY KEY AUTOINCREMENT, "
                    "snippet_id INTEGER NOT NULL REFERENCES snippets(id) ON DELETE CASCADE, mode "
                    "TEXT NOT NULL, stage INTEGER NOT NULL, passed INTEGER NOT NULL, aborted "
                    "INTEGER NOT NULL, wpm REAL NOT NULL, cpm REAL NOT NULL, accuracy REAL NOT "
                    "NULL, duration_ms INTEGER NOT NULL, strikes INTEGER NOT NULL, errors TEXT NOT "
                    "NULL, completed_at TEXT NOT NULL)"
                ),
                "CREATE INDEX idx_training_history_time ON training_history(completed_at)",
            )
            for statement in statements:
                db.execute(statement)
            rule = {}
            row = db.execute("SELECT value FROM settings WHERE key='fail_rule'").fetchone()
            if row:
                with contextlib.suppress(ValueError, TypeError):
                    rule = json.loads(row[0])
            db.execute(
                "INSERT INTO students VALUES(1, 'Студент', 'UTC', 25, ?, ?, ?)",
                (rule.get("mode", "strikes"), rule.get("strikes", 3), rule.get("accuracy", 98)),
            )
            for snippet in db.execute("SELECT id FROM snippets").fetchall():
                id = snippet[0]
                legacy = (
                    db.execute(
                        "SELECT * FROM legacy_review_states WHERE snippet_id=?", (id,)
                    ).fetchone()
                    if "review_states" in tables
                    else None
                )
                if legacy:
                    values = dict(legacy)
                    db.execute(
                        "INSERT INTO snippet_progress VALUES(?,?,?,?,?,?,?,?)",
                        (
                            id,
                            values["stage"],
                            min(2, values["attempt"]),
                            min(2, values["fails"]),
                            values["gate_pending"],
                            min(1, values["gate_fails"]),
                            values["mastered"],
                            int(
                                bool(
                                    values["stage"]
                                    or values["attempt"]
                                    or values["fails"]
                                    or values["mastered"]
                                )
                            ),
                        ),
                    )
                    card_time, snippet_time = (
                        moment(values.get("card_last_review")),
                        moment(values.get("last_review")),
                    )
                    card_newer = card_time is not None and (
                        snippet_time is None or card_time > snippet_time
                    )
                    prefix = "card_" if card_newer else ""
                    db.execute(
                        "INSERT INTO review_states VALUES('snippet',?,?,?,?,?,?,?)",
                        (
                            id,
                            values[prefix + "ease"],
                            values[prefix + "interval_days"],
                            values[prefix + "reps"],
                            values[prefix + "lapses"],
                            values.get(prefix + "due_at"),
                            values.get(prefix + "last_review"),
                        ),
                    )
                    if values.get("card_phase"):
                        db.execute(
                            "INSERT INTO deck_cards VALUES(?,?,?,?,?)",
                            (
                                id,
                                values["card_phase"],
                                values["card_streak"],
                                values.get("card_days", 0),
                                values.get("card_last_day"),
                            ),
                        )
                else:
                    db.execute("INSERT INTO snippet_progress VALUES(?,0,0,0,0,0,0,0)", (id,))
                    db.execute(
                        "INSERT INTO review_states VALUES('snippet',?,2.5,0,0,0,NULL,NULL)", (id,)
                    )
            if "sessions" in tables:
                db.execute(
                    "INSERT INTO training_history(snippet_id,mode,stage,passed,aborted,wpm,cpm,"
                    "accuracy,duration_ms,strikes,errors,completed_at) SELECT snippet_id,"
                    "'legacy',stage,CASE WHEN aborted=0 AND accuracy>=97 THEN 1 ELSE 0 END,"
                    "aborted,wpm,cpm,accuracy,duration_ms,strikes,errors_json,completed_at "
                    "FROM sessions"
                )
            if "recalls" in tables:
                db.execute(
                    "INSERT INTO training_history(snippet_id,mode,stage,passed,aborted,wpm,cpm,"
                    "accuracy,duration_ms,strikes,errors,completed_at) SELECT snippet_id,"
                    "'gate',stage,passed,0,0,0,accuracy,duration_ms,0,'{}',created_at FROM "
                    "recalls"
                )
            if "card_reviews" in tables:
                db.execute(
                    "INSERT INTO training_history(snippet_id,mode,stage,passed,aborted,wpm,cpm,"
                    "accuracy,duration_ms,strikes,errors,completed_at) SELECT snippet_id,"
                    "'card_'||phase,6,correct,0,0,0,accuracy,duration_ms,0,'{}',created_at "
                    "FROM card_reviews"
                )
            if "review_states" in tables:
                db.execute("DROP TABLE IF EXISTS legacy_review_states")
            db.execute("INSERT INTO course_meta VALUES(?)", (self.VERSION - 1,))
            db.commit()
            self._repetition_schema()
            self._problem_schema()
        except BaseException:
            db.rollback()
            raise
