from datetime import datetime, timedelta

from ..domain.forecast import ForecastInput, build_forecast
from ..domain.ports import ClockPort
from .dto import (
    StatsView,
)
from .ports import (
    LearningRepository,
    LibraryRepository,
    ProfileRepository,
)


class StatsService:
    def __init__(
        self,
        library: LibraryRepository,
        learning: LearningRepository,
        profile: ProfileRepository,
        clock: ClockPort,
    ):
        self._library, self._learning, self._profile, self._clock = (
            library,
            learning,
            profile,
            clock,
        )

    def get_stats(self) -> StatsView:
        history = self._learning.history()
        typed = [row for row in history if row.mode not in ("recognition", "card_recognition")]
        heat = {}
        for row in typed:
            for key, count in row.errors.items():
                heat[key] = heat.get(key, 0) + count
        now = self._clock.now()
        start = now.date() - timedelta(days=13)
        recent = [
            row
            for row in typed
            if datetime.fromisoformat(row.completed_at.replace("Z", "+00:00")).date() >= start
        ]
        daily = [
            sum(
                (
                    row.duration_ms / 60000
                    for row in recent
                    if datetime.fromisoformat(row.completed_at.replace("Z", "+00:00")).date()
                    == start + timedelta(days=i)
                ),
                0.0,
            )
            for i in range(14)
        ]
        snippets = self._library.snippets()
        mastered = sum(s.progress.ever_mastered for s in snippets)
        forecast = build_forecast(
            ForecastInput(
                14,
                sum(value > 0 for value in daily),
                len(recent),
                sum(daily),
                daily,
                mastered,
                len(snippets) - mastered,
                sum(row.passed for row in recent),
                self._profile.student().daily_goal_minutes,
            )
        )
        return StatsView(
            len(history),
            sum(row.wpm for row in typed) / len(typed) if typed else 0,
            sum(row.accuracy for row in typed) / len(typed) if typed else 0,
            sum(row.duration_ms for row in history) / 60000,
            mastered,
            len(snippets),
            tuple((row.completed_at, row.wpm) for row in typed),
            tuple(sorted(heat.items(), key=lambda pair: -pair[1])),
            forecast.projected_low,
            forecast.projected_mid,
            forecast.projected_high,
        )
