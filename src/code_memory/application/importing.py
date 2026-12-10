import json
from typing import ClassVar

from ..domain.values import normalize_code
from .dto import IdeaBatch, IdeaDraft, IdeaImportResult
from .library import LibraryService
from .ports import LibraryRepository, ProblemProviderPort, ProblemRepository, UnitOfWork


class TaskImportService:
    def __init__(
        self, provider: ProblemProviderPort, repository: ProblemRepository, uow: UnitOfWork
    ):
        self._provider, self._repository, self._uow = provider, repository, uow

    def preview(self, reference):
        return self._provider.fetch(reference)

    def save(self, problem):
        if problem.platform != "leetcode" or not problem.title or not problem.statement_html:
            raise ValueError("Неполные данные задачи")
        with self._uow:
            return self._repository.save(problem)

    def get_problem(self, task_id):
        return self._repository.get(task_id)


class IdeaImportService:
    """Разбирает JSON экстрактора и создаёт из atomic_ideas обычные сниппеты."""

    _LANGUAGES: ClassVar[dict[str, str]] = {
        "py": "python",
        "python3": "python",
        "js": "javascript",
        "node": "javascript",
        "nodejs": "javascript",
        "ts": "typescript",
        "cs": "csharp",
        "sh": "bash",
        "shell": "bash",
        "golang": "go",
    }

    def __init__(self, library: LibraryService, repository: LibraryRepository):
        self._library = library
        self._repository = repository

    def parse(self, text: str) -> IdeaBatch:
        source = self._strip_fence(text)
        if not source:
            raise ValueError("Вставь JSON с atomic_ideas")
        try:
            data = json.loads(source)
        except json.JSONDecodeError as error:
            raise ValueError(
                f"Некорректный JSON: {error.msg} (строка {error.lineno}, колонка {error.colno})"
            ) from error

        payload, root = self._payload(data)
        summary = root.get("input_summary")
        language = self._language(
            root.get("language") or (summary.get("language") if isinstance(summary, dict) else None)
        )
        ideas, warnings = [], []
        seen = set()
        for index, item in enumerate(payload, 1):
            if not isinstance(item, dict):
                warnings.append(f"#{index}: пропущен — это не объект")
                continue
            code = self._text(item.get("canonical_code") or item.get("code") or item.get("snippet"))
            if not code:
                warnings.append(f"#{index}: пропущен — нет canonical_code")
                continue
            name = self._text(item.get("name") or item.get("title")) or f"Идея {index}"
            normalized = normalize_code(code).strip()
            if normalized in seen:
                warnings.append(f"#{index} «{name}»: дубликат внутри JSON")
                continue
            seen.add(normalized)
            category = self._category(item)
            tags = ("atomic-idea", f"usefulness:{category}") if category else ("atomic-idea",)
            score = item.get("score")
            ideas.append(
                IdeaDraft(
                    name=name,
                    code=code,
                    language=self._language(item.get("language") or language),
                    category=category,
                    tags=tags,
                    mechanism=self._text(item.get("one_sentence_mechanism")),
                    score=float(score) if isinstance(score, (int, float)) else 0.0,
                )
            )
        return IdeaBatch(tuple(ideas), tuple(warnings))

    def create(self, ideas) -> IdeaImportResult:
        existing = {normalize_code(snippet.code).strip() for snippet in self._repository.snippets()}
        created = skipped = failed = 0
        messages = []
        for idea in ideas:
            normalized = normalize_code(idea.code).strip()
            if normalized in existing:
                skipped += 1
                continue
            try:
                self._library.save_snippet(
                    idea.name,
                    idea.code,
                    idea.language,
                    idea.tags,
                )
            except Exception as error:
                failed += 1
                messages.append(f"{idea.name}: {error}")
                continue
            existing.add(normalized)
            created += 1
        return IdeaImportResult(created, skipped, failed, tuple(messages))

    @staticmethod
    def _strip_fence(text: str) -> str:
        text = (text or "").lstrip("\ufeff").strip()
        if not text.startswith("```"):
            return text
        lines = text.splitlines()
        if lines and lines[0].startswith("```"):
            lines = lines[1:]
        if lines and lines[-1].strip() == "```":
            lines = lines[:-1]
        return "\n".join(lines).strip()

    @staticmethod
    def _payload(data):
        if isinstance(data, list):
            return data, {}
        if isinstance(data, dict):
            for key in ("atomic_ideas", "ideas"):
                value = data.get(key)
                if isinstance(value, list):
                    return value, data
            if "canonical_code" in data or "code" in data:
                return [data], data
            raise ValueError("В JSON нет atomic_ideas: [...]")
        raise ValueError("Ожидался объект JSON с atomic_ideas или список идей")

    def _language(self, value) -> str:
        raw = self._text(value) or "python"
        key = raw.lower().split()[0].rstrip(".,;")
        if key.startswith("c++"):
            return "cpp"
        if key.startswith("c#"):
            return "csharp"
        return self._LANGUAGES.get(key, key)

    @staticmethod
    def _category(item) -> str:
        usefulness = item.get("usefulness")
        if isinstance(usefulness, dict):
            return str(usefulness.get("type") or "").strip()
        return str(item.get("category") or "").strip()

    @staticmethod
    def _text(value) -> str:
        return value.strip() if isinstance(value, str) else ""
