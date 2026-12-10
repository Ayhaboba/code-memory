from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .session import TrainingSession


@dataclass(frozen=True)
class Verdict:
    passed: bool
    reason: str


class FailRule(ABC):
    @abstractmethod
    def evaluate(self, session: "TrainingSession") -> Verdict:
        raise NotImplementedError

    @property
    @abstractmethod
    def label(self) -> str:
        raise NotImplementedError

    @property
    def strike_limit(self) -> int:
        return 0


class StrikeFailRule(FailRule):
    def __init__(self, limit: int = 3):
        if not 1 <= limit <= 50:
            raise ValueError("Лимит страйков должен быть 1–50")
        self._limit = limit

    @property
    def strike_limit(self) -> int:
        return self._limit

    @property
    def label(self) -> str:
        return f"Страйки: {self._limit}"

    def evaluate(self, session: "TrainingSession") -> Verdict:
        if session.is_aborted:
            return Verdict(False, "Попытка прервана")
        if not session.is_finished:
            return Verdict(False, "Попытка не завершена")
        metrics = session.get_metrics()
        if session.strikes >= self._limit:
            return Verdict(False, "Достигнут лимит ошибок")
        floor = max(90.0, 100 * (1 - (self._limit - 1) / max(1, len(session.snippet.code))))
        if session.free_input:
            floor = max(97.0, floor)
        if metrics.accuracy < floor:
            return Verdict(False, f"Точность ниже обязательного порога {floor:.1f}%")
        return Verdict(True, "Проход засчитан")


class AccuracyFailRule(FailRule):
    def __init__(self, target: float = 98.0):
        if not 50 <= target <= 100:
            raise ValueError("Порог точности должен быть 50–100%")
        self._target = float(target)

    @property
    def target(self) -> float:
        return self._target

    @property
    def label(self) -> str:
        return f"Точность: {self._target:g}%"

    def evaluate(self, session: "TrainingSession") -> Verdict:
        if session.is_aborted:
            return Verdict(False, "Попытка прервана")
        if not session.is_finished:
            return Verdict(False, "Попытка не завершена")
        floor = max(90.0, self._target)
        if session.get_metrics().accuracy < floor:
            return Verdict(False, f"Точность ниже обязательного порога {floor:g}%")
        return Verdict(True, "Проход засчитан")
