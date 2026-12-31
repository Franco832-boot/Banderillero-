"""Geometría de pasadas e indicaciones de corrección en un plano local."""

from bisect import bisect_right
from dataclasses import dataclass
from math import atan2, copysign, degrees, hypot

LEDS_PER_SIDE = 15
LED_THRESHOLDS = {
    1: (.15,.30,.60,.90,1.20,1.50,1.80,2.10,2.40,2.70,3,6,9,12,15),
    2: (.30,.60,.90,1.20,2.40,3.60,4.80,6,9,12,15,18,24,30,45),
    3: (.60,1.20,1.80,2.40,3.60,4.80,6,7.50,10.50,15,21,28.50,37.50,48,60),
    4: (.60,1.50,2.40,3.60,4.80,6,7.20,9,11.40,15,22.50,37.50,60,90,150),
    5: (.90,2.10,4.50,10.50,19.50,33,51,75,105,135,180,225,285,360,450),
    6: (1.50,3,4.50,6,7.50,9,10.50,15,22.50,30,45,75,120,240,450),
    7: (.90,1.80,2.70,3.60,7.20,14.40,28.80,75,120,165,210,255,300,345,390),
}
METERS_PER_FOOT = 0.3048
ANGLE_THRESHOLDS = (2, 5, 10, 15, 20, 30, 45, 60, 90, 180)


@dataclass(frozen=True)
class Position:
    east: float
    north: float

    def distance_to(self, other: "Position") -> float:
        return hypot(other.east - self.east, other.north - self.north)

    def bearing_to(self, other: "Position") -> float:
        return degrees(atan2(other.east - self.east, other.north - self.north)) % 360


@dataclass(frozen=True)
class Reading:
    lateral: float  # Corrección en metros, derecha positiva respecto del avión.
    angular: float  # Corrección de rumbo en grados, derecha positiva.


def heading_error(target: float, heading: float) -> float:
    return (target - heading + 180) % 360 - 180


@dataclass(frozen=True)
class Line:
    a: Position
    b: Position

    def __post_init__(self):
        if self.a == self.b:
            raise ValueError("Mueve la posición antes de fijar B. A y B deben ser distintos.")

    @property
    def course(self) -> float:
        return self.a.bearing_to(self.b)

    def cross_track(self, position: Position) -> float:
        """Distancia con signo a la derecha de la línea A→B."""
        east = self.b.east - self.a.east
        north = self.b.north - self.a.north
        return ((position.east - self.a.east) * north - (position.north - self.a.north) * east) / hypot(east, north)

    def guide(self, position: Position, heading: float, offset: float, width: float, reverse: bool,
              *, track: float | None = None, path_angle: bool = False) -> Reading:
        correction = offset - self.cross_track(position)
        # Proyectar un blanco dos anchos por delante sobre la pasada elegida.
        # En el rumbo recíproco también se invierte el lado del blanco.
        intercept = self.course + 180 * reverse
        if not path_angle:
            direction = -1 if reverse else 1
            intercept += degrees(atan2(direction * correction, 2 * width))
        facing_reverse = abs(heading_error(self.course, heading)) > 90
        motion = heading if track is None else track
        return Reading(-correction if facing_reverse else correction, heading_error(intercept, motion))


def led_levels(reading: Reading, sensitivity: int) -> tuple[int, int]:
    lateral = bisect_right(LED_THRESHOLDS[sensitivity], abs(reading.lateral))
    # Mantener la graduación visual anterior de la fila angular.
    turn = round(bisect_right(ANGLE_THRESHOLDS, abs(reading.angular)) * LEDS_PER_SIDE / len(ANGLE_THRESHOLDS))
    return int(copysign(lateral, reading.lateral)), int(copysign(turn, reading.angular))
