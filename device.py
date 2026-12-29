"""Estado del simulador: trabajo activo, mandos de cabina y salida a la barra."""

from dataclasses import dataclass
from datetime import datetime
from enum import Enum, auto

from guidance import Line, Position, Reading, heading_error, led_levels
from patterns import PatternPlan
from setup_menu import SetupMenu


class Mode(Enum):
    SETUP = "Setup"
    GUIDANCE = "Guidance"


class MarkMenu(Enum):
    SET = auto()
    SAVED = auto()
    RETURN = auto()


@dataclass(frozen=True)
class Sample:
    position: Position = Position(0, 0)
    heading: float = 0
    speed: int = 0  # km/h
    track: float | None = None
    altitude_m: float | None = None

    @property
    def course(self) -> float:
        return self.heading if self.track is None else self.track


@dataclass(frozen=True)
class BarState:
    fields: tuple[str, str, str, str] = ("", "", "", "")
    upper: int = 0
    lower: int = 0
    aligned: bool = False
    setting_b: bool = False
    flash_upper: bool = False
    full_turn: bool = False
    spray: bool = False


class LiteStar:
    def __init__(self):
        self.menu = SetupMenu()
        self.knob = 85
        self.sample: Sample | None = Sample()
        self._clear_job()
        self.mode = Mode.SETUP

    @property
    def brightness(self) -> int:
        dim = self.menu.settings.dim
        return self.knob if dim is None else dim

    @property
    def pending_point(self) -> str | None:
        if self.a is None:
            return "A"
        if self.line is None:
            return "B"
        if self.plan is None:
            return "C"
        return None

    @property
    def swath(self):
        return self.plan.swath(self.index) if self.plan is not None else None

    def _clear_job(self) -> None:
        self.a: Position | None = None
        self.line: Line | None = None
        self.plan: PatternPlan | None = None
        self.index = 0
        self.mark: Position | None = None
        self.mark_menu: MarkMenu | None = None
        self.returning = False
        self.spray = False
        self.area = 0.0  # m²
        self.sprayed_swaths: set[int] = set()
        self.current_sprayed = False
        self.double_spray = False

    def press_menu(self) -> None:
        if self.mode is Mode.GUIDANCE:
            if self.mark_menu is not None or self.returning:
                return
            self.mode = Mode.SETUP
            self.menu.open_job_choice()
        else:
            self.menu.next()

    def press_enter(self) -> None:
        if self.mode is Mode.SETUP:
            if self.menu.enter() is not None:
                self._clear_job()
                self.mode = Mode.GUIDANCE
        elif self.mark_menu is not None or self.returning:
            self._confirm_mark()

    def select(self, increment: int) -> None:
        if self.mode is Mode.SETUP:
            self.menu.select(increment)

    def update_sample(self, sample: Sample) -> None:
        if self.sample is not None and self.mode is Mode.GUIDANCE and self.spray:
            distance = self.sample.position.distance_to(sample.position)
            self.area += distance * self.menu.settings.width
            if distance and (self.swath is not None or self.pending_point == "B"):
                self.current_sprayed = True
        self.sample = sample

    def invalidate_sample(self) -> None:
        self.sample = None

    def swath_advance(self) -> None:
        if self.mode is Mode.SETUP:
            return
        if self.mark_menu is not None or self.returning:
            self._confirm_mark()
            return
        if self.sample is None:
            return

        position = self.sample.position
        settings = self.menu.settings
        match self.pending_point:
            case "A":
                self.a = position
            case "B":
                self.line = Line(self.a, position)
                if not settings.pattern.needs_c:
                    self.plan = PatternPlan.build(settings.pattern, settings.width)
            case "C":
                self.plan = PatternPlan.build(settings.pattern, settings.width, self.line.cross_track(position))
            case None:
                self._move_swath(1)

    def swath_decrement(self) -> None:
        if self.mode is Mode.GUIDANCE and not (self.mark_menu or self.returning):
            self._move_swath(-1)

    def _move_swath(self, increment: int) -> None:
        if self.plan is None:
            return
        last = self.plan.size
        next_index = max(0, self.index + increment)
        if last is not None:
            next_index = min(next_index, last)  # El índice posterior a la última pasada muestra DONE.
        if next_index == self.index:
            return
        if self.current_sprayed:
            self.sprayed_swaths.add(self.index)
        self.index = next_index
        self.current_sprayed = False
        self.double_spray = self.spray and next_index in self.sprayed_swaths

    def toggle_spray(self) -> None:
        if self.mode is Mode.GUIDANCE:
            self.spray = not self.spray
            if self.spray and self.index in self.sprayed_swaths:
                self.double_spray = True

    def manual_mark(self) -> None:
        if self.mode is Mode.SETUP or self.sample is None:
            return
        if self.mark_menu in (MarkMenu.SET, MarkMenu.RETURN):
            self.mark = self.sample.position
            self.mark_menu = MarkMenu.SAVED
            self.returning = False
        elif self.mark_menu is None:
            self.mark_menu = MarkMenu.SET if self.mark is None else MarkMenu.RETURN

    def _confirm_mark(self) -> None:
        if self.mark_menu is MarkMenu.RETURN:
            self.returning = not self.returning
        else:
            self.returning = False
        self.mark_menu = None

    def bar_state(self, now: datetime | None = None) -> BarState:
        if self.mode is Mode.SETUP:
            return BarState((self.menu.item, "", "", self.menu.value))
        if self.sample is None:
            return BarState(("NO DATA", "", "", ""))
        if self.mark_menu is not None:
            title = {MarkMenu.SET: "Set Mark", MarkMenu.SAVED: "Marked", MarkMenu.RETURN: "RetMark"}[self.mark_menu]
            return BarState((title, "", "", ""), spray=self.spray)
        swath = self.swath
        point = self.pending_point
        if point is None and swath is None and not self.returning:
            return BarState(("DONE", "", "", ""))

        settings = self.menu.settings
        sample = self.sample
        position = sample.position
        heading = sample.heading
        reading = None
        if self.returning:
            angle = heading_error(position.bearing_to(self.mark), sample.course) if position != self.mark else 0
            reading = Reading(0, angle)
        elif swath is not None:
            reading = self.line.guide(position, heading, swath.offset * settings.width, settings.width,
                                      swath.reverse, track=sample.track)

        swath_number = "----"
        if swath is not None:
            side = swath.offset or self.plan.side
            swath_number = f"{'L' if side < 0 else 'R'}{swath.number}"
        cross_track = "----"
        if reading is not None and not self.returning:
            distance = round(abs(reading.lateral), 1)
            side = ("L" if reading.lateral < 0 else "R") if distance else ""
            cross_track = f"{side}{distance:.1f}"
        mark_distance = "----" if self.mark is None else f"{position.distance_to(self.mark):.1f}"
        values = {
            "SwthNum": swath_number,
            "X-Track": cross_track,
            "Blank": "",
            "GPS Alt": "----" if sample.altitude_m is None else f"{sample.altitude_m:.0f}",
            "NumSats": "----",
            "HDOP": "----",
            "A/B Hdg": "----" if self.line is None else f"{round(self.line.course) % 360:03d}",
            "Time": (now or datetime.now()).strftime("%H:%M"),
            "Dst2Mrk": mark_distance,
            "Hectare": f"{self.area / 10000:.2f}",
            "AcftHdg": f"{round(heading) % 360:03d}",
            "Speed": f"{sample.speed:03d}",
        }
        fields = [values[field] for field in settings.fields]
        if self.returning:
            fields[0] = "Mark"
            fields[3] = mark_distance
        elif point is not None:
            fields[0] = point
        upper, lower = (0, 0) if reading is None else led_levels(reading, settings.sensitivity)
        return BarState(
            tuple(fields), upper, lower,
            aligned=reading is not None and upper == lower == 0 and (
                not self.returning or position.distance_to(self.mark) <= 1
            ),
            setting_b=point == "B" and not self.returning,
            flash_upper=(point == "B" or self.double_spray) and not self.returning,
            full_turn=reading is not None and abs(reading.angular) == 180,
            spray=self.spray,
        )
