from dataclasses import dataclass


@dataclass
class ErrorHotspot:
    line: int
    column: int
    attempts: int = 0

    @property
    def pending(self):
        return self.attempts >= 3


class ErrorMemory:
    def __init__(self, hotspots=()):
        self.hotspots = list(hotspots)

    def register_attempt(self, positions):
        touched = set()
        for line, column in sorted(set(positions)):
            candidates = [
                spot
                for spot in self.hotspots
                if spot.line == line and abs(spot.column - column) <= 2
            ]
            spot = (
                min(candidates, key=lambda item: abs(item.column - column)) if candidates else None
            )
            if spot is None:
                spot = ErrorHotspot(line, column)
                self.hotspots.append(spot)
            identity = id(spot)
            if identity not in touched:
                spot.attempts += 1
                touched.add(identity)

    def clear_lines(self, lines):
        self.hotspots = [spot for spot in self.hotspots if spot.line not in lines]


class LineDrill:
    def __init__(self, line, start, text):
        self.line, self.start, self.text = line, start, text
        self.clean_repetitions = 0
        self.dirty = False

    def register_error(self):
        self.dirty = True
        self.clean_repetitions = 0

    def complete_round(self):
        self.clean_repetitions = 0 if self.dirty else self.clean_repetitions + 1
        self.dirty = False
        return self.clean_repetitions == 3
