import os
import tempfile
import tkinter as tk
import unittest
from pathlib import Path
from unittest.mock import patch

from controls import bindings, command
from device import LiteStar, Sample, State
from guidance import Position
from main import Simulator
from preferences import load, save


class PracticeTests(unittest.TestCase):
    def test_setup_and_reciprocal_guidance(self):
        device = LiteStar(practice=True)
        device.press_enter()
        device.menu.menu_up()
        device.select(1)  # 28.0
        device.menu.menu_up()
        device.select(1)
        device.select(1)  # 20.0, sin acarreo
        self.assertEqual(device.menu.value, "20.0")
        for _ in range(3):
            device.press_enter()
        device.swath_advance()
        device.update_sample(Sample(Position(0, 100)))
        device.swath_advance()
        device.swath_advance()
        device.update_sample(Sample(Position(40, 80), heading=172, track=180))
        self.assertEqual(device.swath.number, 1)
        self.assertGreater(device.bar_state().upper, 0)
        self.assertEqual(device.bar_state().lower, 0)
        device.update_sample(Sample(Position(20, 80), heading=180, track=164))
        self.assertEqual(device.bar_state().upper, 0)
        self.assertGreater(device.bar_state().lower, 0)
        device.invalidate_sample()
        device.swath_decrement()
        self.assertEqual(device.state, State.GPS_LOST)
        device.update_sample(Sample(Position(20, 50), heading=180, track=180))
        self.assertTrue(device.bar_state().aligned)
        self.assertEqual(device.swath.number, 1)

    def test_explicit_spray_and_warning_latch(self):
        device = LiteStar(practice=True)
        device.press_menu()
        device.swath_advance()
        device.set_spray(True)
        device.set_spray(True)
        device.update_sample(Sample(Position(0, 100)))
        device.swath_advance()
        self.assertEqual(device.area, 1800)
        device.set_spray(False)
        device.swath_advance()
        device.swath_decrement()
        device.set_spray(True)
        device.set_spray(False)
        self.assertTrue(device.bar_state().flash_upper)
        device.swath_advance()
        self.assertFalse(device.bar_state().flash_upper)

    def test_settings_and_control_mapping(self):
        device = LiteStar(practice=True)
        device.select(1)
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "settings.json"
            save(path, device.menu.settings, 85, True)
            self.assertEqual(load(path), (device.menu.settings, 85, True))
            path.write_text('{"keys":{"F2":"advance"},"buttons":{"5":"spray_switch"}}')
            keys, buttons, _ = bindings(path)
            self.assertEqual(command(keys["F2"], False), None)
            self.assertEqual(command(keys["F2"], True), "advance")
            self.assertEqual(command(buttons[5], True), "spray_on")
            self.assertEqual(command(buttons[5], False), "spray_off")

    def test_front_panel_drives_two_displays(self):
        try:
            root = tk.Tk()
        except tk.TclError as error:
            self.skipTest(str(error))
        self.addCleanup(root.destroy)
        with tempfile.TemporaryDirectory() as directory, patch.dict(os.environ, XDG_CONFIG_HOME=directory):
            sim = Simulator(root)
            self.addCleanup(sim.joystick.close)
            if sim.keyboard:
                self.addCleanup(sim.keyboard.close)
            root.update()
            self.assertFalse(sim.test_panel.winfo_ismapped())
            self.assertEqual(len(sim.lightbar.digits), 2)
            self.assertEqual(sim.lightbar._display_cache[0], ("P 1", "bb"))

            def click(x, y):
                for event in ("<Motion>", "<ButtonPress-1>", "<ButtonRelease-1>"):
                    sim.controller.event_generate(event, x=x, y=y)
                root.update()

            click(263, 61)
            for _ in range(3):
                click(73, 35)
            click(168, 49)
            self.assertEqual(sim.lightbar._display_cache[0], ("S 4", "18.1"))
            click(263, 61)
            self.assertEqual(sim.lightbar._display_cache[0], ("U 2", "NN"))
            click(168, 49)
            self.assertEqual(sim.lightbar._display_cache[0], ("U 1", "Ft"))
            click(263, 61)
            self.assertFalse(sim.settings_path.exists())
            click(263, 61)
            self.assertEqual(load(sim.settings_path)[0].width, 18.1)
            self.assertEqual(sim.lightbar._display_cache[0][0], "A")
            sim._dispatch("advance")
            sim.north.set(100)
            sim._dispatch("advance")
            self.assertEqual(sim.lightbar._display_cache[0], ("0.0", "0"))
            click(391, 35)
            self.assertTrue(sim.device.spray)
            click(391, 99)
            self.assertFalse(sim.device.spray)
            click(73, 61)  # Select
            click(73, 61)  # Configuración
            click(168, 49)  # P2 pendiente
            stored, _, _ = load(sim.settings_path)
            self.assertEqual((stored.pattern, stored.width, stored.units, stored.sensitivity),
                             (1, 18.1, "ft", 4))
            for _ in range(3):
                click(263, 61)
            click(168, 49)  # L5
            click(263, 61)
            stored, _, _ = load(sim.settings_path)
            self.assertEqual((stored.pattern, stored.width, stored.units, stored.sensitivity),
                             (2, 18.1, "ft", 5))
            sim.close()
