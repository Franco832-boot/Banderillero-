import unittest

from device import LiteStar, Mode
from patterns import Pattern
from setup_menu import DEFAULT_FIELDS, MAIN_ITEMS, MenuAction, SetupMenu


class SetupMenuTests(unittest.TestCase):
    def setUp(self):
        self.menu = SetupMenu()

    def test_menu_advances_in_manual_order_and_wraps(self):
        visited = []
        for _ in MAIN_ITEMS:
            visited.append(self.menu.item)
            self.menu.next()
        self.assertEqual(visited, ["SWidth", "Patrn", "Dim", "Disp 1", "Disp 2", "Disp 3", "Disp 4", "LBar"])
        self.assertEqual(self.menu.item, "SWidth")

    def test_enter_checks_both_required_options(self):
        self.assertEqual(self.menu.value, "18.0")
        self.assertIsNone(self.menu.enter())
        self.assertEqual(self.menu.item, "Patrn")
        self.assertEqual(self.menu.enter(), MenuAction.START_NEW)

    def test_width_can_reach_30_meters(self):
        for _ in range(120):
            self.menu.select(1)
        self.assertEqual(self.menu.value, "30.0")
        self.menu.select(-1)
        self.assertEqual(self.menu.settings.width, 29.9)

    def test_patterns_have_both_back_to_back_directions_and_wrap(self):
        self.menu.next()
        expected = ["BK_BK R", "Expand", "Squeeze", "RV_TRK", "QK_RTRK", "RC_TRK", "BK_BK L"]
        labels = []
        for _ in expected:
            labels.append(self.menu.value)
            self.menu.select(-1)
        self.assertEqual(labels, expected)
        self.assertIs(self.menu.settings.pattern, Pattern.BACK_RIGHT)
        self.menu.select(1)
        self.assertIs(self.menu.settings.pattern, Pattern.BACK_LEFT)

    def test_dim_transitions_between_useknob_and_percent(self):
        self.menu.next()
        self.menu.next()
        self.assertEqual(self.menu.value, "UseKnob")
        self.menu.select(-1)
        self.assertEqual(self.menu.value, "100%")
        self.menu.select(-1)
        self.assertEqual(self.menu.value, "99%")
        self.menu.select(1)
        self.menu.select(1)
        self.assertIsNone(self.menu.settings.dim)

    def test_only_outer_fields_offer_crosstrack_altitude_and_distance_to_mark(self):
        self.assertEqual(self.menu.settings.fields, DEFAULT_FIELDS)
        for _ in range(3):
            self.menu.next()
        for slot in range(4):
            available = set()
            for _ in range(12):
                available.add(self.menu.value)
                self.menu.select(-1)
            for field in ("X-Track", "GPS Alt", "Dst2Mrk"):
                self.assertEqual(field in available, slot in (0, 3))
            self.menu.next()
        self.assertEqual(self.menu.value, "Sens 3")
        self.menu.select(1)
        self.assertEqual(self.menu.value, "Sens 4")

    def test_options_display_on_bar_and_old_job_reuses_settings(self):
        device = LiteStar()
        device.select(1)
        self.assertEqual(device.bar_state().fields, ("SWidth", "", "", "18.1"))
        self.assertFalse(device.bar_state().aligned)
        device.press_menu()
        device.select(1)
        self.assertEqual(device.bar_state().fields[-1], "BK_BK L")
        device.press_enter()
        self.assertIs(device.mode, Mode.GUIDANCE)
        self.assertEqual(device.bar_state().fields[0], "A")
        device.swath_advance()
        device.press_menu()
        self.assertEqual(device.bar_state().fields, ("Job", "", "", "New Job"))
        device.select(-1)
        device.press_enter()
        self.assertIs(device.mode, Mode.GUIDANCE)
        self.assertEqual(device.pending_point, "A")
        self.assertEqual(device.menu.settings.width, 18.1)
        self.assertIs(device.menu.settings.pattern, Pattern.BACK_LEFT)

    def test_new_job_returns_to_width_and_requires_confirmation(self):
        device = LiteStar()
        device.press_enter()
        device.press_enter()
        device.press_menu()
        device.press_enter()
        self.assertIs(device.mode, Mode.SETUP)
        self.assertEqual(device.bar_state().fields[0], "SWidth")
        device.press_enter()
        self.assertEqual(device.bar_state().fields[0], "Patrn")


if __name__ == "__main__":
    unittest.main()
