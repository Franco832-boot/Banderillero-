"""Índice de vuelo, eje geométrico y numeración visible de los seis patrones."""
from dataclasses import dataclass
from enum import IntEnum
from math import floor


class Pattern(IntEnum):
    AUTO = 0
    BACK = 1
    RACETRACK = 2
    SQUEEZE = 3
    REVERSE = 4
    BACK_ONE = 5

    @property
    def needs_c(self):
        return self in (Pattern.RACETRACK, Pattern.SQUEEZE, Pattern.REVERSE)


def nearest_axis(distance, width):
    magnitude = floor(abs(distance) / width + 0.5)
    return -magnitude if distance < 0 else magnitude


@dataclass(frozen=True)
class Swath:
    number: int
    offset: int
    reverse: bool


@dataclass(frozen=True)
class PatternPlan:
    pattern: Pattern
    side: int = 1
    edge: int = 0

    @classmethod
    def build(cls, pattern, width, c_distance=None):
        if not pattern.needs_c:
            return cls(pattern)
        axis = nearest_axis(c_distance, width) if c_distance is not None else 0
        if not axis:
            raise ValueError("C debe corresponder a un eje distinto de A–B.")
        return cls(pattern, 1 if axis > 0 else -1, abs(axis))

    def swath(self, index):
        offset = index
        half = index // 2
        odd = bool(index % 2)
        if self.pattern == Pattern.REVERSE:
            if index <= 2 * self.edge:
                offset = self.edge - half if odd else -half
            else:
                offset = half + 1 if odd else -half
        elif self.pattern == Pattern.SQUEEZE and index <= self.edge:
            offset = self.edge - half if odd else half
        elif self.pattern == Pattern.RACETRACK and index <= self.edge:
            if index == 1:
                offset = self.edge
            elif odd:
                offset = (self.edge + 2) // 2 + half - 1
            else:
                offset = half
        offset *= self.side
        number = offset
        if self.pattern == Pattern.BACK_ONE:
            number += 1 if offset >= 0 else -1
        return Swath(number, offset, odd)
