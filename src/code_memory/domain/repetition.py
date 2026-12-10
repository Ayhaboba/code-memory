import math
from dataclasses import dataclass
from datetime import datetime, timedelta
from enum import StrEnum


class RepetitionGrade(StrEnum):
    AGAIN = "again"
    HARD = "hard"
    GOOD = "good"
    EASY = "easy"


class RepetitionStatus(StrEnum):
    NEW = "new"
    REVIEW = "review"
    RELEARNING = "relearning"


@dataclass(frozen=True)
class RepetitionDistribution:
    again: float = 10.0
    hard: float = 20.0
    good: float = 60.0
    easy: float = 10.0

    def __post_init__(self):
        values = (self.again, self.hard, self.good, self.easy)
        if any(value < 0 for value in values):
            raise ValueError("Вероятности не могут быть отрицательными")
        if sum(values) <= 0:
            raise ValueError("Сумма вероятностей должна быть больше 0")

    def weights(self):
        total = self.again + self.hard + self.good + self.easy
        return {
            RepetitionGrade.AGAIN: self.again / total,
            RepetitionGrade.HARD: self.hard / total,
            RepetitionGrade.GOOD: self.good / total,
            RepetitionGrade.EASY: self.easy / total,
        }


@dataclass(frozen=True)
class RepetitionSettings:
    initial_stability: float = 0.5
    target_retention: float = 0.7
    min_interval_hours: float = 1.0
    hard_factor: float = 1.2
    good_factor: float = 2.5
    easy_factor: float = 3.5
    max_interval_days: float = 365.0

    def __post_init__(self):
        if self.initial_stability <= 0:
            raise ValueError("Начальная устойчивость должна быть > 0")
        if not 0.1 <= self.target_retention < 1:
            raise ValueError("Целевое сохранение должно быть 0.1–0.99")
        if self.min_interval_hours <= 0:
            raise ValueError("Минимальный интервал должен быть > 0")
        if self.hard_factor <= 1 or self.good_factor <= 1 or self.easy_factor <= 1:
            raise ValueError("Множители должны быть > 1")
        if self.max_interval_days < 1:
            raise ValueError("Максимальный интервал должен быть >= 1 дня")


@dataclass
class RepetitionCard:
    snippet_id: int
    stability: float
    target_retention: float
    status: str
    repetition_no: int
    lapses: int
    last_review_at: datetime | None
    next_review_at: datetime | None
    created_at: datetime

    @classmethod
    def new(cls, snippet_id: int, settings: RepetitionSettings, now: datetime) -> "RepetitionCard":
        return cls(
            snippet_id,
            settings.initial_stability,
            settings.target_retention,
            RepetitionStatus.NEW.value,
            0,
            0,
            None,
            now,
            now,
        )


@dataclass(frozen=True)
class RepetitionEvent:
    snippet_id: int
    reviewed_at: datetime
    grade: str
    stability_before: float
    stability_after: float
    interval_days: float
    target_retention: float
    repetition_no: int
    lapses: int
    typed_code: str = ""


@dataclass(frozen=True)
class RepetitionForecastStep:
    review_at: datetime
    next_review_at: datetime
    interval_days: float
    stability: float
    repetition_no: int


class RepetitionScheduler:
    def interval_days(self, stability: float, settings: RepetitionSettings) -> float:
        raw = -stability * math.log(settings.target_retention)
        return min(
            settings.max_interval_days,
            max(settings.min_interval_hours / 24.0, raw),
        )

    def review(
        self,
        card: RepetitionCard,
        grade: RepetitionGrade,
        now: datetime,
        settings: RepetitionSettings,
    ) -> tuple[RepetitionCard, float]:
        before = card.stability
        stability, repetition_no, lapses = before, card.repetition_no, card.lapses
        if grade is RepetitionGrade.AGAIN:
            stability = settings.initial_stability
            repetition_no = 0
            lapses += 1
            status = RepetitionStatus.RELEARNING.value
        else:
            factor = {
                RepetitionGrade.HARD: settings.hard_factor,
                RepetitionGrade.GOOD: settings.good_factor,
                RepetitionGrade.EASY: settings.easy_factor,
            }[grade]
            stability = before * factor
            repetition_no += 1
            status = RepetitionStatus.REVIEW.value
        interval = self.interval_days(stability, settings)
        return (
            RepetitionCard(
                card.snippet_id,
                stability,
                settings.target_retention,
                status,
                repetition_no,
                lapses,
                now,
                now + timedelta(days=interval),
                card.created_at,
            ),
            interval,
        )

    def forecast(
        self,
        card: RepetitionCard,
        grade: RepetitionGrade,
        start: datetime,
        settings: RepetitionSettings,
        steps: int = 5,
    ) -> tuple[RepetitionForecastStep, ...]:
        if steps < 1:
            raise ValueError("Нужен хотя бы один шаг прогноза")
        current, moment = card, start
        points = []
        for _ in range(steps):
            current, interval = self.review(current, grade, moment, settings)
            points.append(
                RepetitionForecastStep(
                    moment,
                    current.next_review_at,
                    interval,
                    current.stability,
                    current.repetition_no,
                )
            )
            moment = current.next_review_at
        return tuple(points)

    def expected_forecast(
        self,
        card: RepetitionCard,
        distribution: RepetitionDistribution,
        start: datetime,
        settings: RepetitionSettings,
        steps: int = 5,
    ) -> tuple[RepetitionForecastStep, ...]:
        if steps < 1:
            raise ValueError("Нужен хотя бы один шаг прогноза")
        weights = distribution.weights()
        current, moment = card, start
        points = []
        for _ in range(steps):
            outcomes = {
                grade: self.review(current, grade, moment, settings) for grade in RepetitionGrade
            }
            stability = sum(
                weights[grade] * outcomes[grade][0].stability for grade in RepetitionGrade
            )
            interval = sum(weights[grade] * outcomes[grade][1] for grade in RepetitionGrade)
            repetition_no = round(
                sum(weights[grade] * outcomes[grade][0].repetition_no for grade in RepetitionGrade)
            )
            lapses = round(
                sum(weights[grade] * outcomes[grade][0].lapses for grade in RepetitionGrade)
            )
            next_at = moment + timedelta(days=interval)
            points.append(
                RepetitionForecastStep(moment, next_at, interval, stability, repetition_no)
            )
            current = RepetitionCard(
                card.snippet_id,
                stability,
                settings.target_retention,
                RepetitionStatus.REVIEW.value,
                repetition_no,
                lapses,
                moment,
                next_at,
                card.created_at,
            )
            moment = next_at
        return tuple(points)
