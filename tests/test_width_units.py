import json
import tempfile
import unittest
from pathlib import Path

from device import LiteStar, Sample
from guidance import Position
from preferences import load, save


class WidthAndUnitsTests(unittest.TestCase):
    def setUp(self):
        self.device = LiteStar(practice=True)
        self.device.press_enter()
        self.menu = self.device.menu
        self.settings = self.menu.settings
        self.settings.width_tenths = 250

    def test_four_digits_and_units_example(self):
        for digit, expected in enumerate(("125.0", "135.0", "136.0", "136.1"), 1):
            self.assertEqual(self.menu.label, f"S {digit}")
            self.device.select(1)
            self.assertEqual(self.menu.value, expected)
            self.menu.menu_up()
        self.assertEqual(self.menu.label, "S 1")
        self.settings.width_tenths = 290
        self.menu.menu_up()
        self.menu.menu_up()
        self.device.select(1)
        self.assertEqual(self.menu.value, "20.0")

    def test_units_preserve_geometry_and_convert_distance(self):
        self.device.press_enter()
        self.assertEqual((self.menu.label, self.menu.value), ("U 2", "NN"))
        self.device.select(1)
        self.assertEqual((self.menu.label, self.menu.value), ("U 1", "Ft"))
        self.assertEqual(self.settings.width, 25)
        self.device.press_enter()
        self.device.press_enter()
        self.device.swath_advance()
        self.device.update_sample(Sample(Position(0, 100)))
        self.device.swath_advance()
        self.device.swath_advance()
        self.assertEqual(self.device.bar_state().fields[0], "R82.0")
        self.device.update_sample(Sample(Position(25, 100), heading=180))
        self.assertTrue(self.device.bar_state().aligned)

    def test_repeated_changes_of_units_preserve_exact_width(self):
        self.device.press_enter()
        for _ in range(15):
            self.device.select(1)
            self.assertEqual(self.settings.width, 25)
            self.device.select(-1)
            self.assertEqual(self.settings.width, 25)

    def test_migration_preserves_width_and_uses_documented_profiles(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "settings.json"
            save(path, self.settings, 85, True)
            data = json.loads(path.read_text())
            for name, pattern in (("BK_BK L",1),("BK_BK R",1),("RC_TRK",2),
                                  ("Squeeze",3),("RV_TRK",4),("Expand",1),("QK_RTRK",1)):
                data["settings"].update(pattern=name, sensitivity=10)
                path.write_text(json.dumps(data))
                restored, _, _ = load(path)
                self.assertEqual((restored.width, restored.sensitivity, restored.pattern),
                                 (25, 4, pattern))

    def test_width_edited_in_feet_persists_and_legacy_settings_load(self):
        self.device.press_enter()
        self.device.select(1)
        self.device.press_menu()
        self.assertEqual(self.menu.value, "82.0")
        self.menu.menu_up()
        self.menu.menu_up()
        self.device.select(1)
        self.assertAlmostEqual(self.settings.width, 83 * 0.3048)
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "prefs.json"
            save(path, self.settings, 85, True)
            restored, _, _ = load(path)
            self.assertEqual(restored, self.settings)
            data = json.loads(path.read_text())
            for key in ("units", "width_unit"):
                del data["settings"][key]
            path.write_text(json.dumps(data))
            restored, _, _ = load(path)
            self.assertEqual((restored.units, restored.width), ("m", 83.0))
