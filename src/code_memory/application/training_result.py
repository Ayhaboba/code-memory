import difflib

from ..domain.repetition import (
    RepetitionCard,
)
from .dto import (
    CompleteRep,
    HistoryRecord,
    RepetitionAttempt,
    ResultView,
)
from .settings import repetition_settings


class TrainingResultMixin:
    def complete_repetition(self, command: CompleteRep) -> RepetitionAttempt:
        session, mode, _mask = self._sessions[command.session_id]
        if mode != "repetition":
            raise ValueError("Неверная сессия повторения")
        session.finish(command.abort)
        metrics = session.get_metrics()
        return RepetitionAttempt(
            command.session_id,
            session.snippet.id,
            session.snippet.name,
            session.typed_text,
            metrics.duration_ms / 1000,
            session.is_finished,
            session.is_aborted,
        )

    def _result(self, snippet, session, passed, reason, mastered=None):
        comparison = self._comparator.compare(snippet.code, session.typed_text)
        diff = "\n".join(
            difflib.unified_diff(
                comparison.expected.splitlines(),
                comparison.actual.splitlines(),
                fromfile="Ожидается",
                tofile="Введено",
                lineterm="",
            )
        )
        return ResultView(
            passed,
            reason,
            session.get_metrics().accuracy,
            comparison.expected,
            comparison.actual,
            diff,
            snippet.progress.mastered if mastered is None else mastered,
        )

    def _record(self, session, mode, passed):
        memory = self._learning.error_memory(session.snippet.id)
        positions = set(session.error_positions)
        if session.free_input:
            expected = session.snippet.code.splitlines()
            actual = session.typed_text.splitlines()
            for line, text in enumerate(expected[: len(actual)]):
                typed_line = actual[line]
                for tag, start, _end, _other_start, _other_end in difflib.SequenceMatcher(
                    None, text, typed_line, autojunk=False
                ).get_opcodes():
                    if tag != "equal":
                        if (
                            session.is_aborted
                            and line == len(actual) - 1
                            and tag == "delete"
                            and start >= len(typed_line)
                        ):
                            continue
                        positions.add((line, min(start, max(0, len(text) - 1))))
        memory.clear_lines(session.completed_drill_lines)
        memory.register_attempt(
            (line, col) for line, col in positions if line not in session.completed_drill_lines
        )
        self._learning.save_error_memory(session.snippet.id, memory)
        metrics = session.get_metrics()
        self._learning.record(
            HistoryRecord(
                session.snippet.id,
                mode,
                session.snippet.progress.stage,
                passed,
                session.is_aborted,
                metrics.wpm,
                metrics.cpm,
                metrics.accuracy,
                metrics.duration_ms,
                session.strikes,
                session.errors,
                self._clock.now().isoformat(),
            )
        )

    def complete(self, command: CompleteRep) -> ResultView:
        if command.session_id in self._results:
            return self._results[command.session_id]
        session, mode, _mask = self._sessions[command.session_id]
        if mode == "repetition":
            raise ValueError("Повторение завершается оценкой")
        session.finish(command.abort)
        snippet = self._library.snippet(session.snippet.id)
        if (
            snippet.code,
            snippet.progress.stage,
            snippet.progress.attempt,
            snippet.progress.mastered,
        ) != (
            session.snippet.code,
            session.snippet.progress.stage,
            session.snippet.progress.attempt,
            session.snippet.progress.mastered,
        ):
            raise ValueError("Прогресс изменился: откройте упражнение заново")
        with self._uow:
            verdict = session.fail_rule.evaluate(session)
            passed, reason = verdict.passed, verdict.reason
            mastered = False
            if passed:
                snippet.progress.register_pass(verdict)
                mastered = snippet.progress.mastered
                if mastered:
                    self._repetition.save_card(
                        RepetitionCard.new(
                            snippet.id,
                            repetition_settings(self._profile),
                            self._clock.now(),
                        )
                    )
                    snippet.progress.reset_for_repetition()
            else:
                snippet.progress.register_fail()
            self._learning.save_progress(snippet)
            self._record(session, mode, passed)
            self._repetition.save_snippet_time(
                snippet.id,
                session.get_metrics().duration_ms / 1000,
                self._clock.now(),
            )
        result = self._result(snippet, session, passed, reason, mastered)
        self._results[command.session_id] = result
        return result
