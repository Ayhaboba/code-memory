import json

from ...application.dto import ImportedProblem
from ...application.ports import ProblemRepository


class SQLiteProblemRepository(ProblemRepository):
    def __init__(self, connection):
        self._db = connection

    def save(self, problem):
        row = self._db.execute(
            "SELECT id FROM tasks WHERE platform=? AND external_id=? ORDER BY id LIMIT 1",
            (problem.platform, problem.external_id),
        ).fetchone()
        if row:
            id = row[0]
            self._db.execute(
                "UPDATE tasks SET title=?,url=? WHERE id=?", (problem.title, problem.url, id)
            )
        else:
            id = self._db.execute(
                "INSERT INTO tasks(platform,external_id,title,url) VALUES(?,?,?,?)",
                (problem.platform, problem.external_id, problem.title, problem.url),
            ).lastrowid
        self._db.execute(
            (
                "INSERT INTO problem_details VALUES(?,?,?,?,?,?,?) ON CONFLICT(task_id) DO UPDATE "
                "SET slug=excluded.slug,difficulty=excluded.difficulty,"
                "statement_html=excluded.statement_html,tags=excluded.tags,"
                "examples=excluded.examples,python_template=excluded.python_template"
            ),
            (
                id,
                problem.slug,
                problem.difficulty,
                problem.statement_html,
                json.dumps(problem.tags),
                problem.examples,
                problem.python_template,
            ),
        )
        return id

    def get(self, task_id):
        row = self._db.execute(
            (
                "SELECT t.platform,t.external_id,t.title,t.url,p.* FROM tasks t JOIN "
                "problem_details p ON p.task_id=t.id WHERE t.id=?"
            ),
            (task_id,),
        ).fetchone()
        if not row:
            return None
        return ImportedProblem(
            row["platform"],
            row["external_id"],
            row["slug"],
            row["title"],
            row["url"],
            row["difficulty"],
            row["statement_html"],
            tuple(json.loads(row["tags"])),
            row["examples"],
            row["python_template"],
        )
