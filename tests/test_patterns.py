import unittest
from device import LiteStar, Sample, State
from guidance import Position
from patterns import Pattern, PatternPlan


class PatternTests(unittest.TestCase):
    def start(self, pattern):
        device = LiteStar(practice=True)
        device.menu.settings.pattern = pattern
        for _ in range(4):
            device.press_enter()
        device.press_enter()
        device.update_sample(Sample(Position(0, 100)))
        device.press_enter()
        return device

    def test_signed_sequences_and_continuations(self):
        cases = (
            (Pattern.RACETRACK, 11, [0,11,1,6,2,7,3,8,4,9,5,10,12,13,14,15]),
            (Pattern.SQUEEZE, 10, [0,10,1,9,2,8,3,7,4,6,5,11,12,13,14]),
            (Pattern.REVERSE, 5, [0,5,-1,4,-2,3,-3,2,-4,1,-5,6,-6,7,-7]),
        )
        for pattern, edge, numbers in cases:
            for side in (-1, 1):
                device = self.start(pattern)
                device.update_sample(Sample(Position(edge * 18 * side, 100), heading=180))
                device.press_enter()
                for number in numbers:
                    self.assertEqual(device.swath.number, number * side)
                    self.assertEqual(device.swath.offset, number * side)
                    device.press_enter()
                device.select(1)
                device.press_enter()
                self.assertEqual(device.bar_state().fields[-1], f"{numbers[-1]*side}.")

    def test_manual_direction_and_distinct_numbering(self):
        for pattern, labels in ((Pattern.BACK, ["0","0.","-1.","-2.","-2","-1","0","1"]),
                                (Pattern.BACK_ONE, ["1","1.","-2.","-3.","-3","-2","1","2"])):
            device = self.start(pattern)
            actions = [lambda: None, lambda: device.select(1), device.press_enter, device.press_enter,
                       lambda: device.select(1), device.press_enter, device.press_enter, device.press_enter]
            for action, label, axis in zip(actions, labels, (0,0,-1,-2,-2,-1,0,1)):
                action()
                self.assertEqual(device.bar_state().fields[-1], label)
                self.assertEqual(device.swath.offset, axis)
            device.press_menu()
            device.select(1)
            self.assertEqual(device.state, State.WAIT_A)
            self.assertIsNone(device.line)

    def test_auto_visits_lines_in_any_order_and_warns_on_return(self):
        device = self.start(Pattern.AUTO)
        for axis in (4, -3, 2):
            device.update_sample(Sample(Position(18*axis, 100)))
            device.press_enter()
            self.assertEqual(device.bar_state().fields[-1], str(axis))
        device.set_spray(True)
        device.update_sample(Sample(Position(36, 140)))
        device.set_spray(False)
        device.update_sample(Sample(Position(0, 140)))
        device.update_sample(Sample(Position(36, 140)))
        device.set_spray(True)
        self.assertEqual(device.bar_state().fields[0], "Spray")
        self.assertTrue(device.bar_state().flash_upper)

    def test_c_preview_both_courses(self):
        for heading in (0, 180):
            device = self.start(Pattern.RACETRACK)
            device.update_sample(Sample(Position(-55, 80), heading=heading))
            fields = device.bar_state().fields
            self.assertEqual(fields[-1], "-3")
            self.assertEqual(fields[0], "R1.0" if heading == 0 else "L1.0")
            device.press_enter()
            device.press_enter()
            self.assertEqual(device.swath.offset, -3)

    def test_every_axis_once_before_continuation(self):
        for edge in range(1, 20):
            for pattern in (Pattern.RACETRACK, Pattern.SQUEEZE):
                plan = PatternPlan.build(pattern, 20, 20*edge)
                self.assertEqual(sorted(plan.swath(i).offset for i in range(edge+1)), list(range(edge+1)))
                self.assertEqual(plan.swath(edge+1).number, edge+1)

    def test_sensitivity_changes_lamps_without_moving_selected_axis(self):
        device = self.start(Pattern.BACK)
        device.press_enter()
        device.update_sample(Sample(Position(16, 100), heading=180))
        device.menu.settings.sensitivity = 1
        first = device.bar_state()
        device.menu.settings.sensitivity = 7
        second = device.bar_state()
        self.assertEqual(first.fields, second.fields)
        self.assertGreater(abs(first.upper), abs(second.upper))
        self.assertEqual(device.swath.offset, 1)

    def test_auto_loss_does_not_record_jump(self):
        device = self.start(Pattern.AUTO)
        device.set_spray(True)
        device.invalidate_sample()
        device.update_sample(Sample(Position(-72, 100)))
        self.assertEqual(device.area, 0)
        self.assertEqual(device.swath.number, -4)

    def test_invalid_b_and_c_keep_capture_state(self):
        device = LiteStar()
        device.menu.settings.pattern = Pattern.REVERSE
        for _ in range(4):
            device.press_enter()
        device.press_enter()
        with self.assertRaises(ValueError):
            device.press_enter()
        self.assertEqual(device.pending_point, "B")
        device.update_sample(Sample(Position(0, 50)))
        device.press_enter()
        with self.assertRaises(ValueError):
            device.press_enter()
        self.assertEqual(device.pending_point, "C")
