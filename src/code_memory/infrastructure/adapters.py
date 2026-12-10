import time
from datetime import UTC, datetime

from ..domain.ports import ClockPort, Lexeme, LexerPort
from .lexer import MULTI, PUNCTUATION
from .lexer import tokenize as builtin_tokenize

try:
    from pygments.lexers import get_lexer_by_name
    from pygments.token import Token as P
    from pygments.util import ClassNotFound

    _HAS_PYGMENTS = True
except ImportError:  # pragma: no cover - Pygments is an optional backend
    _HAS_PYGMENTS = False


_ALIASES = {
    "c++": "cpp",
    "c#": "csharp",
    "cs": "csharp",
    "js": "javascript",
    "ts": "typescript",
    "py": "python",
    "golang": "go",
    "sh": "bash",
    "shell": "bash",
}


def _kind(ttype, value, language):
    if ttype in P.Text.Whitespace:
        return "whitespace"
    if ttype in P.Comment:
        return "comment"
    if ttype in P.Keyword:
        return "keyword"
    if ttype in P.Literal.String:
        return "string"
    if ttype in P.Literal.Number:
        return "number"
    if ttype in P.Operator.Word:
        return "keyword"
    if ttype in P.Operator:
        return "punctuation" if value in PUNCTUATION else "operator"
    if ttype in P.Punctuation:
        return "punctuation"
    if ttype in P.Name:
        if language == "python" and value == "self":
            return "keyword"
        return "identifier"
    if ttype in P.Text:
        return "whitespace" if not value.strip() else "identifier"
    return "whitespace" if not value.strip() else "punctuation"


def _merge_multi(tokens):
    """Склеивает соседние operator/punctuation в старые MULTI-операторы."""
    merged = []
    for index, value, kind in tokens:
        if (
            merged
            and kind in ("operator", "punctuation")
            and merged[-1][2] in ("operator", "punctuation")
            and merged[-1][0] + len(merged[-1][1]) == index
            and merged[-1][1] + value in MULTI
        ):
            start, text, _ = merged[-1]
            merged[-1] = (start, text + value, "operator")
        else:
            merged.append((index, value, kind))
    return merged


def _pygments_tokenize(code, language):
    name = (language or "").lower()
    name = _ALIASES.get(name, name)
    try:
        lexer = get_lexer_by_name(
            name,
            stripnl=False,
            stripall=False,
            ensurenl=False,
            tabsize=0,
        )
    except ClassNotFound:
        return None

    raw = [
        (index, value, _kind(ttype, value, name))
        for index, ttype, value in lexer.get_tokens_unprocessed(code)
        if value
    ]
    merged = _merge_multi(raw)
    return tuple(Lexeme(text, kind) for _, text, kind in merged)


class SystemClock(ClockPort):
    def now(self):
        return datetime.now(UTC)

    def monotonic(self):
        return time.monotonic()


class CodeLexer(LexerPort):
    def __init__(self, backend="pygments"):
        self.backend = "pygments" if backend != "builtin" and _HAS_PYGMENTS else "builtin"

    def tokenize(self, code, language):
        if self.backend == "pygments":
            tokens = _pygments_tokenize(code, language)
            if tokens is not None:
                return tokens
        return tuple(Lexeme(token.text, token.kind) for token in builtin_tokenize(code, language))
