"""Menú y ajustes del controlador LiteStar III, sin código gráfico."""

from dataclasses import dataclass, replace

from guidance import METERS_PER_FOOT
from patterns import Pattern

DISPLAY_ITEMS = ("Disp 1", "Disp 2", "Disp 3", "Disp 4")
MAIN_ITEMS = ("Patrn", "SWidth", "Units", "LBar")
PATTERN_LABELS = ("CL", "bb", "RT", "SO", "RRT", "bb1")
SENSITIVITIES = ("9ND", "A,R9", "RO 1", "RO 2", "FORE", "SURV", "DSAT")
OUTER_FIELDS = (
    "SwthNum", "X-Track", "Blank", "GPS Alt", "NumSats", "HDOP", "A/B Hdg",
    "Time", "Dst2Mrk", "Hectare", "AcftHdg", "Speed",
)
INNER_FIELDS = tuple(field for field in OUTER_FIELDS if field not in ("X-Track", "GPS Alt", "Dst2Mrk"))
FIELD_OPTIONS = (OUTER_FIELDS, INNER_FIELDS, INNER_FIELDS, OUTER_FIELDS)
DEFAULT_FIELDS = ("X-Track", "Speed", "AcftHdg", "SwthNum")
PATTERNS = tuple(Pattern)


@dataclass
class Settings:
    width_tenths: int = 180
    pattern: Pattern = Pattern.BACK
    dim: int | None = None
    sensitivity: int = 4
    fields: tuple[str, ...] = DEFAULT_FIELDS

    units: str = "m"
    width_unit: str = "m"  # Unidad de la última edición, para conservar la longitud física.

    def display_length(self, meters: float) -> float:
        return meters / METERS_PER_FOOT if self.units == "ft" else meters

    @property
    def width(self) -> float:
        return self.width_tenths / 10 * (METERS_PER_FOOT if self.width_unit == "ft" else 1)


class SetupMenu:
    def __init__(self):
        self.saved = Settings()
        self.begin()

    def begin(self):
        self.settings = replace(self.saved)
        self.index = 0
        self.digit = 1
        self.diagnostic = False

    @property
    def item(self):
        return "Diagnostic" if self.diagnostic else MAIN_ITEMS[self.index]

    @property
    def label(self):
        match self.item:
            case "Patrn": return f"P {int(self.settings.pattern)}"
            case "SWidth": return f"S {self.digit}"
            case "Units": return "U 1" if self.settings.units == "ft" else "U 2"
            case "LBar": return f"L {self.settings.sensitivity}"
            case _: return ""

    @property
    def value(self):
        s = self.settings
        match self.item:
            case "Patrn": return PATTERN_LABELS[s.pattern]
            case "SWidth": return f"{s.display_length(s.width):.1f}"
            case "Units": return "Ft" if s.units == "ft" else "NN"
            case "LBar": return SENSITIVITIES[s.sensitivity - 1]
            case _: return ""

    def menu_up(self):
        if self.item == "SWidth":
            self.digit = self.digit % 4 + 1
        elif self.item == "LBar":
            self.diagnostic = True

    def back(self):
        if self.diagnostic:
            self.diagnostic = False
        elif self.index:
            self.index -= 1
        else:
            self.begin()
            return True
        return False

    def select(self, increment):
        s = self.settings
        match self.item:
            case "Patrn":
                s.pattern = Pattern((s.pattern + increment) % len(Pattern))
            case "SWidth":
                number = round(s.display_length(s.width) * 10)
                place = 10 ** (4 - self.digit)
                old = number // place % 10
                s.width_tenths = number + ((old + increment) % 10 - old) * place
                s.width_unit = s.units
            case "Units":
                if s.units == "m" and round(s.width / METERS_PER_FOOT * 10) > 9999:
                    raise ValueError("El ancho en pies excede las cuatro cifras del visor.")
                s.units = "ft" if s.units == "m" else "m"
            case "LBar":
                s.sensitivity = (s.sensitivity - 1 + increment) % 7 + 1

    def enter(self):
        if self.diagnostic:
            return False
        if self.item == "SWidth" and self.settings.width <= 0:
            raise ValueError("Se necesita un ancho mayor que cero.")
        if self.item == "LBar":
            self.saved = replace(self.settings)
            return True
        self.index += 1
        return False
