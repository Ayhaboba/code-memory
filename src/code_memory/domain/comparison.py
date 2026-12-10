from dataclasses import dataclass

from .values import normalize_code


@dataclass(frozen=True)
class SimilarityResult:
    exact: bool
    accuracy: float
    correct_chars: int
    total_chars: int
    extra_chars: int
    expected: str
    actual: str


class CodeComparator:
    def normalize(self, code: str) -> str:
        lines = [line.rstrip(" \t") for line in normalize_code(code).split("\n")]
        while lines and not lines[0]:
            lines.pop(0)
        while lines and not lines[-1]:
            lines.pop()
        return "\n".join(lines)

    def compare(self, original: str, typed: str) -> SimilarityResult:
        expected, actual = self.normalize(original), self.normalize(typed)
        left, right = expected.split("\n"), actual.split("\n")
        table = self._table(left, right)
        operations, row, column = [], 0, 0
        while row < len(left) and column < len(right):
            if left[row] == right[column]:
                operations.append(("=", left[row]))
                row, column = row + 1, column + 1
            elif table[row + 1][column] >= table[row][column + 1]:
                operations.append(("-", left[row]))
                row += 1
            else:
                operations.append(("+", right[column]))
                column += 1
        operations.extend(("-", line) for line in left[row:])
        operations.extend(("+", line) for line in right[column:])
        correct = total = extra = index = 0
        while index < len(operations):
            if operations[index][0] == "=":
                size = len(operations[index][1])
                total, correct, index = total + size, correct + size, index + 1
                continue
            missing, added = [], []
            while index < len(operations) and operations[index][0] != "=":
                operation, text = operations[index]
                (missing if operation == "-" else added).append(text)
                index += 1
            pairs = min(len(missing), len(added))
            for pair in range(pairs):
                matched = self._character_lcs(missing[pair], added[pair])
                total += len(missing[pair])
                correct += matched
                extra += len(added[pair]) - matched
            total += sum(len(line) for line in missing[pairs:])
            extra += sum(len(line) for line in added[pairs:])
        accuracy = correct / total * 100 if total else 0.0
        return SimilarityResult(
            expected == actual, accuracy, correct, total, extra, expected, actual
        )

    def _table(self, left, right):
        table = [[0] * (len(right) + 1) for _ in range(len(left) + 1)]
        for row in range(len(left) - 1, -1, -1):
            for column in range(len(right) - 1, -1, -1):
                table[row][column] = (
                    table[row + 1][column + 1] + 1
                    if left[row] == right[column]
                    else max(table[row + 1][column], table[row][column + 1])
                )
        return table

    def _character_lcs(self, left, right):
        previous = [0] * (len(right) + 1)
        for char in left:
            current = [0]
            for column, other in enumerate(right, 1):
                current.append(
                    previous[column - 1] + 1
                    if char == other
                    else max(previous[column], current[column - 1])
                )
            previous = current
        return previous[-1]
