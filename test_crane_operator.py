import unittest

from crane_operator import FirstRoundTutorial, calculate_capacity, generate_round


class CapacityTests(unittest.TestCase):
    def test_interpolates_load_chart_capacity(self):
        self.assertEqual(calculate_capacity(100), 9_000)
        self.assertEqual(calculate_capacity(110), 8_200)
        self.assertEqual(calculate_capacity(90), 10_600)

    def test_capacity_is_bounded_to_chart_radius(self):
        self.assertEqual(calculate_capacity(0), 20_000)
        self.assertEqual(calculate_capacity(200), 5_500)


class RoundGenerationTests(unittest.TestCase):
    def test_generated_targets_are_feasible_for_assigned_loads(self):
        for _ in range(100):
            layout = generate_round()
            self.assertGreaterEqual(len(layout.loads), 3)
            self.assertLessEqual(len(layout.loads), 5)
            self.assertEqual(len(layout.targets), len(layout.loads))

            load_by_id = {load.id: load for load in layout.loads}
            for target in layout.targets:
                load = load_by_id[target.load_id]
                radius = abs(target.x + target.width / 2 - 600) / 3.2
                self.assertGreaterEqual(calculate_capacity(radius), load.weight)


class FirstRoundTutorialTests(unittest.TestCase):
    def test_guides_first_delivery_and_ends_after_round_or_skip(self):
        guide = FirstRoundTutorial()
        self.assertFalse(guide.active)

        guide.begin()
        self.assertTrue(guide.active)
        self.assertEqual(guide.step, "move")
        guide.picked_up()
        self.assertEqual(guide.step, "deliver")
        guide.dropped()
        self.assertEqual(guide.step, "move")
        guide.picked_up()
        guide.delivered()
        self.assertEqual(guide.step, "round")
        guide.finish_round()
        self.assertFalse(guide.active)

        guide.begin()
        guide.skip()
        self.assertFalse(guide.active)


if __name__ == "__main__":
    unittest.main()
