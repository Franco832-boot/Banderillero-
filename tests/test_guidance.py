import unittest

from device import LiteStar, MarkMenu, Sample
from guidance import Line, Position, Reading, heading_error, led_levels


class GuidanceTests(unittest.TestCase):
    def setUp(self):
        self.line = Line(Position(0, 0), Position(0, 100))

    def test_centers_the_line_and_parallel_swaths_at_18_and_30_meters(self):
        self.assertEqual(self.line.guide(Position(0, 100), 0, 0, 18, False), Reading(0, 0))
        self.assertEqual(self.line.guide(Position(18, 100), 180, 18, 18, True), Reading(0, 0))
        reading = self.line.guide(Position(18, 100), 180, 30, 30, True)
        self.assertEqual(reading.lateral, -12)
        self.assertEqual(self.line.guide(Position(30, 100), 180, 30, 30, True), Reading(0, 0))

    def test_oblique_ab_and_signed_lateral_projection(self):
        line = Line(Position(10, 20), Position(20, 30))
        self.assertAlmostEqual(line.cross_track(Position(20, 20)), 10 / (2 ** 0.5))
        self.assertEqual(line.guide(Position(20, 30), 45, 0, 18, False), Reading(0, 0))

    def test_intercept_when_parallel_but_off_line(self):
        correction = self.line.guide(Position(18, 0), 0, 0, 18, False)
        self.assertEqual(correction.lateral, -18)
        self.assertAlmostEqual(correction.angular, -26.565, places=3)
        self.assertAlmostEqual(self.line.guide(Position(18, 0), correction.angular, 0, 18, False).angular, 0)

    def test_reciprocal_and_turn_direction(self):
        self.assertEqual(heading_error(3, 357), 6)
        self.assertEqual(self.line.guide(Position(0, 0), 0, 0, 18, True).angular, -180)
        self.assertLess(self.line.guide(Position(0, 0), 0, -18, 18, True).angular, 0)
        self.assertGreater(self.line.guide(Position(0, 0), 0, 18, 18, True).angular, 0)

    def test_lateral_thresholds_sign_saturation_and_sensitivity(self):
        self.assertEqual(led_levels(Reading(0.9143, 1.99), 3), (0, 0))
        self.assertEqual(led_levels(Reading(0.9144, 2), 3), (1, 1))
        self.assertEqual(led_levels(Reading(-1.8288, -5), 3), (-2, -2))
        self.assertEqual(led_levels(Reading(-1.8288, -5), 6), (-1, -2))
        self.assertEqual(led_levels(Reading(60, 180), 3), (10, 10))


class CabControlsTests(unittest.TestCase):
    def setUp(self):
        self.device = LiteStar()
        self.device.press_enter()
        self.device.press_enter()

    def complete_ab(self):
        self.device.swath_advance()
        self.device.update_sample(Sample(Position(0, 100)))
        self.device.swath_advance()

    def test_b_prompt_flashes_upper_row_and_spray_records_area(self):
        self.device.swath_advance()
        self.assertTrue(self.device.bar_state().setting_b)
        self.assertTrue(self.device.bar_state().flash_upper)
        self.device.toggle_spray()
        self.assertTrue(self.device.bar_state().spray)
        self.device.update_sample(Sample(Position(0, 100)))
        self.device.swath_advance()
        self.assertEqual(self.device.area, 1800)
        self.assertTrue(self.device.bar_state().aligned)
        self.device.toggle_spray()
        self.assertFalse(self.device.bar_state().spray)
        self.device.swath_advance()
        self.device.swath_decrement()
        self.device.toggle_spray()
        self.assertTrue(self.device.bar_state().flash_upper)
        self.device.swath_advance()
        self.assertFalse(self.device.bar_state().flash_upper)

    def test_manual_mark_return_does_not_consume_a_swath_advance(self):
        self.complete_ab()
        self.device.manual_mark()
        self.assertIs(self.device.mark_menu, MarkMenu.SET)
        self.device.manual_mark()
        self.assertEqual(self.device.mark, Position(0, 100))
        self.device.press_enter()
        self.device.update_sample(Sample(Position(0, 50), heading=0))
        self.device.manual_mark()
        self.assertIs(self.device.mark_menu, MarkMenu.RETURN)
        self.device.swath_advance()
        state = self.device.bar_state()
        self.assertTrue(self.device.returning)
        self.assertEqual(state.fields[3], "50.0")
        self.device.swath_advance()
        self.assertFalse(self.device.returning)
        self.assertEqual(self.device.swath.number, 1)

    def test_display_fields_respond_to_sample_and_can_be_blank(self):
        self.complete_ab()
        self.device.menu.settings.fields = ("Blank", "Speed", "A/B Hdg", "GPS Alt")
        self.device.update_sample(Sample(Position(0, 100), heading=0, speed=85))
        self.assertEqual(self.device.bar_state().fields, ("", "085", "000", "----"))


if __name__ == "__main__":
    unittest.main()
