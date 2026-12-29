"""Menú y ajustes del controlador LiteStar III, sin código gráfico."""

from dataclasses import dataclass
from enum import Enum, auto

from patterns import Pattern

DISPLAY_ITEMS = ("Disp 1", "Disp 2", "Disp 3", "Disp 4")
MAIN_ITEMS = ("SWidth", "Patrn", "Dim", *DISPLAY_ITEMS, "LBar")
OUTER_FIELDS = (
    "SwthNum", "X-Track", "Blank", "GPS Alt", "NumSats", "HDOP", "A/B Hdg",
    "Time", "Dst2Mrk", "Hectare", "AcftHdg", "Speed",
)
INNER_FIELDS = tuple(field for field in OUTER_FIELDS if field not in ("X-Track", "GPS Alt", "Dst2Mrk"))
FIELD_OPTIONS = (OUTER_FIELDS, INNER_FIELDS, INNER_FIELDS, OUTER_FIELDS)
DEFAULT_FIELDS = ("SwthNum", "Speed", "AcftHdg", "X-Track")
PATTERNS = tuple(Pattern)


class MenuAction(Enum):
    START_NEW = auto()
    START_OLD = auto()


@dataclass
class Settings:
    width_tenths: int = 180
    pattern: Pattern = Pattern.BACK_RIGHT
    dim: int | None = None
    sensitivity: int = 3
    fields: tuple[str, ...] = DEFAULT_FIELDS

    @property
    def width(self) -> float:
        return self.width_tenths / 10


class SetupMenu:
    def __init__(self):
        self.settings = Settings()
        self.index = 0
        self.job_choice: str | None = None
        self.confirmed: set[str] = set()

    @property
    def item(self) -> str:
        return "Job" if self.job_choice is not None else MAIN_ITEMS[self.index]

    @property
    def value(self) -> str:
        settings = self.settings
        match self.item:
            case "Job":
                return self.job_choice
            case "SWidth":
                return f"{settings.width:.1f}"
            case "Patrn":
                return settings.pattern.value
            case "Dim":
                return "UseKnob" if settings.dim is None else f"{settings.dim}%"
            case "LBar":
                return f"Sens {settings.sensitivity}"
            case item:
                return settings.fields[DISPLAY_ITEMS.index(item)]

    def open_job_choice(self) -> None:
        self.job_choice = "New Job"

    def next(self) -> None:
        if self.job_choice is None:
            self.confirmed.add(self.item)
            self.index = (self.index + 1) % len(MAIN_ITEMS)

    def select(self, increment: int) -> None:
        """SELECT arriba (+1) o abajo (−1)."""
        settings = self.settings
        match self.item:
            case "Job":
                self.job_choice = "Old Job" if self.job_choice == "New Job" else "New Job"
            case "SWidth":
                settings.width_tenths = min(9999, max(20, settings.width_tenths + increment))
            case "Patrn":
                settings.pattern = PATTERNS[(PATTERNS.index(settings.pattern) - increment) % len(PATTERNS)]
            case "Dim":
                level = (101 if settings.dim is None else settings.dim) + increment
                settings.dim = None if level >= 101 else max(1, level)
            case "LBar":
                settings.sensitivity = min(10, max(1, settings.sensitivity + increment))
            case item:
                index = DISPLAY_ITEMS.index(item)
                options = FIELD_OPTIONS[index]
                fields = list(settings.fields)
                fields[index] = options[(options.index(fields[index]) - increment) % len(options)]
                settings.fields = tuple(fields)

    def enter(self) -> MenuAction | None:
        if self.job_choice is not None:
            old_job = self.job_choice == "Old Job"
            self.job_choice = None
            if old_job:
                return MenuAction.START_OLD
            self.index = 0
            self.confirmed.clear()
            return None

        self.confirmed.add(self.item)
        for required in ("SWidth", "Patrn"):
            if required not in self.confirmed:
                self.index = MAIN_ITEMS.index(required)
                return None
        return MenuAction.START_NEW
