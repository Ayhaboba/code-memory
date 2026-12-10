import uuid

from ..domain.comparison import CodeComparator
from ..domain.entities import (
    Mask,
)
from ..domain.fail_rules import StrikeFailRule
from ..domain.ports import ClockPort, LexerPort
from ..domain.repetition import (
    RepetitionScheduler,
)
from ..domain.session import TrainingSession
from ..domain.values import MAX_STAGE, CharacterState
from .dto import (
    CharacterView,
    TrainView,
)
from .ports import (
    LearningRepository,
    LibraryRepository,
    ProfileRepository,
    RepetitionRepository,
    UnitOfWork,
)
from .training_result import TrainingResultMixin


class TrainService(TrainingResultMixin):
    def __init__(
        self,
        library: LibraryRepository,
        learning: LearningRepository,
        profile: ProfileRepository,
        repetition: RepetitionRepository,
        scheduler: RepetitionScheduler,
        comparator: CodeComparator,
        lexer: LexerPort,
        clock: ClockPort,
        uow: UnitOfWork,
    ):
        self._library, self._learning, self._profile = library, learning, profile
        self._repetition = repetition
        self._scheduler, self._comparator, self._lexer = (
            scheduler,
            comparator,
            lexer,
        )
        self._clock, self._uow = clock, uow
        self._sessions = {}
        self._results = {}

    def start(self, snippet_id: int, mode=None) -> TrainView:
        snippet = self._library.snippet(snippet_id)
        if mode is None:
            mode = "memory" if snippet.progress.stage == MAX_STAGE else "masked"
        snippet.tokenize(self._lexer)
        mask = snippet.get_mask(snippet.progress.stage, snippet.progress.attempt)
        pending = {
            spot.line for spot in self._learning.error_memory(snippet_id).hotspots if spot.pending
        }
        session = TrainingSession(
            snippet,
            self._clock,
            self._comparator,
            self._profile.student().fail_rule,
            mode != "masked",
            False,
            pending,
        )
        key = uuid.uuid4().hex
        self._sessions[key] = (session, mode, mask)
        return self.get_view(key)

    def start_repetition(self, snippet_id: int) -> TrainView:
        snippet = self._library.snippet(snippet_id)
        session = TrainingSession(
            snippet,
            self._clock,
            self._comparator,
            StrikeFailRule(),
            True,
            True,
        )
        key = uuid.uuid4().hex
        self._sessions[key] = (session, "repetition", Mask((), ()))
        return self.get_view(key)

    def get_view(self, key) -> TrainView:
        session, mode, mask = self._sessions[key]
        metrics = session.get_metrics()
        if session.drill is not None:
            drill = session.drill
            position = len(session.typed_text) - drill.start
            characters = tuple(
                CharacterView(
                    session.typed_text[drill.start + index] if index < position else char,
                    session.states[drill.start + index].value if index < position else "upcoming",
                    "identifier",
                )
                for index, char in enumerate(drill.text)
            )
        elif session.free_input:
            text = session.typed_text
            tokens = self._lexer.tokenize(text, session.snippet.language)
            if "".join(token.text for token in tokens) != text:
                raise ValueError("Лексер изменил введённый код")
            characters = tuple(
                CharacterView(char, "input", token.kind) for token in tokens for char in token.text
            )
        else:
            chars = []
            typed, states = session.typed_text, session.states
            for index, char in enumerate(session.snippet.code):
                state = (
                    states[index].value
                    if index < len(states)
                    else "masked"
                    if mask.hidden[index]
                    else "upcoming"
                )
                shown = (
                    typed[index]
                    if index < len(typed) and states[index] == CharacterState.WRONG
                    else "_"
                    if state == "masked" and char != "\n"
                    else char
                )
                if (
                    index < len(states)
                    and mask.hidden[index]
                    and states[index] == CharacterState.CORRECT
                ):
                    state = "masked_revealed"
                if index == len(typed) and not session.is_finished:
                    state = CharacterState.CURRENT.value
                chars.append(CharacterView(shown, state, mask.kinds[index]))
            characters = tuple(chars)
        accuracy = -1.0 if session.free_input and not session.is_finished else metrics.accuracy
        return TrainView(
            key,
            session.snippet.id,
            session.snippet.name,
            session.snippet.progress.stage,
            session.snippet.progress.attempt + 1,
            mode,
            session.fail_rule.label,
            characters,
            len(session.typed_text) - session.drill.start
            if session.drill
            else len(session.typed_text),
            metrics.wpm,
            metrics.cpm,
            accuracy,
            metrics.duration_ms / 1000,
            session.strikes,
            session.is_finished,
            session.is_aborted,
            session.drill.line + 1 if session.drill else 0,
            session.drill.clean_repetitions if session.drill else 0,
        )

    def press_key(self, key, char) -> TrainView:
        session = self._sessions[key][0]
        session.press_key(char)
        return self.get_view(key)

    def discard(self, key):
        self._sessions.pop(key, None)
        self._results.pop(key, None)
