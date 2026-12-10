import json

from ...application.dto import HistoryRecord
from ...application.ports import (
    LearningRepository,
)
from ...domain.remediation import ErrorHotspot, ErrorMemory


class SQLiteLearningRepository(LearningRepository):
    def __init__(self, connection):
        self.db = connection

    def error_memory(self, snippet_id):
        return ErrorMemory(
            ErrorHotspot(row[0], row[1], row[2])
            for row in self.db.execute(
                "SELECT line,column_index,attempts FROM error_hotspots WHERE snippet_id=?",
                (snippet_id,),
            )
        )

    def save_error_memory(self, snippet_id, memory):
        self.db.execute("DELETE FROM error_hotspots WHERE snippet_id=?", (snippet_id,))
        self.db.executemany(
            "INSERT INTO error_hotspots VALUES(?,?,?,?)",
            [(snippet_id, spot.line, spot.column, spot.attempts) for spot in memory.hotspots],
        )

    def save_progress(self, snippet):
        p = snippet.progress
        self.db.execute(
            (
                "UPDATE snippet_progress SET stage=?,attempt=?,fails=?,mastered=?,started=?,"
                "ever_mastered=? WHERE snippet_id=?"
            ),
            (p.stage, p.attempt, p.fails, p.mastered, p.started, p.ever_mastered, snippet.id),
        )

    def record(self, record):
        self.db.execute(
            (
                "INSERT INTO training_history(snippet_id,mode,stage,passed,aborted,wpm,cpm,"
                "accuracy,duration_ms,strikes,errors,completed_at) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)"
            ),
            (
                record.snippet_id,
                record.mode,
                record.stage,
                record.passed,
                record.aborted,
                record.wpm,
                record.cpm,
                record.accuracy,
                record.duration_ms,
                record.strikes,
                json.dumps(record.errors),
                record.completed_at,
            ),
        )

    def history(self):
        return [
            HistoryRecord(
                row["snippet_id"],
                row["mode"],
                row["stage"],
                bool(row["passed"]),
                bool(row["aborted"]),
                row["wpm"],
                row["cpm"],
                row["accuracy"],
                row["duration_ms"],
                row["strikes"],
                json.loads(row["errors"]),
                row["completed_at"],
            )
            for row in self.db.execute("SELECT * FROM training_history ORDER BY id")
        ]
