from ...application.ports import (
    ProfileRepository,
)
from ...domain.entities import (
    Student,
)
from ...domain.fail_rules import AccuracyFailRule, StrikeFailRule


class SQLiteProfileRepository(ProfileRepository):
    def __init__(self, connection):
        self.db = connection

    def student(self):
        row = self.db.execute("SELECT * FROM students WHERE id=1").fetchone()
        rule = (
            AccuracyFailRule(row["accuracy"])
            if row["fail_mode"] == "accuracy"
            else StrikeFailRule(row["strikes"])
        )
        return Student(1, row["name"], row["timezone"], row["goal"], rule)

    def save_student(self, student):
        rule = student.fail_rule
        self.db.execute(
            (
                "UPDATE students SET name=?,timezone=?,goal=?,fail_mode=?,strikes=?,accuracy=? "
                "WHERE id=?"
            ),
            (
                student.name,
                student.timezone,
                student.daily_goal_minutes,
                "accuracy" if isinstance(rule, AccuracyFailRule) else "strikes",
                rule.strike_limit or 3,
                rule.target if isinstance(rule, AccuracyFailRule) else 98,
                student.id,
            ),
        )

    def preference(self, key, default):
        row = self.db.execute("SELECT value FROM settings WHERE key=?", (key,)).fetchone()
        return row[0] if row else default

    def save_preference(self, key, value):
        self.db.execute(
            "INSERT INTO settings VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value",
            (key, str(value)),
        )
