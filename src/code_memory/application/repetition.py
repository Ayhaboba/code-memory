from datetime import timedelta

from ..domain.ports import ClockPort
from ..domain.repetition import (
    RepetitionCard,
    RepetitionDistribution,
    RepetitionEvent,
    RepetitionGrade,
    RepetitionScheduler,
    RepetitionSettings,
)
from .dto import (
    RepetitionCardView,
    RepetitionEventView,
    RepetitionForecastPointView,
    RepetitionForecastView,
    RepetitionListView,
    RepetitionProgressView,
    RepetitionResultView,
    TrainView,
    WorkloadPointView,
    WorkloadView,
)
from .ports import (
    LibraryRepository,
    ProfileRepository,
    RepetitionRepository,
    UnitOfWork,
)
from .settings import repetition_settings
from .training import TrainService


class RepetitionService:
    def __init__(
        self,
        library: LibraryRepository,
        repetition: RepetitionRepository,
        train: TrainService,
        profile: ProfileRepository,
        scheduler: RepetitionScheduler,
        clock: ClockPort,
        uow: UnitOfWork,
    ):
        self._library, self._repetition, self._train = library, repetition, train
        self._profile, self._scheduler = profile, scheduler
        self._clock, self._uow = clock, uow

    def settings(self) -> RepetitionSettings:
        return repetition_settings(self._profile)

    def distribution(self) -> RepetitionDistribution:
        def value(key, default):
            return float(self._profile.preference(key, default))

        return RepetitionDistribution(
            value("repetition_prob_again", 10),
            value("repetition_prob_hard", 20),
            value("repetition_prob_good", 60),
            value("repetition_prob_easy", 10),
        )

    def save_distribution(self, distribution: RepetitionDistribution):
        with self._uow:
            for key, value in (
                ("repetition_prob_again", distribution.again),
                ("repetition_prob_hard", distribution.hard),
                ("repetition_prob_good", distribution.good),
                ("repetition_prob_easy", distribution.easy),
            ):
                self._profile.save_preference(key, value)

    def _card_view(self, card, due_count, due):
        snippet = self._library.snippet(card.snippet_id)
        return RepetitionCardView(
            snippet.id,
            snippet.name,
            snippet.language,
            card.status,
            card.stability,
            card.target_retention,
            card.repetition_no,
            card.lapses,
            card.next_review_at.isoformat() if card.next_review_at else "",
            due,
            due_count,
            len(self._repetition.events(card.snippet_id)),
        )

    def next_card(self) -> RepetitionCardView:
        now = self._clock.now()
        cards = [card for card in self._repetition.cards() if card is not None]
        due = [card for card in cards if card.next_review_at is None or card.next_review_at <= now]
        due.sort(key=lambda card: card.next_review_at or now)
        if not due:
            return RepetitionCardView(0, "", "", "", 0.0, 0.7, 0, 0, "", True, 0, 0)
        return self._card_view(due[0], len(due), True)

    def list_cards(self) -> RepetitionListView:
        now = self._clock.now()
        cards = [card for card in self._repetition.cards() if card is not None]
        cards.sort(key=lambda card: (card.next_review_at or now, card.snippet_id))
        due = sum(1 for card in cards if card.next_review_at is None or card.next_review_at <= now)
        return RepetitionListView(
            tuple(
                self._card_view(
                    card, due, card.next_review_at is None or card.next_review_at <= now
                )
                for card in cards
            )
        )

    def start_typing(self, snippet_id: int) -> TrainView:
        return self._train.start_repetition(snippet_id)

    def workload(
        self,
        days: int = 30,
        distribution: RepetitionDistribution | None = None,
        projected: bool = False,
    ) -> WorkloadView:
        if days < 1:
            raise ValueError("Нужен хотя бы один день")
        now = self._clock.now()
        start = now.date()
        horizon = start + timedelta(days=days - 1)
        counts = {start + timedelta(days=index): 0 for index in range(days)}
        distribution = distribution or self.distribution()
        settings = self.settings()
        for card in self._repetition.cards():
            if card is None:
                continue
            if not projected:
                due = card.next_review_at.date() if card.next_review_at else start
                due = max(start, due)
                if due <= horizon:
                    counts[due] += 1
                continue
            base = max(now, card.next_review_at or now)
            if base.date() > horizon:
                continue
            steps = self._scheduler.expected_forecast(card, distribution, base, settings, 60)
            for step in steps:
                day = step.review_at.date()
                if day > horizon:
                    break
                if day >= start:
                    counts[day] += 1
            last = steps[-1].next_review_at.date()
            if last <= horizon:
                counts[last] += 1
        points = tuple(WorkloadPointView(day.isoformat(), counts[day]) for day in sorted(counts))
        return WorkloadView(points, sum(counts.values()), projected)

    def progress(
        self,
        snippet_id: int,
        distribution: RepetitionDistribution | None = None,
    ) -> RepetitionProgressView:
        card = self._repetition.card(snippet_id)
        if card is None:
            raise LookupError("Карточка повторения не найдена")
        snippet = self._library.snippet(snippet_id)
        now = self._clock.now()
        settings = self.settings()
        distribution = distribution or self.distribution()
        events = tuple(
            RepetitionEventView(
                event.reviewed_at.isoformat(),
                event.grade,
                event.stability_before,
                event.stability_after,
                event.interval_days,
                event.target_retention,
                event.repetition_no,
                event.lapses,
                event.typed_code,
            )
            for event in self._repetition.events(snippet_id)
        )
        base = max(now, card.next_review_at or now)

        def as_view(grade, steps):
            return RepetitionForecastView(
                grade,
                tuple(
                    RepetitionForecastPointView(
                        step.review_at.isoformat(),
                        step.next_review_at.isoformat(),
                        step.interval_days,
                        step.stability,
                        step.repetition_no,
                    )
                    for step in steps
                ),
            )

        forecasts = tuple(
            as_view(
                grade.value,
                self._scheduler.forecast(card, grade, base, settings, 5),
            )
            for grade in RepetitionGrade
        )
        forecasts += (
            as_view(
                "expected",
                self._scheduler.expected_forecast(card, distribution, base, settings, 5),
            ),
        )
        return RepetitionProgressView(
            snippet.id,
            snippet.name,
            snippet.language,
            card.status,
            card.stability,
            card.target_retention,
            card.repetition_no,
            card.lapses,
            card.next_review_at.isoformat() if card.next_review_at else "",
            self._repetition.snippet_time(snippet.id),
            events,
            forecasts,
        )

    def rate(
        self, snippet_id: int, grade: RepetitionGrade, typed_code: str = ""
    ) -> RepetitionResultView:
        now = self._clock.now()
        settings = self.settings()
        card = self._repetition.card(snippet_id)
        if card is None:
            card = RepetitionCard.new(snippet_id, settings, now)
        before = card.stability
        card, interval = self._scheduler.review(card, grade, now, settings)
        snippet = self._library.snippet(snippet_id)
        with self._uow:
            self._repetition.save_card(card)
            self._repetition.save_event(
                RepetitionEvent(
                    snippet_id,
                    now,
                    grade.value,
                    before,
                    card.stability,
                    interval,
                    settings.target_retention,
                    card.repetition_no,
                    card.lapses,
                    typed_code,
                )
            )
        return RepetitionResultView(
            snippet.id,
            snippet.name,
            grade.value,
            interval,
            card.next_review_at.isoformat() if card.next_review_at else "",
            card.stability,
            card.repetition_no,
            card.lapses,
            card.status,
        )

    def record_open_time(self, snippet_id: int, seconds: float):
        with self._uow:
            self._repetition.save_snippet_time(snippet_id, max(0, int(seconds)), self._clock.now())
