"""Estado del simulador: trabajo activo, mandos de cabina y salida a la barra."""

from dataclasses import dataclass
from datetime import datetime
from time import monotonic
from enum import Enum, auto

from guidance import Line, Position, Reading, heading_error, led_levels
from patterns import Pattern, PatternPlan, nearest_axis
from setup_menu import SetupMenu


class Mode(Enum):
    SETUP = "Setup"
    GUIDANCE = "Guidance"


class State(Enum):
    SETUP = auto()
    SELECT = auto()
    WAIT_A = auto()
    WAIT_B = auto()
    WAIT_C = auto()
    ACTIVE = auto()
    RETURN = auto()
    DONE = auto()
    GPS_LOST = auto()


class MarkMenu(Enum):
    SET = auto()
    SAVED = auto()
    CANCEL = auto()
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
    arrival_flash: bool = False


class LiteStar:
    def __init__(self, clock=monotonic, *, practice=False):
        self.practice = practice
        self.clock = clock
        self.menu = SetupMenu()
        self.knob = 85
        self.sample: Sample | None = Sample()
        self._clear_job()
        self.phase = State.SETUP
        self.setup_return = State.WAIT_A

    @property
    def brightness(self) -> int:
        dim = self.menu.settings.dim
        return self.knob if dim is None else dim

    @property
    def pending_point(self) -> str | None:
        return {State.WAIT_A: "A", State.WAIT_B: "B", State.WAIT_C: "C"}.get(self.phase)

    @property
    def state(self):
        if self.phase is not State.SETUP and self.sample is None:
            return State.GPS_LOST
        return State.RETURN if self.returning else self.phase

    @property
    def mode(self):
        return Mode.SETUP if self.phase is State.SETUP else Mode.GUIDANCE

    @property
    def swath(self):
        return self.plan.swath(self.index) if self.plan is not None else None

    def _clear_job(self) -> None:
        self.a: Position | None = None
        self.line: Line | None = None
        self.plan: PatternPlan | None = None
        self.direction = 1
        self.index = 0
        self.mark: Position | None = None
        self.mark_menu: MarkMenu | None = None
        self.returning = False
        self.arrived = False
        self.flash_until = 0.0
        self.spray = False
        self.area = 0.0  # m²
        self.sprayed_swaths: set[int] = set()
        self.current_sprayed = False
        self.double_spray = False

    def press_menu(self) -> None:
        if self.mode is Mode.SETUP:
            if self.menu.back():
                self.phase = self.setup_return
        elif self.mark_menu is None and not self.returning:
            if self.phase in (State.SELECT, State.WAIT_A):
                self.setup_return = self.phase
                self.menu.begin()
                self.phase = State.SETUP
            else:
                self.phase = State.SELECT

    def press_enter(self):
        if self.mode is Mode.SETUP:
            if self.menu.enter():
                self._clear_job()
                self.phase = self.setup_return
                return True
        elif self.sample is not None and self.phase != State.SELECT:
            self.swath_advance()
        return False

    def select(self, increment: int) -> None:
        if self.mode is Mode.SETUP:
            self.menu.select(increment)
        elif self.phase == State.SELECT:
            self._clear_job()
            self.phase = State.WAIT_A
        elif (self.state == State.ACTIVE and self.mark_menu is None
              and self.plan.pattern != Pattern.AUTO):
            self.direction *= -1

    def update_sample(self, sample: Sample) -> None:
        line_changed = False
        if self.phase == State.ACTIVE and self.plan.pattern == Pattern.AUTO and not self.returning:
            axis = nearest_axis(self.line.cross_track(sample.position), self.menu.settings.width)
            line_changed = axis != self.index
            self._select_line(axis)
        if self.sample is not None and self.phase not in (State.SETUP, State.SELECT) and self.spray:
            distance = self.sample.position.distance_to(sample.position)
            self.area += distance * self.menu.settings.width
            if distance and not line_changed and (self.swath is not None or self.pending_point == "B"):
                self.current_sprayed = True
        self.sample = sample
        if self.returning and not self.arrived and sample.position.distance_to(self.mark) <= 1:
            self.arrived = True
            self.flash_until = self.clock() + 0.35

    def invalidate_sample(self) -> None:
        self.sample = None

    def swath_advance(self) -> None:
        if self.phase in (State.SETUP, State.SELECT):
            return
        if self.state is State.GPS_LOST:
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
                self.phase = State.WAIT_B
            case "B":
                self.line = Line(self.a, position)
                self.phase = State.WAIT_C
                if not settings.pattern.needs_c:
                    self.phase = State.ACTIVE
                    self.plan = PatternPlan.build(settings.pattern, settings.width)
            case "C":
                self.plan = PatternPlan.build(settings.pattern, settings.width, self.line.cross_track(position))
                self.phase = State.ACTIVE
            case None:
                self._move_swath(self.direction)

    def swath_decrement(self) -> None:
        if self.state in (State.ACTIVE, State.DONE) and self.mark_menu is None:
            self._move_swath(-1)

    def _move_swath(self, increment: int) -> None:
        if self.plan is None or self.plan.pattern == Pattern.AUTO:
            return
        target = self.index + increment
        if self.plan.pattern.needs_c:
            target = max(0, target)
        self._select_line(target)

    def _select_line(self, index):
        if index == self.index:
            return
        if self.current_sprayed:
            self.sprayed_swaths.add(self.swath.offset)
        self.index = index
        self.current_sprayed = False
        self.double_spray = self.spray and self.swath.offset in self.sprayed_swaths

    def toggle_spray(self) -> None:
        self.set_spray(not self.spray)

    def set_spray(self, enabled: bool) -> None:
        if self.mode is Mode.GUIDANCE:
            self.spray = enabled
            if self.spray and self.swath and self.swath.offset in self.sprayed_swaths:
                self.double_spray = True

    def manual_mark(self) -> None:
        if self.phase in (State.SETUP, State.SELECT) or self.sample is None:
            return
        if self.mark_menu in (MarkMenu.SET, MarkMenu.RETURN):
            self.mark = self.sample.position
            self.mark_menu = MarkMenu.SAVED
            self.returning = False
        elif self.mark_menu is None:
            self.mark_menu = MarkMenu.SET if self.mark is None else MarkMenu.RETURN

    def _confirm_mark(self) -> None:
        if self.mark_menu is MarkMenu.RETURN:
            if self.returning:
                self.mark_menu = MarkMenu.CANCEL
                return
            self.returning = True
            self.arrived = False
            self.update_sample(self.sample)
        else:
            self.returning = False
        self.mark_menu = None

    def bar_state(self, now: datetime | None = None) -> BarState:
        if self.mode is Mode.SETUP:
            return BarState((self.menu.label, "", "", self.menu.value))
        if self.sample is None:
            return BarState(("NO DATA", "", "", ""))
        if self.phase == State.SELECT:
            return BarState(("Select", "", "", ""))
        if self.mark_menu is not None:
            title = {MarkMenu.SET: "Set Mark", MarkMenu.SAVED: "Marked", MarkMenu.RETURN: "RetMark", MarkMenu.CANCEL: "RetMark"}[self.mark_menu]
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
        elif swath is not None or point == "C":
            if swath is None:
                axis = nearest_axis(self.line.cross_track(position), settings.width)
                reverse = abs(heading_error(self.line.course, sample.course)) > 90
            else:
                axis = swath.offset
                reverse = swath.reverse
                if self.plan.pattern == Pattern.AUTO:
                    reverse = abs(heading_error(self.line.course, sample.course)) > 90
            reading = self.line.guide(position, heading, axis * settings.width, settings.width,
                                      reverse, track=sample.track, path_angle=self.practice)

        swath_number = "----"
        if swath is not None:
            swath_number = str(swath.number) + ("." if self.direction < 0 else "")
        cross_track = "----"
        if reading is not None and not self.returning:
            distance = round(settings.display_length(abs(reading.lateral)), 1)
            side = ("L" if reading.lateral < 0 else "R") if distance else ""
            cross_track = f"{side}{distance:.1f}"
        mark_distance = "----" if self.mark is None else f"{settings.display_length(position.distance_to(self.mark)):.1f}"
        imperial = settings.units == "ft"
        values = {
            "SwthNum": swath_number,
            "X-Track": cross_track,
            "Blank": "",
            "GPS Alt": "----" if sample.altitude_m is None else f"{settings.display_length(sample.altitude_m):.0f}",
            "NumSats": "----",
            "HDOP": "----",
            "A/B Hdg": "----" if self.line is None else f"{round(self.line.course) % 360:03d}",
            "Time": (now or datetime.now()).strftime("%H:%M"),
            "Dst2Mrk": mark_distance,
            "Hectare": f"{self.area / (4046.8564224 if imperial else 10000):.2f}",
            "AcftHdg": f"{round(heading) % 360:03d}",
            "Speed": f"{round(sample.speed / 1.609344 if imperial else sample.speed):03d}",
        }
        fields = [values[field] for field in settings.fields]
        if self.returning:
            fields[0] = "Mark"
            fields[3] = mark_distance
        elif self.double_spray and settings.pattern == Pattern.AUTO:
            fields[0] = "Spray"
        elif point == "C" and settings.pattern == Pattern.RACETRACK:
            fields[0], fields[3] = cross_track, str(axis)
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
            arrival_flash=self.returning and self.clock() < self.flash_until,
        )
