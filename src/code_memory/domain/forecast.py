import math
from dataclasses import dataclass, field

LADDER_REPS = 7 * 4
HORIZON_DAYS = 7


@dataclass(frozen=True)
class ForecastInput:
    window_days: int
    active_days: int
    sessions: int
    minutes: float
    daily_minutes: list[float] = field(default_factory=list)
    mastered_total: int = 0
    remaining: int = 0
    passes: int = 0
    daily_goal_min: int = 0


@dataclass(frozen=True)
class ForecastOutput:
    sessions_per_day: float = 0.0
    minutes_per_day: float = 0.0
    avg_session_min: float = 0.0
    reps_per_mastery: float = 0.0
    pass_rate: float = 0.0
    variability: float = 0.0
    projected_low: float = 0.0
    projected_mid: float = 0.0
    projected_high: float = 0.0
    projected_by_timer: float = 0.0
    basis_note: str = ""


def coefficient_of_variation(values: list[float]) -> float:
    if len(values) < 2:
        return 0.0
    mean = sum(values) / len(values)
    if mean <= 0:
        return 0.0
    variance = sum((value - mean) ** 2 for value in values) / len(values)
    return math.sqrt(variance) / mean


def build_forecast(data: ForecastInput) -> ForecastOutput:
    days = float(data.window_days) if data.window_days >= 1 else 1.0
    sessions_per_day = data.sessions / days
    minutes_per_day = data.minutes / days
    avg_session_min = data.minutes / data.sessions if data.sessions > 0 else 0.8

    pass_rate = data.passes / data.sessions if data.sessions > 0 else 0.0
    if pass_rate < 0.05:
        pass_rate = 0.05

    reps_per_mastery = LADDER_REPS / pass_rate
    if reps_per_mastery < LADDER_REPS:
        reps_per_mastery = float(LADDER_REPS)

    variability = coefficient_of_variation(data.daily_minutes)
    if variability > 1.5:
        variability = 1.5

    projected_mid = sessions_per_day * HORIZON_DAYS / reps_per_mastery
    projected_low = projected_mid * (1 - variability / 2)
    projected_high = projected_mid * (1 + variability)
    if projected_low < 0:
        projected_low = 0.0

    projected_by_timer = 0.0
    if data.daily_goal_min > 0 and avg_session_min > 0:
        reps_by_timer = (data.daily_goal_min / avg_session_min) * HORIZON_DAYS
        projected_by_timer = reps_by_timer / reps_per_mastery

    return ForecastOutput(
        sessions_per_day=sessions_per_day,
        minutes_per_day=minutes_per_day,
        avg_session_min=avg_session_min,
        reps_per_mastery=reps_per_mastery,
        pass_rate=pass_rate,
        variability=variability,
        projected_low=projected_low,
        projected_mid=projected_mid,
        projected_high=projected_high,
        projected_by_timer=projected_by_timer,
        basis_note="projection = observed reps/day x 7 / reps actually needed per mastery",
    )
