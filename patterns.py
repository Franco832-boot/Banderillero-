"""Orden y geometría de las pasadas descritas en el capítulo 3 del manual."""

from dataclasses import dataclass
from enum import Enum
from itertools import zip_longest
from math import floor


class Pattern(Enum):
    BACK_RIGHT = "BK_BK R"
    EXPAND = "Expand"
    SQUEEZE = "Squeeze"
    REVERSE = "RV_TRK"
    QUICK = "QK_RTRK"
    RACETRACK = "RC_TRK"
    BACK_LEFT = "BK_BK L"

    @property
    def needs_c(self) -> bool:
        return self in (Pattern.RACETRACK, Pattern.QUICK, Pattern.REVERSE, Pattern.SQUEEZE)


@dataclass(frozen=True)
class Swath:
    number: int
    offset: int  # Múltiplo del ancho respecto a A→B, derecha positiva.
    reverse: bool


def alternate(first, second):
    return tuple(n for pair in zip_longest(first, second) for n in pair if n is not None)


@dataclass(frozen=True)
class PatternPlan:
    pattern: Pattern
    side: int
    order: tuple[int, ...] = ()
    edge: int = 0

    @classmethod
    def build(cls, pattern: Pattern, width: float, c_distance: float | None = None) -> "PatternPlan":
        if not pattern.needs_c:
            side = 1 if pattern is Pattern.BACK_RIGHT else -1
            return cls(pattern, side)
        if c_distance is None:
            raise ValueError("Este patrón requiere un punto C.")
        edge = floor(abs(c_distance) / width + 0.5 + 1e-9)
        if edge == 0:
            raise ValueError("Mueve C lateralmente para que corresponda a una pasada distinta de A–B.")
        side = 1 if c_distance > 0 else -1
        if pattern is Pattern.QUICK:
            return cls(pattern, side, alternate(range(1, edge + 1), range(edge + 1, 2 * edge + 1)), edge)
        if pattern is Pattern.REVERSE:
            return cls(pattern, side, alternate(range(1, edge + 2), range(edge + 2, 2 * edge + 2)), edge)

        count = edge + 1
        middle = (count + 1) // 2
        if pattern is Pattern.SQUEEZE:
            order = alternate(range(1, middle + 1), range(count, middle, -1))
        else:
            order = (1, count, *alternate(range(2, middle + 1), range(middle + 1, count)))
        return cls(pattern, side, order, edge)

    @property
    def size(self) -> int | None:
        if self.pattern.needs_c and self.pattern is not Pattern.QUICK:
            return len(self.order)
        return None

    def swath(self, index: int) -> Swath | None:
        if index < 0 or (self.size is not None and index >= self.size):
            return None
        number = self.order[index] if index < len(self.order) else index + 1
        offset = number - 1
        if self.pattern is Pattern.EXPAND:
            offset = ((index + 1) // 2) * (1 if index % 2 else -1)
        elif self.pattern is Pattern.REVERSE:
            offset = 1 - number if number <= self.edge + 1 else 2 * self.edge + 2 - number
        return Swath(number, self.side * offset, bool(index % 2))
