"""Vista del banderillero Satloc LiteStar original; los mandos viven en el controlador."""

import tkinter as tk
from segments import draw_field

from device import BarState
from guidance import LEDS_PER_SIDE

CASE_WIDTH = 854
CASE_HEIGHT = 345
LAMPS_PER_HALF = 15
LENS = "#232529"
RED = "#ff3742"
IVORY = "#fff0c5"
GREEN = "#64ed8b"
YELLOW = "#ffcf53"
BLUE = "#59b8ff"


def dimmed(color: str, percent: int) -> str:
    """Reducir el brillo sin perder el color identificable de cada LED."""
    factor = (percent / 100) ** 0.5
    channels = (int(color[index:index + 2], 16) for index in (1, 3, 5))
    return "#" + "".join(f"{round(channel * factor):02x}" for channel in channels)


class Lightbar(tk.Canvas):
    def __init__(self, parent, background):
        super().__init__(parent, width=CASE_WIDTH, height=CASE_HEIGHT, background=background, highlightthickness=0)
        self.state = BarState()
        self.brightness = 85
        self.phase = True
        self.digits = ()
        self.bind("<Configure>", self._draw)

    def _draw(self, event):
        self.delete("all")
        scale = min(event.width / CASE_WIDTH, event.height / CASE_HEIGHT)

        # Dos ménsulas en L detrás de la carcasa, según la foto frontal.
        for x, direction in ((24, 1), (830, -1)):
            profile = [(0, 100), (64, 100), (64, 135), (22, 137),
                       (22, 196), (111, 196), (72, 306), (5, 306), (0, 295)]
            coordinates = [value for dx, y in profile for value in (x + direction * dx, y)]
            self.create_polygon(*coordinates, fill="#1b1c1b", outline="#41423e")
        self.create_rectangle(38, 13, 816, 122, fill="#171817", outline="#51534e", width=2)
        self.create_rectangle(65, 23, 789, 106, fill="#0b0c0b", outline="#343630")
        self.create_line(52, 115, 803, 115, fill="#4c4d47")
        for x in (52, 802):
            self.create_rectangle(x-8, 19, x+8, 111, fill="#20211f", outline="#101110")
        centers = (163, 691)
        for x in centers:
            self.create_rectangle(x-60, 34, x+60, 83, fill="#211917", outline="#424039")
        self.field_scale = scale
        self.digits = tuple((event.width/2 + (x-CASE_WIDTH/2)*scale,
                             (event.height-CASE_HEIGHT*scale)/2 + 48*scale) for x in centers)
        self._display_cache = None
        self.upper = self._row(40)
        self.lower = self._row(80)
        center = CASE_WIDTH / 2
        self.center = tuple(self._led(center, y, 4) for y in (40, 60, 80))
        self.spray = (self._led(226, 80, 4), self._led(628, 80, 4))
        self.scale("all", 0, 0, scale, scale)
        self.move("all", (event.width - CASE_WIDTH * scale) / 2, (event.height - CASE_HEIGHT * scale) / 2)
        self._render()

    def _led(self, x, y, radius):
        return self.create_oval(x - radius, y - radius, x + radius, y + radius,
                                fill=LENS, outline="#14161a")

    def _row(self, y):
        center = CASE_WIDTH / 2
        left = tuple(self._led(center - index * 13, y, 4) for index in range(1, LAMPS_PER_HALF + 1))
        right = tuple(self._led(center + index * 13, y, 4) for index in range(1, LAMPS_PER_HALF + 1))
        return left, right

    def show(self, state: BarState, brightness: int, phase: bool) -> None:
        phase = phase if state.flash_upper else True
        if (state, brightness, phase) == (self.state, self.brightness, self.phase):
            return
        self.state = state
        self.brightness = brightness
        self.phase = phase
        if self.digits:
            self._render()

    def _render(self):
        state = self.state
        red, green, yellow, blue = (dimmed(color, self.brightness) for color in (RED, GREEN, YELLOW, BLUE))
        fields = (state.fields[0], state.fields[-1])
        if self._display_cache != (fields, red):
            self.delete("characters")
            for (x, y), value in zip(self.digits, fields):
                draw_field(self, x, y, value, self.field_scale, red)
            self._display_cache = (fields, red)
        if state.arrival_flash:
            red, green, yellow, blue = "#ffcece", "#d2ffda", "#fffbd3", "#d8f4ff"

        upper = (max(0, -state.upper), max(0, state.upper))
        lower = (max(0, -state.lower), max(0, state.lower))
        if state.flash_upper:
            upper = (LEDS_PER_SIDE, LEDS_PER_SIDE) if self.phase else (0, 0)
        if state.full_turn:
            lower = (LEDS_PER_SIDE, LEDS_PER_SIDE)
        ivory = dimmed(IVORY, self.brightness) if not state.arrival_flash else "#ffffff"
        for row, levels, colors in ((self.upper, upper, (red, ivory)), (self.lower, lower, (ivory, ivory))):
            for leds, count, color in zip(row, levels, colors):
                for index, led in enumerate(leds):
                    self.itemconfigure(led, fill=color if index < count else LENS)

        for index, led in enumerate(self.center):
            color = yellow if state.aligned else LENS
            if index == 0 and state.setting_b:
                color = green
            self.itemconfigure(led, fill=color)
        for led in self.spray:
            self.itemconfigure(led, fill=blue if state.spray else LENS)
