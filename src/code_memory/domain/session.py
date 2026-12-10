from dataclasses import dataclass

from .comparison import CodeComparator
from .entities import Snippet
from .fail_rules import FailRule
from .ports import ClockPort
from .remediation import LineDrill
from .values import CharacterState


@dataclass(frozen=True)
class Metrics:
    wpm: float
    cpm: float
    accuracy: float
    duration_ms: int


class TrainingSession:
    def __init__(
        self,
        snippet: Snippet,
        clock: ClockPort,
        comparator: CodeComparator,
        fail_rule: FailRule,
        free_input: bool = False,
        exact: bool = False,
        drill_lines=(),
    ):
        self.snippet, self._clock, self._comparator, self.fail_rule = (
            snippet,
            clock,
            comparator,
            fail_rule,
        )
        self.free_input, self.exact = free_input, exact
        self.start_time = clock.now()
        self._start = clock.monotonic()
        self._end = None
        self._buffer: list[str] = []
        self._errors: dict[str, int] = {}
        self._strikes = self._keystrokes = self._correct = 0
        self._finished = self._aborted = False
        self._states: list[CharacterState] = []
        self.error_positions = set()
        self.completed_drill_lines = set()
        self._pending_drill_lines = set(drill_lines)
        self.drill = None
        self._line_starts = [0]
        self._line_starts.extend(
            index + 1 for index, char in enumerate(snippet.code) if char == "\n"
        )
        self._activate_drill()

    def _activate_drill(self):
        if self.drill is not None:
            return
        position = len(self._buffer)
        for line in sorted(self._pending_drill_lines):
            if line >= len(self._line_starts):
                continue
            start = self._line_starts[line]
            reached = (
                position == start
                if not self.free_input
                else (not self._buffer or self._buffer[-1] == "\n")
                and self.typed_text.count("\n") == line
            )
            if reached:
                end = self.snippet.code.find("\n", start)
                end = end + 1 if end >= 0 else len(self.snippet.code)
                if end > start:
                    self.drill = LineDrill(line, position, self.snippet.code[start:end])
                    return

    def _position(self, offset):
        line = self.snippet.code.count("\n", 0, offset)
        return line, offset - self._line_starts[line]

    @property
    def typed_text(self):
        return "".join(self._buffer)

    @property
    def errors(self):
        return dict(self._errors)

    @property
    def strikes(self):
        return self._strikes

    @property
    def is_finished(self):
        return self._finished

    @property
    def is_aborted(self):
        return self._aborted

    @property
    def states(self):
        return tuple(self._states)

    def press_key(self, char: str):
        if self._finished:
            raise ValueError("Сессия завершена")
        if char == "BACKSPACE":
            self.backspace()
            return
        if char == "TAB":
            if self.free_input:
                for _ in range(4):
                    self._type(" ")
            elif self._expected() == "\t":
                self._type("\t")
            elif self._expected() == " ":
                for _ in range(4):
                    if self._finished or self._expected() != " ":
                        break
                    self._type(" ")
            else:
                self._type("\t")
            return
        if char == "ENTER":
            active_drill = self.drill
            indent = self.typed_text.rsplit("\n", 1)[-1]
            indent = indent[: len(indent) - len(indent.lstrip(" \t"))]
            self._type("\n")
            if active_drill is not self.drill:
                return
            if self.free_input:
                for symbol in indent:
                    self._type(symbol)
            else:
                while not self._finished and self._expected() in (" ", "\t"):
                    self._type(self._expected())
            return
        if len(char) != 1 or not char.isprintable():
            raise ValueError("Ожидается один печатный символ")
        self._type(char)

    def _expected(self):
        if self.drill is not None:
            index = len(self._buffer) - self.drill.start
            return self.drill.text[index] if index < len(self.drill.text) else ""
        return (
            self.snippet.code[len(self._buffer)]
            if len(self._buffer) < len(self.snippet.code)
            else ""
        )

    def _type(self, char):
        if self._finished:
            return
        self._activate_drill()
        if self.drill is not None:
            self._type_drill(char)
            return
        correct = self.free_input or char == self._expected()
        self._keystrokes += 1
        if correct:
            self._correct += 1
        else:
            self.error_positions.add(self._position(len(self._buffer)))
            self._strikes += 1
            symbol = {" ": "␣", "\n": "↵", "\t": "⇥"}.get(self._expected(), self._expected())
            self._errors[symbol] = self._errors.get(symbol, 0) + 1
        self._buffer.append(char)
        self._states.append(CharacterState.CORRECT if correct else CharacterState.WRONG)
        self._activate_drill()
        if not self.free_input:
            if self.fail_rule.strike_limit and self.strikes >= self.fail_rule.strike_limit:
                self.finish(aborted=True)
            elif len(self._buffer) == len(self.snippet.code):
                self.finish()

    def _type_drill(self, char):
        drill = self.drill
        assert drill is not None
        correct = char == self._expected()
        if not correct:
            drill.register_error()
        self._buffer.append(char)
        self._states.append(CharacterState.CORRECT if correct else CharacterState.WRONG)
        if len(self._buffer) == drill.start + len(drill.text):
            if drill.complete_round():
                self.completed_drill_lines.add(drill.line)
                self._pending_drill_lines.discard(drill.line)
                self.drill = None
                self._activate_drill()
                if not self.free_input and len(self._buffer) == len(self.snippet.code):
                    self.finish()
            else:
                del self._buffer[drill.start :]
                del self._states[drill.start :]

    def backspace(self):
        if self._finished:
            raise ValueError("Сессия завершена")
        if self._buffer:
            if self.drill is not None and len(self._buffer) <= self.drill.start:
                return
            self._buffer.pop()
            self._states.pop()

    def finish(self, aborted=False):
        if not self._finished:
            self._aborted = bool(
                aborted
                or self._pending_drill_lines
                or (not self.free_input and len(self._buffer) < len(self.snippet.code))
            )
            self._finished = True
            self._end = self._clock.monotonic()

    def get_metrics(self) -> Metrics:
        duration = max(
            1,
            int(
                ((self._end if self._end is not None else self._clock.monotonic()) - self._start)
                * 1000
            ),
        )
        if self.free_input and self._finished:
            comparison = self._comparator.compare(self.snippet.code, self.typed_text)
            denominator = comparison.total_chars + comparison.extra_chars
            accuracy = comparison.correct_chars / denominator * 100 if denominator else 0.0
            correct = comparison.correct_chars
        elif self.free_input:
            accuracy, correct = 0.0, len(self._buffer)
        else:
            accuracy = 100 * self._correct / self._keystrokes if self._keystrokes else 100.0
            correct = sum(state == CharacterState.CORRECT for state in self._states)
        cpm = min(4000.0, correct * 60000 / duration)
        return Metrics(min(400.0, cpm / 5), cpm, accuracy, duration)
