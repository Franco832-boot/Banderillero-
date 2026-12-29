"""Ventana Tkinter para el banderillero, el controlador y los mandos simulados."""

import argparse
import tkinter as tk
from tkinter import ttk

from device import LiteStar, MarkMenu, Mode, Sample
from flightgear import PORT, Connection, FlightGearReceiver, LocalProjection
from guidance import Position
from lightbar import Lightbar

BACKGROUND = "#1c1f24"
PANEL = "#121419"
BUTTON = "#252b35"
BORDER = "#4c586b"
TEXT = "#ebeff6"
MUTED = "#b3becd"
FOCUS = "#83c2ff"


class Simulator:
    def __init__(self, window: tk.Tk, *, flightgear: bool = False):
        self.window = window
        self.manual_device = LiteStar()
        self.live_device = LiteStar()
        self.live_device.invalidate_sample()
        self.live_source = tk.BooleanVar(window, flightgear)
        self.receiver: FlightGearReceiver | None = None
        self.projection: LocalProjection | None = None
        self.connection = tk.StringVar(window)
        self.east = tk.IntVar(window)
        self.north = tk.IntVar(window)
        self.heading = tk.IntVar(window)
        self.speed = tk.IntVar(window)
        self.knob = tk.IntVar(window, self.device.knob)
        self.status = tk.StringVar(window)
        self.phase = True
        self.error = ""

        window.title("LiteStar III · Simulador")
        window.configure(background=BACKGROUND)
        window.attributes("-topmost", True)
        window.resizable(True, False)
        window.minsize(650, 1)
        self._configure_styles()

        content = ttk.Frame(window, padding=(12, 10))
        content.pack(fill="both", expand=True)
        content.columnconfigure(0, weight=1)
        self.lightbar = Lightbar(content, BACKGROUND)
        self.lightbar.grid(row=0, column=0, sticky="ew")

        hardware = ttk.Frame(content)
        hardware.grid(row=1, column=0, sticky="ew", pady=(8, 0))
        hardware.columnconfigure(0, weight=1, uniform="hardware")
        hardware.columnconfigure(1, weight=1, uniform="hardware")
        self._build_controller(hardware)
        self._build_cockpit(hardware)

        ttk.Label(content, textvariable=self.status, style="Status.TLabel").grid(row=2, column=0, sticky="w", pady=(9, 7))
        source = ttk.Frame(content)
        source.grid(row=3, column=0, sticky="ew", pady=(0, 7))
        for name, live in (("Manual", False), ("FlightGear", True)):
            ttk.Radiobutton(source, text=name, variable=self.live_source, value=live,
                            command=self._change_source).pack(side="left", padx=(0, 8))
        ttk.Label(source, textvariable=self.connection, style="Status.TLabel").pack(side="left")
        footer = ttk.Frame(content)
        footer.grid(row=4, column=0, sticky="ew")
        self.test_toggle = ttk.Button(footer, text="▸ Panel de pruebas", command=self._toggle_tests)
        self.test_toggle.pack(side="left")
        ttk.Label(footer, text="SOLO PARA SIMULACIÓN", style="Status.TLabel").pack(side="right")
        self._build_tests(content)

        self._change_source()
        self._poll_flightgear()
        self._pulse()

    @property
    def device(self) -> LiteStar:
        return self.live_device if self.live_source.get() else self.manual_device

    def _configure_styles(self):
        style = ttk.Style(self.window)
        style.theme_use("clam")
        style.configure("TFrame", background=BACKGROUND)
        style.configure("TLabel", background=BACKGROUND, foreground=TEXT)
        style.configure("Status.TLabel", foreground=MUTED)
        style.configure("TRadiobutton", background=BACKGROUND, foreground=TEXT, indicatorbackground=BACKGROUND,
                        indicatorforeground=FOCUS, focuscolor=FOCUS)
        style.map("TRadiobutton", background=[("active", BUTTON)])
        style.configure("Panel.TFrame", background=PANEL)
        style.configure("Panel.TLabel", background=PANEL, foreground=MUTED)
        style.configure("Panel.TLabelframe", background=PANEL, bordercolor=BORDER, relief="solid")
        style.configure("Panel.TLabelframe.Label", background=BACKGROUND, foreground=TEXT)
        style.configure(
            "TButton", padding=(9, 6), background=BUTTON, foreground=TEXT,
            bordercolor=BORDER, lightcolor=BORDER, darkcolor=BUTTON, focuscolor=FOCUS,
        )
        style.map("TButton", background=[("pressed", "#4c6078"), ("active", "#344559")],
                  foreground=[("disabled", "#858d99")], bordercolor=[("focus", FOCUS)])

    def _controller_button(self, parent, label, command, row, column, repeat=False):
        # Tk Button permite mantener pulsado SELECT para recorrer valores continuos.
        button = tk.Button(
            parent, text=label, command=lambda: self._act(command), takefocus=True,
            background="#212c3c", activebackground="#374e69", foreground=FOCUS,
            activeforeground=TEXT, highlightbackground=BORDER, highlightcolor=FOCUS,
            highlightthickness=1, relief="flat", borderwidth=0, padx=9, pady=5,
            repeatdelay=420 if repeat else 0, repeatinterval=55 if repeat else 0,
        )
        button.grid(row=row, column=column, sticky="ew", padx=3, pady=3)

    def _build_controller(self, parent):
        controller = ttk.LabelFrame(parent, text="Controlador", style="Panel.TLabelframe", padding=(8, 5))
        controller.grid(row=0, column=0, sticky="nsew", padx=(0, 7))
        for column in (1, 2, 3):
            controller.columnconfigure(column, weight=1)

        ttk.Label(controller, text="DIM", style="Panel.TLabel").grid(row=0, column=0, sticky="sw", padx=3)
        self.dim_scale = self._scale(controller, self.knob, 1, 100, length=70)
        self.dim_scale.grid(row=1, column=0, sticky="ew", padx=(3, 9))
        self.knob.trace_add("write", self._change_knob)
        self._controller_button(controller, "MENU", lambda: self.device.press_menu(), 0, 1)
        self._controller_button(controller, "ENTER", lambda: self.device.press_enter(), 0, 2)
        self._controller_button(controller, "SELECT ▲", lambda: self.device.select(1), 0, 3, repeat=True)
        self._controller_button(controller, "SELECT ▼", lambda: self.device.select(-1), 1, 3, repeat=True)

    def _build_cockpit(self, parent):
        panel = ttk.LabelFrame(parent, text="Mandos de cabina", style="Panel.TLabelframe", padding=(8, 5))
        panel.grid(row=0, column=1, sticky="nsew", padx=(7, 0))
        panel.columnconfigure(0, weight=1, uniform="cockpit")
        panel.columnconfigure(1, weight=1, uniform="cockpit")
        controls = (
            ("Swath Advance", lambda: self.device.swath_advance()),
            ("Swath Decrement", lambda: self.device.swath_decrement()),
            ("Manual Mark", lambda: self.device.manual_mark()),
            ("Spray OFF", lambda: self.device.toggle_spray()),
        )
        self.cockpit = []
        for index, (name, action) in enumerate(controls):
            button = ttk.Button(panel, text=name, command=lambda callback=action: self._act(callback))
            button.grid(row=index // 2, column=index % 2, sticky="ew", padx=3, pady=2)
            self.cockpit.append(button)

    def _scale(self, parent, variable, minimum, maximum, length=100):
        return tk.Scale(
            parent, from_=minimum, to=maximum, variable=variable, orient="horizontal",
            showvalue=False, length=length, width=10, sliderlength=16, borderwidth=1,
            relief="flat", background=BUTTON, activebackground=BORDER, troughcolor="#0a0d12",
            highlightthickness=1, highlightbackground=PANEL, highlightcolor=FOCUS,
        )

    def _build_tests(self, parent):
        self.test_panel = ttk.Frame(parent, style="Panel.TFrame", padding=(5, 4))
        self.test_panel.grid(row=5, column=0, sticky="ew", pady=(8, 0))
        self.test_scales = []
        controls = (
            ("Este", self.east, -600, 600, " m"),
            ("Norte", self.north, -600, 600, " m"),
            ("Rumbo", self.heading, -180, 180, "°"),
            ("Velocidad", self.speed, 0, 350, " km/h"),
        )
        for column, (name, variable, minimum, maximum, unit) in enumerate(controls):
            self.test_panel.columnconfigure(column, weight=1, uniform="manual")
            field = ttk.Frame(self.test_panel, style="Panel.TFrame", padding=(4, 2))
            field.grid(row=0, column=column, sticky="ew")
            field.columnconfigure(0, weight=1)
            ttk.Label(field, text=name, style="Panel.TLabel").grid(row=0, column=0, sticky="w")
            value = ttk.Label(field, style="Panel.TLabel")
            value.grid(row=0, column=1, sticky="e")
            scale = self._scale(field, variable, minimum, maximum)
            scale.grid(row=1, column=0, columnspan=2, sticky="ew", pady=(4, 0))
            self.test_scales.append(scale)

            def changed(*_, source=variable, label=value, suffix=unit):
                label.configure(text=f"{source.get()}{suffix}")
                self._change_sample()

            variable.trace_add("write", changed)
            value.configure(text=f"{variable.get()}{unit}")
        self.test_panel.grid_remove()

    def _toggle_tests(self):
        if self.test_panel.winfo_ismapped():
            self.test_panel.grid_remove()
            self.test_toggle.configure(text="▸ Panel de pruebas")
        else:
            self.test_panel.grid()
            self.test_toggle.configure(text="▾ Panel de pruebas")
        self.window.update_idletasks()
        self.window.geometry(f"{self.window.winfo_width()}x{self.window.winfo_reqheight()}")

    def _change_knob(self, *_):
        self.device.knob = self.knob.get()
        self._show_bar()

    def _change_sample(self):
        position = Position(self.east.get(), self.north.get())
        self.manual_device.update_sample(Sample(position, self.heading.get(), self.speed.get()))
        self.error = ""
        self._refresh()

    def _change_source(self):
        live = self.live_source.get()
        if self.window.tk.call("tk", "windowingsystem") == "x11":
            # En Tk/X11, active pone WM_HINTS.input en False. La ventana no reclama foco.
            self.window.focusmodel("active" if live else "passive")
        self.device.knob = self.knob.get()
        self.error = ""
        for scale in self.test_scales:
            scale.configure(state="disabled" if live else "normal")

        if live and self.receiver is None:
            try:
                self.receiver = FlightGearReceiver()
            except OSError as error:
                self._connection_error(error)
            else:
                self.connection.set(f"FlightGear · {Connection.WAITING.value}")
        elif not live:
            self.close()
            self.connection.set(f"FlightGear · {Connection.DISCONNECTED.value}")
        self._refresh()

    def _read_flightgear(self):
        receiver = self.receiver
        if receiver is None:
            return
        had_sample = self.live_device.sample is not None
        if receiver.status is Connection.DISCONNECTED:
            self.live_device.invalidate_sample()
        try:
            frame = receiver.poll()
        except OSError as error:
            self.close()
            self._connection_error(error)
            self._refresh()
            return

        status = f"FlightGear · {receiver.status.value}"
        if frame is None:
            self.live_device.invalidate_sample()
        else:
            if self.projection is None:
                self.projection = LocalProjection(frame.latitude, frame.longitude)
            position = self.projection.project(frame.latitude, frame.longitude)
            track = frame.track if frame.speed_kmh >= 1 else None
            self.live_device.update_sample(Sample(
                position, heading=frame.heading, speed=round(frame.speed_kmh), track=track,
                altitude_m=frame.altitude_m,
            ))
            heading_text = f"{round(frame.heading) % 360:03d}°"
            track_text = "—" if track is None else f"{round(track) % 360:03d}°"
            status += f" · Rumbo {heading_text} · Trayectoria {track_text}"

        if self.connection.get() != status:
            self.connection.set(status)
        if had_sample != (self.live_device.sample is not None):
            self._refresh()
        else:
            self._show_bar()

    def _connection_error(self, error):
        self.connection.set(f"FlightGear · Desconectado · UDP {PORT} · {error.strerror or error}")

    def _poll_flightgear(self):
        self._read_flightgear()
        self.window.after(50, self._poll_flightgear)

    def close(self):
        if self.receiver is not None:
            self.receiver.close()
            self.receiver = None
        self.live_device.invalidate_sample()

    def _act(self, action):
        self._read_flightgear()
        self.error = ""
        was_setup = self.device.mode is Mode.SETUP
        try:
            action()
        except ValueError as error:
            self.error = str(error)
        if self.live_source.get() and was_setup and self.device.mode is Mode.GUIDANCE:
            # Un trabajo nuevo empieza con su propio plano local.
            self.projection = None
            self.live_device.invalidate_sample()
            self._read_flightgear()
        self._refresh()

    def _refresh(self):
        setup = self.device.mode is Mode.SETUP
        for index, button in enumerate(self.cockpit):
            needs_position = index in (0, 2)
            disabled = setup or (needs_position and self.device.sample is None)
            button.configure(state="disabled" if disabled else "normal")
        self.cockpit[-1].configure(text="Spray ON" if self.device.spray else "Spray OFF")
        self.dim_scale.configure(state="normal" if self.device.menu.settings.dim is None else "disabled")
        self.status.set(self.error or self._hint())
        self._show_bar()

    def _hint(self):
        device = self.device
        if device.mode is Mode.SETUP:
            return "Setup · MENU recorre las opciones · SELECT ajusta el valor · ENTER confirma"
        if device.sample is None:
            return "Guidance · Esperando una posición válida de FlightGear."
        if device.mark_menu is MarkMenu.SET:
            return "Guidance · Pulsa Manual Mark otra vez para guardar la posición."
        if device.mark_menu is MarkMenu.RETURN:
            return "Guidance · ENTER confirma o cancela el regreso a la marca."
        if device.mark_menu is MarkMenu.SAVED:
            return "Guidance · Marca guardada. Pulsa ENTER para volver al patrón."
        if device.returning:
            return "Guidance · Regreso a la marca. Pulsa ENTER para volver al patrón."
        if device.pending_point:
            return f"Guidance · Pulsa Swath Advance para fijar el punto {device.pending_point}."
        if device.swath is None:
            return "Guidance · Patrón terminado. MENU abre un nuevo trabajo."
        return "Guidance · Swath Advance y Swath Decrement recorren el patrón."

    def _show_bar(self):
        self.lightbar.show(self.device.bar_state(), self.device.brightness, self.phase)

    def _pulse(self):
        self.phase = not self.phase
        self._show_bar()
        self.window.after(350, self._pulse)


def main():
    parser = argparse.ArgumentParser(description="Simulador LiteStar III")
    parser.add_argument("--flightgear", action="store_true", help="empezar con la fuente UDP de FlightGear")
    args = parser.parse_args()
    try:
        window = tk.Tk()
    except tk.TclError as error:
        raise SystemExit(f"No se pudo abrir Tkinter. Usa una sesión gráfica de Debian.\n{error}") from error
    simulator = Simulator(window, flightgear=args.flightgear)
    try:
        window.mainloop()
    finally:
        simulator.close()


if __name__ == "__main__":
    main()
