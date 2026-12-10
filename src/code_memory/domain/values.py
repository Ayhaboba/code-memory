from enum import StrEnum

MAX_STAGE = 3


STAGE_PERCENTS = {0: 0, 1: 35, 2: 75, 3: 100}


def normalize_code(code: str) -> str:
    return code.replace("\r\n", "\n").replace("\r", "\n")


class LearningStatus(StrEnum):
    NEW = "new"
    PROGRESS = "progress"
    LEARNED = "learned"


class CharacterState(StrEnum):
    UPCOMING = "upcoming"
    CORRECT = "correct"
    WRONG = "wrong"
    CURRENT = "current"
    MASKED = "masked"
    MASKED_REVEALED = "masked_revealed"
