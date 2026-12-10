from dataclasses import dataclass

from .keywords import KEYWORDS
from .symbols import (
    DASH_COMMENT,
    HASH_COMMENT,
    MULTI,
    OPERATORS,
    PUNCTUATION,
    QUOTES,
    SLASH_COMMENT,
)


@dataclass(frozen=True)
class Token:
    text: str
    kind: str


def tokenize(code: str, language: str) -> list[Token]:
    lang = (language or "").lower()
    keywords = KEYWORDS.get(lang, set())
    tokens: list[Token] = []
    size = len(code)
    index = 0

    while index < size:
        char = code[index]

        if char == "\n":
            tokens.append(Token("\n", "newline"))
            index += 1
            continue

        if char in " \t\r":
            end = index
            while end < size and code[end] in " \t\r":
                end += 1
            tokens.append(Token(code[index:end], "whitespace"))
            index = end
            continue

        if lang in HASH_COMMENT and char == "#":
            end = code.find("\n", index)
            end = size if end == -1 else end
            tokens.append(Token(code[index:end], "comment"))
            index = end
            continue

        if lang in DASH_COMMENT and code.startswith("--", index):
            end = code.find("\n", index)
            end = size if end == -1 else end
            tokens.append(Token(code[index:end], "comment"))
            index = end
            continue

        if code.startswith("//", index) and lang in SLASH_COMMENT:
            end = code.find("\n", index)
            end = size if end == -1 else end
            tokens.append(Token(code[index:end], "comment"))
            index = end
            continue

        if code.startswith("/*", index):
            end = code.find("*/", index + 2)
            end = size if end == -1 else end + 2
            tokens.append(Token(code[index:end], "comment"))
            index = end
            continue

        if char in QUOTES:
            triple = code.startswith(char * 3, index) and lang == "python"
            closing = char * 3 if triple else char
            cursor = index + len(closing)
            while cursor < size:
                if code[cursor] == "\\":
                    cursor += 2
                    continue
                if code.startswith(closing, cursor):
                    cursor += len(closing)
                    break
                cursor += 1
            tokens.append(Token(code[index:cursor], "string"))
            index = cursor
            continue

        if char.isdigit() or (char == "." and index + 1 < size and code[index + 1].isdigit()):
            end = index
            while end < size and (code[end].isalnum() or code[end] in "._"):
                end += 1
            tokens.append(Token(code[index:end], "number"))
            index = end
            continue

        if char.isalpha() or char in "_$":
            end = index
            while end < size and (code[end].isalnum() or code[end] in "_$"):
                end += 1
            word = code[index:end]
            tokens.append(Token(word, "keyword" if word in keywords else "identifier"))
            index = end
            continue

        matched = ""
        if index + 2 < size and code[index : index + 3] in MULTI:
            matched = code[index : index + 3]
        elif index + 1 < size and code[index : index + 2] in MULTI:
            matched = code[index : index + 2]

        if matched:
            tokens.append(Token(matched, "operator"))
            index += len(matched)
            continue

        if char in PUNCTUATION:
            tokens.append(Token(char, "punctuation"))
        elif char in OPERATORS:
            tokens.append(Token(char, "operator"))
        else:
            tokens.append(Token(char, "punctuation"))
        index += 1

    return tokens
