import unittest

from device import LiteStar, Sample, State
from guidance import Position
from setup_menu import SetupMenu


class SetupTests(unittest.TestCase):
    def test_factory_patterns_and_cycle(self):
        menu = SetupMenu()
        self.assertEqual(menu.label, "P 1")
        menu.select(-1)
        for index, label in enumerate(("CL", "bb", "RT", "SO", "RRT", "bb1")):
            self.assertEqual((menu.label, menu.value), (f"P {index}", label))
            menu.select(1)
        self.assertEqual(menu.label, "P 0")

    def test_navigation_and_cancel(self):
        device = LiteStar()
        device.select(1)
        for label in ("S 1", "U 2", "L 4"):
            device.press_enter()
            self.assertEqual(device.menu.label, label)
        device.menu.menu_up()
        self.assertTrue(device.menu.diagnostic)
        for label in ("L 4", "U 2", "S 1", "P 2"):
            device.press_menu()
            self.assertEqual(device.menu.label, label)
        device.press_menu()
        self.assertEqual(device.state, State.WAIT_A)
        device.press_menu()
        self.assertEqual(device.menu.label, "P 1")

    def test_sensitivity_labels_and_final_confirmation(self):
        menu = SetupMenu()
        for _ in range(3):
            menu.enter()
        self.assertEqual(menu.value, "RO 2")
        for level, label in ((5,"FORE"),(6,"SURV"),(7,"DSAT"),(1,"9ND"),(2,"A,R9"),(3,"RO 1")):
            menu.select(1)
            self.assertEqual((menu.label, menu.value), (f"L {level}", label))
        self.assertEqual(menu.saved.sensitivity, 4)
        self.assertTrue(menu.enter())
        self.assertEqual(menu.saved.sensitivity, 3)

    def test_measurement_units(self):
        device = LiteStar()
        device.press_menu()
        device.menu.settings.fields = ("Hectare", "Speed", "Blank", "GPS Alt")
        device.update_sample(Sample(Position(0,0), speed=161, altitude_m=30.48))
        device.area = 4046.8564224
        self.assertEqual(device.bar_state().fields[1:], ("161", "", "30"))
        device.menu.settings.units = "ft"
        device.press_enter()
        device.update_sample(Sample(Position(0,10), speed=161, altitude_m=30.48))
        device.press_enter()
        self.assertEqual(device.bar_state().fields, ("1.00","100","","100"))
