import json
import re
from urllib.error import HTTPError, URLError
from urllib.parse import urlparse
from urllib.request import Request, urlopen

from ..application.dto import ImportedProblem
from ..application.ports import ProblemProviderPort


class LeetCodeProvider(ProblemProviderPort):
    QUERY = """query questionData($titleSlug: String!) {
      question(titleSlug: $titleSlug) {
        questionFrontendId title titleSlug content difficulty isPaidOnly
        topicTags { name slug } codeSnippets { langSlug code } exampleTestcases
      }
    }"""

    def __init__(self, timeout=25):
        self._timeout = timeout

    def _slug(self, reference):
        reference = reference.strip()
        if "://" in reference:
            parsed = urlparse(reference)
            if parsed.scheme != "https" or parsed.hostname not in (
                "leetcode.com",
                "www.leetcode.com",
            ):
                raise ValueError("Нужна HTTPS-ссылка leetcode.com/problems/…")
            parts = parsed.path.strip("/").split("/")
            if len(parts) < 2 or parts[0] != "problems":
                raise ValueError("Ссылка должна вести на задачу LeetCode")
            reference = parts[1]
        if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", reference) or reference.isdigit():
            raise ValueError("Вставьте ссылку или slug, например two-sum")
        return reference

    def fetch(self, reference):
        slug = self._slug(reference)
        url = f"https://leetcode.com/problems/{slug}/"
        payload = json.dumps({"query": self.QUERY, "variables": {"titleSlug": slug}}).encode()
        request = Request(
            "https://leetcode.com/graphql/",
            data=payload,
            headers={
                "Content-Type": "application/json",
                "User-Agent": "Mozilla/5.0",
                "Referer": url,
            },
        )
        try:
            with urlopen(request, timeout=self._timeout) as response:
                raw = response.read(2_000_001)
            if len(raw) > 2_000_000:
                raise ValueError("Ответ LeetCode слишком большой")
            data = json.loads(raw)
        except HTTPError as error:
            raise ValueError(f"LeetCode вернул HTTP {error.code}. Попробуйте позже.") from error
        except (URLError, TimeoutError, OSError) as error:
            raise ValueError("Не удалось подключиться к LeetCode. Проверьте интернет.") from error
        except (ValueError, UnicodeError) as error:
            raise ValueError("LeetCode вернул некорректный ответ") from error
        if data.get("errors"):
            raise ValueError("LeetCode не смог загрузить данные задачи")
        question = (data.get("data") or {}).get("question")
        if not question:
            raise ValueError("Задача не найдена")
        if not question.get("content"):
            raise ValueError(
                "Условие доступно только с Premium"
                if question.get("isPaidOnly")
                else "Условие недоступно"
            )
        snippets = question.get("codeSnippets") or []
        template = next((s["code"] for s in snippets if s["langSlug"] == "python3"), "")
        return ImportedProblem(
            "leetcode",
            str(question["questionFrontendId"]),
            question["titleSlug"],
            question["title"],
            url,
            question["difficulty"],
            question["content"],
            tuple(tag["name"] for tag in question.get("topicTags") or []),
            question.get("exampleTestcases") or "",
            template,
        )
