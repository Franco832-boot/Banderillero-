"""Configuración local del instrumento, independiente de la sesión de vuelo."""
from dataclasses import asdict
import json
import os
from pathlib import Path
from tempfile import NamedTemporaryFile

from patterns import Pattern
from setup_menu import DEFAULT_FIELDS, FIELD_OPTIONS, Settings


def config_dir():
    return Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config") / "litestar"


def save(path, settings, knob, flown):
    path.parent.mkdir(parents=True, exist_ok=True)
    values = asdict(settings)
    values["pattern"] = settings.pattern.value
    with NamedTemporaryFile("w", dir=path.parent, delete=False) as stream:
        json.dump(dict(settings=values, knob=knob, flown=flown), stream)
    os.replace(stream.name, path)


def load(path):
    try:
        data = json.loads(path.read_text())
        values = data["settings"]
        if isinstance(values["pattern"], str):
            old_patterns = {"RC_TRK": Pattern.RACETRACK, "Squeeze": Pattern.SQUEEZE,
                            "RV_TRK": Pattern.REVERSE}
            values["pattern"] = old_patterns.get(values["pattern"], Pattern.BACK)
            values["sensitivity"] = 4
            if tuple(values["fields"]) == ("SwthNum", "Speed", "AcftHdg", "X-Track"):
                values["fields"] = DEFAULT_FIELDS
        else:
            values["pattern"] = Pattern(values["pattern"])
        values["fields"] = tuple(values["fields"])
        settings = Settings(**values)
        ranges = ((settings.width_tenths, 1, 9999),
                  (settings.sensitivity, 1, 7), (data["knob"], 1, 100))
        if settings.dim is not None:
            ranges += ((settings.dim, 1, 100),)
        if any(type(n) is not int or not lo <= n <= hi for n, lo, hi in ranges):
            raise ValueError
        if (settings.units not in ("ft", "m") or settings.width_unit not in ("ft", "m")
                or round(settings.display_length(settings.width) * 10) > 9999
                or len(settings.fields) != 4 or any(f not in opts for f, opts in zip(settings.fields, FIELD_OPTIONS))
                or type(data["flown"]) is not bool):
            raise ValueError
        return settings, data["knob"], data["flown"]
    except (ValueError, KeyError, TypeError, OSError):
        return Settings(), 85, False
