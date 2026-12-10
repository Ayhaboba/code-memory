from datetime import UTC, datetime

from ...application.ports import (
    RepetitionRepository,
)
from ...domain.repetition import RepetitionCard, RepetitionEvent
from .rows import moment, stamp


class SQLiteRepetitionRepository(RepetitionRepository):
    def __init__(self, connection):
        self.db = connection

    def card(self, snippet_id):
        row = self.db.execute(
            "SELECT * FROM repetition_cards WHERE snippet_id=?", (snippet_id,)
        ).fetchone()
        if row is None:
            return None
        return RepetitionCard(
            row["snippet_id"],
            row["stability"],
            row["target_retention"],
            row["status"],
            row["repetition_no"],
            row["lapses"],
            moment(row["last_review_at"]),
            moment(row["next_review_at"]),
            moment(row["created_at"]),
        )

    def save_card(self, card):
        self.db.execute(
            (
                "INSERT INTO repetition_cards(snippet_id,stability,target_retention,status,"
                "repetition_no,lapses,last_review_at,next_review_at,created_at) VALUES(?,?,?,?,?,?,"
                "?,?,?) ON CONFLICT(snippet_id) DO UPDATE SET stability=excluded.stability,"
                "target_retention=excluded.target_retention,status=excluded.status,"
                "repetition_no=excluded.repetition_no,lapses=excluded.lapses,"
                "last_review_at=excluded.last_review_at,next_review_at=excluded.next_review_at"
            ),
            (
                card.snippet_id,
                card.stability,
                card.target_retention,
                card.status,
                card.repetition_no,
                card.lapses,
                stamp(card.last_review_at),
                stamp(card.next_review_at),
                stamp(card.created_at),
            ),
        )

    def cards(self):
        return [
            self.card(row[0])
            for row in self.db.execute(
                "SELECT snippet_id FROM repetition_cards ORDER BY next_review_at, snippet_id"
            )
        ]

    def save_event(self, event):
        self.db.execute(
            (
                "INSERT INTO repetition_events(snippet_id,reviewed_at,grade,stability_before,"
                "stability_after,interval_days,target_retention,repetition_no,lapses,typed_code) "
                "VALUES(?,?,?,?,?,?,?,?,?,?)"
            ),
            (
                event.snippet_id,
                stamp(event.reviewed_at),
                event.grade,
                event.stability_before,
                event.stability_after,
                event.interval_days,
                event.target_retention,
                event.repetition_no,
                event.lapses,
                event.typed_code,
            ),
        )

    def events(self, snippet_id):
        rows = self.db.execute(
            "SELECT * FROM repetition_events WHERE snippet_id=? ORDER BY id", (snippet_id,)
        )
        return [
            RepetitionEvent(
                row["snippet_id"],
                moment(row["reviewed_at"]),
                row["grade"],
                row["stability_before"],
                row["stability_after"],
                row["interval_days"],
                row["target_retention"],
                row["repetition_no"],
                row["lapses"],
                row["typed_code"],
            )
            for row in rows
        ]

    def reset_card(self, snippet_id):
        self.db.execute("DELETE FROM repetition_events WHERE snippet_id=?", (snippet_id,))
        self.db.execute("DELETE FROM repetition_cards WHERE snippet_id=?", (snippet_id,))

    def snippet_time(self, snippet_id):
        row = self.db.execute(
            "SELECT total_seconds FROM snippet_time WHERE snippet_id=?", (snippet_id,)
        ).fetchone()
        return row[0] if row else 0

    def save_snippet_time(self, snippet_id, seconds, opened_at=None):
        if seconds <= 0:
            return
        self.db.execute(
            (
                "INSERT INTO snippet_time(snippet_id,total_seconds,last_opened_at) VALUES(?,?,?) "
                "ON CONFLICT(snippet_id) DO UPDATE SET total_seconds=total_seconds+excluded.total_s"
                "econds,last_opened_at=excluded.last_opened_at"
            ),
            (snippet_id, int(seconds), stamp(opened_at or datetime.now(UTC))),
        )
