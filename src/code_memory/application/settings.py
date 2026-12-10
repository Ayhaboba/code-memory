from ..domain.entities import (
    Student,
)
from ..domain.fail_rules import AccuracyFailRule, StrikeFailRule
from ..domain.repetition import (
    RepetitionSettings,
)
from .dto import (
    SettingsView,
)
from .ports import (
    ProfileRepository,
    UnitOfWork,
)


def repetition_settings(profile: ProfileRepository) -> RepetitionSettings:
    def value(key, default):
        return float(profile.preference(key, default))

    return RepetitionSettings(
        value("repetition_initial_stability", 0.5),
        value("repetition_target", 0.7),
        value("repetition_min_hours", 1.0),
        value("repetition_hard", 1.2),
        value("repetition_good", 2.5),
        value("repetition_easy", 3.5),
        value("repetition_max_days", 365.0),
    )


class SettingsService:
    def __init__(self, profile: ProfileRepository, uow: UnitOfWork):
        self._profile, self._uow = profile, uow

    def get_settings(self) -> SettingsView:
        student = self._profile.student()
        rule = student.fail_rule
        return SettingsView(
            student.name,
            student.timezone,
            student.daily_goal_minutes,
            "accuracy" if isinstance(rule, AccuracyFailRule) else "strikes",
            rule.strike_limit or 3,
            rule.target if isinstance(rule, AccuracyFailRule) else 98.0,
            self._profile.preference("ui_theme", "light"),
            self._profile.preference("ui_language", "ru"),
            float(self._profile.preference("repetition_initial_stability", 0.5)),
            float(self._profile.preference("repetition_target", 0.7)),
            float(self._profile.preference("repetition_min_hours", 1.0)),
            float(self._profile.preference("repetition_hard", 1.2)),
            float(self._profile.preference("repetition_good", 2.5)),
            float(self._profile.preference("repetition_easy", 3.5)),
            float(self._profile.preference("repetition_max_days", 365.0)),
            int(self._profile.preference("task_limit_minutes", 30)),
        )

    def save(self, dto: SettingsView):
        if dto.language not in ("ru", "en"):
            raise ValueError("Неизвестный язык")
        RepetitionSettings(
            dto.repetition_initial_stability,
            dto.repetition_target,
            dto.repetition_min_hours,
            dto.repetition_hard,
            dto.repetition_good,
            dto.repetition_easy,
            dto.repetition_max_days,
        )
        rule = (
            StrikeFailRule(dto.strikes)
            if dto.fail_mode == "strikes"
            else AccuracyFailRule(dto.accuracy)
        )
        student = Student(1, dto.name, dto.timezone, dto.daily_goal_minutes, rule)
        with self._uow:
            self._profile.save_student(student)
            for key, value in (
                ("ui_theme", dto.theme),
                ("ui_language", dto.language),
                ("repetition_initial_stability", dto.repetition_initial_stability),
                ("repetition_target", dto.repetition_target),
                ("repetition_min_hours", dto.repetition_min_hours),
                ("repetition_hard", dto.repetition_hard),
                ("repetition_good", dto.repetition_good),
                ("repetition_easy", dto.repetition_easy),
                ("repetition_max_days", dto.repetition_max_days),
                ("task_limit_minutes", dto.task_limit_minutes),
            ):
                self._profile.save_preference(key, value)

    def set_theme(self, key):
        with self._uow:
            self._profile.save_preference("ui_theme", key)
