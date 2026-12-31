"""Mandos para Debian/X11 y joystick Linux. El teclado no intercepta los eventos."""
import ctypes as c
import json
import os
from pathlib import Path
import struct
from time import monotonic

KEYS = dict(F5="advance", F6="decrement", F7="mark", F8="spray_on", F9="spray_off")
BUTTONS = {"0": "advance", "1": "decrement", "2": "mark", "3": "spray_switch"}
ACTIONS = {*KEYS.values(), "spray_switch", "spray_toggle"}
EVENT = struct.Struct("=IhBB")


def bindings(path):
    raw = json.loads(path.read_text()) if path.exists() else {}
    keys = raw.get("keys", KEYS)
    buttons = raw.get("buttons", BUTTONS)
    if not all(action in ACTIONS for action in (*keys.values(), *buttons.values())):
        raise ValueError("Acción desconocida en controls.json")
    return keys, {int(n): action for n, action in buttons.items()}, Path(raw.get("joystick", "/dev/input/js0"))


def command(action, pressed):
    if action == "spray_switch":
        return "spray_on" if pressed else "spray_off"
    return action if pressed else None


class Keyboard:
    def __init__(self, keys):
        self.lib = c.CDLL("libX11.so.6")
        for name, args, result in (
            ("XOpenDisplay", [c.c_char_p], c.c_void_p),
            ("XStringToKeysym", [c.c_char_p], c.c_ulong),
            ("XKeysymToKeycode", [c.c_void_p, c.c_ulong], c.c_uint),
            ("XQueryKeymap", [c.c_void_p, c.c_char_p], c.c_int),
            ("XCloseDisplay", [c.c_void_p], c.c_int),
        ):
            function = getattr(self.lib, name)
            function.argtypes = args
            function.restype = result
        self.display = self.lib.XOpenDisplay(None)
        if not self.display:
            raise OSError("Teclado global requiere X11")
        self.codes = {}
        for key, action in keys.items():
            symbol = self.lib.XStringToKeysym(key.encode())
            code = self.lib.XKeysymToKeycode(self.display, symbol)
            if not code:
                self.close()
                raise ValueError(f"Tecla X11 desconocida: {key}")
            self.codes[code] = action
        self.down = self.pressed()

    def pressed(self):
        bits = c.create_string_buffer(32)
        self.lib.XQueryKeymap(self.display, bits)
        return {code for code in self.codes if bits.raw[code // 8] & (1 << (code % 8))}

    def poll(self):
        down = self.pressed()
        events = [(self.codes[code], code in down) for code in sorted(self.down ^ down)]
        self.down = down
        return events

    def close(self):
        if self.display:
            self.lib.XCloseDisplay(self.display)
            self.display = None


class Joystick:
    def __init__(self, path, buttons):
        self.path = path
        self.buttons = buttons
        self.fd = None
        self.retry_at = 0

    def poll(self):
        events = []
        try:
            if self.fd is None:
                if os.name == "nt" or monotonic() < self.retry_at:
                    return events
                self.retry_at = monotonic() + 2
                self.fd = os.open(self.path, os.O_RDONLY | os.O_NONBLOCK)
            for _ in range(128):
                data = os.read(self.fd, EVENT.size)
                if len(data) != EVENT.size:
                    raise OSError("Joystick desconectado")
                _, value, kind, button = EVENT.unpack(data)
                action = self.buttons.get(button)
                if action and (kind == 1 or (kind == 129 and action == "spray_switch")):
                    events.append((action, bool(value)))
        except BlockingIOError:
            pass
        except OSError:
            self.close()
        return events

    def close(self):
        if self.fd is not None:
            os.close(self.fd)
            self.fd = None
