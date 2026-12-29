import unittest

from device import LiteStar, Sample
from guidance import Position
from patterns import Pattern, PatternPlan


class PatternTests(unittest.TestCase):
    def test_back_to_back_both_directions(self):
        for pattern, side in ((Pattern.BACK_RIGHT, 1), (Pattern.BACK_LEFT, -1)):
            with self.subTest(pattern=pattern):
                plan = PatternPlan.build(pattern, 18)
                self.assertFalse(pattern.needs_c)
                self.assertIsNone(plan.size)
                self.assertEqual([plan.swath(i).number for i in range(5)], [1, 2, 3, 4, 5])
                self.assertEqual([plan.swath(i).offset for i in range(5)], [i * side for i in range(5)])

    def test_expand_matches_left_example(self):
        plan = PatternPlan.build(Pattern.EXPAND, 18)
        self.assertFalse(plan.pattern.needs_c)
        self.assertEqual([plan.swath(i).number for i in range(9)], list(range(1, 10)))
        self.assertEqual([plan.swath(i).offset for i in range(9)], [0, -1, 1, -2, 2, -3, 3, -4, 4])
        self.assertIsNotNone(plan.swath(9))

    def test_closed_patterns_match_manual_examples(self):
        cases = (
            (Pattern.RACETRACK, 7, (1, 8, 2, 5, 3, 6, 4, 7), (0, 7, 1, 4, 2, 5, 3, 6)),
            (Pattern.QUICK, 4, (1, 5, 2, 6, 3, 7, 4, 8), (0, 4, 1, 5, 2, 6, 3, 7)),
            (Pattern.REVERSE, -4, (1, 6, 2, 7, 3, 8, 4, 9, 5), (0, -4, 1, -3, 2, -2, 3, -1, 4)),
            (Pattern.SQUEEZE, 7, (1, 8, 2, 7, 3, 6, 4, 5), (0, 7, 1, 6, 2, 5, 3, 4)),
        )
        for pattern, c, numbers, offsets in cases:
            with self.subTest(pattern=pattern):
                plan = PatternPlan.build(pattern, 18, c * 18)
                swaths = [plan.swath(i) for i in range(len(numbers))]
                self.assertEqual(tuple(swath.number for swath in swaths), numbers)
                self.assertEqual(tuple(swath.offset for swath in swaths), offsets)
                self.assertEqual([swath.reverse for swath in swaths], [bool(i % 2) for i in range(len(numbers))])
                mirrored = PatternPlan.build(pattern, 18, -c * 18)
                self.assertEqual(tuple(mirrored.swath(i).offset for i in range(len(numbers))), tuple(-n for n in offsets))

    def test_quick_switches_to_back_to_back(self):
        plan = PatternPlan.build(Pattern.QUICK, 18, 72)
        self.assertEqual((plan.swath(8).number, plan.swath(8).offset), (9, 8))
        self.assertIsNone(plan.size)

    def test_closed_jobs_cover_each_pass_once_for_other_widths(self):
        for pattern in (Pattern.RACETRACK, Pattern.REVERSE, Pattern.SQUEEZE):
            for edge in range(1, 12):
                with self.subTest(pattern=pattern, edge=edge):
                    plan = PatternPlan.build(pattern, 30, edge * 30)
                    numbers = [plan.swath(i).number for i in range(plan.size)]
                    self.assertEqual(sorted(numbers), list(range(1, plan.size + 1)))
                    self.assertIsNone(plan.swath(plan.size))

    def test_c_must_be_laterally_separated(self):
        with self.assertRaises(ValueError):
            PatternPlan.build(Pattern.SQUEEZE, 18)
        with self.assertRaises(ValueError):
            PatternPlan.build(Pattern.SQUEEZE, 18, 8.9)

    def test_swath_buttons_capture_a_b_c_and_decrement_in_flight_order(self):
        device = LiteStar()
        device.press_menu()
        device.select(-1)
        device.select(-1)  # Squeeze
        device.press_enter()
        self.assertEqual(device.pending_point, "A")
        device.swath_advance()
        self.assertEqual(device.pending_point, "B")
        with self.assertRaises(ValueError):
            device.swath_advance()
        self.assertEqual(device.pending_point, "B")
        device.update_sample(Sample(Position(0, 100)))
        device.swath_advance()
        self.assertEqual(device.pending_point, "C")
        with self.assertRaises(ValueError):
            device.swath_advance()
        self.assertEqual(device.pending_point, "C")
        device.update_sample(Sample(Position(126, 100)))
        device.swath_advance()
        self.assertEqual(device.swath.number, 1)
        device.swath_advance()
        self.assertEqual(device.swath.number, 8)
        device.swath_advance()
        self.assertEqual(device.swath.number, 2)
        device.swath_decrement()
        self.assertEqual(device.swath.number, 8)
        for _ in range(7):
            device.swath_advance()
        self.assertEqual(device.bar_state().fields, ("DONE", "", "", ""))
        self.assertEqual(device.bar_state().upper, 0)
        device.swath_decrement()
        self.assertEqual(device.swath.number, 5)


if __name__ == "__main__":
    unittest.main()
