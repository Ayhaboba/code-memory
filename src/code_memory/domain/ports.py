from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime


class ClockPort(ABC):
    @abstractmethod
    def now(self) -> datetime:
        raise NotImplementedError

    @abstractmethod
    def monotonic(self) -> float:
        raise NotImplementedError


@dataclass(frozen=True)
class Lexeme:
    text: str
    kind: str


class LexerPort(ABC):
    @abstractmethod
    def tokenize(self, code: str, language: str) -> tuple[Lexeme, ...]:
        raise NotImplementedError
