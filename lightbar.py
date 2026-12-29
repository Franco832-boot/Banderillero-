"""Vista del banderillero L7; los mandos viven en el controlador."""

import tkinter as tk
from tkinter import font

from device import BarState
from guidance import LEDS_PER_SIDE

CASE_WIDTH = 854
CASE_HEIGHT = 128
LENS = "#232529"
RED = "#ff4d4f"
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
        self.digit_family = font.nametofont("TkFixedFont", root=self).actual("family")
        self.label_family = font.nametofont("TkDefaultFont", root=self).actual("family")
        self.state = BarState()
        self.brightness = 85
        self.phase = True
        self.digits = ()
        self.bind("<Configure>", self._draw)

    def _draw(self, event):
        self.delete("all")
        scale = min(event.width / CASE_WIDTH, event.height / CASE_HEIGHT)

        self.create_polygon(16, 6, 838, 6, 852, 20, 852, 109, 838, 122, 16, 122, 2, 109, 2, 20,
                            fill="#111318", outline="#52555c")
        self.create_line(18, 11, 836, 11, fill="#6a6d74")
        self.create_rectangle(24, 20, 830, 108, fill="#0a0b0e", outline="#30333a")
        for x in (14, 840):
            for y in (30, 98):
                self.create_oval(x - 3, y - 3, x + 3, y + 3, fill="#2b2e34", outline="#090a0b")
                self.create_line(x - 2, y + 1, x + 2, y - 1, fill="#0b0c0e")

        self.create_text(39, 36, text="L7", fill="#afb4bc", anchor="w",
                         font=(self.label_family, -max(1, round(13 * scale)), "bold"))
        self.digits = tuple(
            self.create_text(x, 65, fill=RED, font=(self.digit_family, -max(1, round(24 * scale)), "bold"))
            for x in (132, 302, 552, 722)
        )
        self.upper = self._row(35)
        self.lower = self._row(94)
        center = CASE_WIDTH / 2
        self.center = tuple(self._led(center, y, 4) for y in (35, 65, 94))
        self.spray = (self._led(43, 94, 4), self._led(811, 94, 4))
        self.scale("all", 0, 0, scale, scale)
        self.move("all", (event.width - CASE_WIDTH * scale) / 2, (event.height - CASE_HEIGHT * scale) / 2)
        self._render()

    def _led(self, x, y, radius):
        return self.create_oval(x - radius, y - radius, x + radius, y + radius,
                                fill=LENS, outline="#14161a")

    def _row(self, y):
        center = CASE_WIDTH / 2
        left = tuple(self._led(center - index * 19, y, 4) for index in range(1, LEDS_PER_SIDE + 1))
        right = tuple(self._led(center + index * 19, y, 4) for index in range(1, LEDS_PER_SIDE + 1))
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
        for item, value in zip(self.digits, state.fields):
            self.itemconfigure(item, text=value, fill=red)

        upper = (max(0, -state.upper), max(0, state.upper))
        lower = (max(0, -state.lower), max(0, state.lower))
        if state.flash_upper:
            upper = (LEDS_PER_SIDE, LEDS_PER_SIDE) if self.phase else (0, 0)
        if state.full_turn:
            lower = (LEDS_PER_SIDE, LEDS_PER_SIDE)
        for row, levels in ((self.upper, upper), (self.lower, lower)):
            for leds, count, color in zip(row, levels, (red, green)):
                for index, led in enumerate(leds):
                    self.itemconfigure(led, fill=color if index < count else LENS)

        for index, led in enumerate(self.center):
            color = yellow if state.aligned else LENS
            if index == 0 and state.setting_b:
                color = green
            self.itemconfigure(led, fill=color)
        for led in self.spray:
            self.itemconfigure(led, fill=blue if state.spray else LENS)
