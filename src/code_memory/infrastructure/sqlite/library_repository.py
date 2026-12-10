from ...application.ports import (
    LibraryRepository,
)
from ...domain.entities import (
    Snippet,
    SnippetProgress,
    Solution,
    Task,
)
from ...domain.values import MAX_STAGE
from .rows import moment, stamp


class SQLiteLibraryRepository(LibraryRepository):
    def __init__(self, connection):
        self.db = connection

    def snippets(self):
        return [
            self.snippet(row[0]) for row in self.db.execute("SELECT id FROM snippets ORDER BY id")
        ]

    def snippet(self, id):
        row = self.db.execute("SELECT * FROM snippets WHERE id=?", (id,)).fetchone()
        if row is None:
            raise LookupError("Сниппет не найден")
        p = self.db.execute("SELECT * FROM snippet_progress WHERE snippet_id=?", (id,)).fetchone()
        columns = p.keys()
        ever = p["ever_mastered"] if "ever_mastered" in columns else p["mastered"]
        progress = SnippetProgress(
            min(p["stage"], MAX_STAGE),
            p["attempt"],
            p["fails"],
            bool(p["mastered"]),
            bool(p["started"]),
            bool(ever),
        )
        tags = tuple(
            r[0]
            for r in self.db.execute(
                "SELECT tag FROM snippet_tags WHERE snippet_id=? ORDER BY tag", (id,)
            )
        )
        return Snippet(id, row["code"], row["language"], tags, row["name"], progress)

    def tasks(self):
        tasks = []
        for row in self.db.execute("SELECT * FROM tasks ORDER BY id"):
            task = Task(
                row["id"],
                row["platform"],
                row["external_id"],
                row["title"],
                row["url"],
                row["rating"],
                row["solve_limit_minutes"],
                moment(row["timer_started_at"]),
                row["timer_elapsed_seconds"],
                row["timer_status"],
                row["attempts"],
            )
            for sol in self.db.execute(
                "SELECT * FROM solutions WHERE task_id=? ORDER BY id", (task.id,)
            ):
                solution = Solution(
                    sol["id"],
                    task.id,
                    sol["text"],
                    sol["language"],
                    sol["name"],
                    sol["notes"],
                    bool(sol["solved"]),
                    bool(sol["analyzed"]),
                )
                for link in self.db.execute(
                    "SELECT snippet_id FROM solution_snippets WHERE solution_id=?", (solution.id,)
                ):
                    solution.attach_snippet(self.snippet(link[0]))
                task.add_solution(solution)
            tasks.append(task)
        return tasks

    def save_task(self, task):
        started = stamp(task.timer_started_at)
        if task.id:
            self.db.execute(
                (
                    "UPDATE tasks SET platform=?,external_id=?,title=?,url=?,rating=?,"
                    "solve_limit_minutes=?,timer_started_at=?,timer_elapsed_seconds=?,"
                    "timer_status=?,attempts=? WHERE id=?"
                ),
                (
                    task.platform,
                    task.external_id,
                    task.title,
                    task.url,
                    task.rating,
                    task.solve_limit_minutes,
                    started,
                    task.timer_elapsed_seconds,
                    task.timer_status,
                    task.attempts,
                    task.id,
                ),
            )
        else:
            task.id = self.db.execute(
                (
                    "INSERT INTO tasks(platform,external_id,title,url,rating,solve_limit_minutes,"
                    "timer_started_at,timer_elapsed_seconds,timer_status,attempts) VALUES(?,?,?,?,"
                    "?,?,?,?,?,?)"
                ),
                (
                    task.platform,
                    task.external_id,
                    task.title,
                    task.url,
                    task.rating,
                    task.solve_limit_minutes,
                    started,
                    task.timer_elapsed_seconds,
                    task.timer_status,
                    task.attempts,
                ),
            ).lastrowid
        return task.id

    def save_solution(self, solution):
        if solution.id:
            self.db.execute(
                (
                    "UPDATE solutions SET task_id=?,text=?,language=?,name=?,notes=?,solved=?,"
                    "analyzed=? WHERE id=?"
                ),
                (
                    solution.task_id,
                    solution.text,
                    solution.language,
                    solution.name,
                    solution.notes,
                    solution.solved,
                    solution.analyzed,
                    solution.id,
                ),
            )
        else:
            solution.id = self.db.execute(
                (
                    "INSERT INTO solutions(task_id,text,language,name,notes,solved,analyzed) "
                    "VALUES(?,?,?,?,?,?,?)"
                ),
                (
                    solution.task_id,
                    solution.text,
                    solution.language,
                    solution.name,
                    solution.notes,
                    solution.solved,
                    solution.analyzed,
                ),
            ).lastrowid
        return solution.id

    def save_snippet(self, snippet):
        if snippet.id:
            self.db.execute(
                "UPDATE snippets SET name=?,code=?,language=? WHERE id=?",
                (snippet.name, snippet.code, snippet.language, snippet.id),
            )
        else:
            snippet.id = self.db.execute(
                (
                    "INSERT INTO snippets(name,code,language,created_at) VALUES(?,?,?,"
                    "strftime('%Y-%m-%dT%H:%M:%SZ','now'))"
                ),
                (snippet.name, snippet.code, snippet.language),
            ).lastrowid
            self.db.execute(
                (
                    "INSERT INTO snippet_progress(snippet_id,stage,attempt,fails,gate_pending,"
                    "gate_fails,mastered,started,ever_mastered) VALUES(?,0,0,0,0,0,0,0,0)"
                ),
                (snippet.id,),
            )
        self.db.execute("DELETE FROM snippet_tags WHERE snippet_id=?", (snippet.id,))
        self.db.executemany(
            "INSERT INTO snippet_tags VALUES(?,?)", [(snippet.id, tag) for tag in set(snippet.tags)]
        )
        return snippet.id

    def attach(self, solution_id, snippet_id):
        self.db.execute(
            "INSERT OR IGNORE INTO solution_snippets VALUES(?,?)", (solution_id, snippet_id)
        )

    def detach(self, solution_id, snippet_id):
        self.db.execute(
            "DELETE FROM solution_snippets WHERE solution_id=? AND snippet_id=?",
            (solution_id, snippet_id),
        )

    def delete(self, entity, id):
        table = {"task": "tasks", "solution": "solutions", "snippet": "snippets"}[entity]
        self.db.execute(f"DELETE FROM {table} WHERE id=?", (id,))
