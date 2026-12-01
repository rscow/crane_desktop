import unittest
import tkinter as tk

from crane_operator import (
    PALETTE,
    CraneOperator,
    FirstRoundTutorial,
    Load,
    calculate_capacity,
    generate_round,
)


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


class CapacityGraphTests(unittest.TestCase):
    @staticmethod
    def _required_sidebar_height(game):
        panel = game.tutorial_frame.master
        packed_height = 0
        for widget in panel.pack_slaves():
            pady = widget.pack_info().get("pady", 0)
            vertical_padding = sum(pady) if isinstance(pady, tuple) else 2 * pady
            packed_height += widget.winfo_reqheight() + vertical_padding
        return packed_height + 16

    def test_graph_tracks_radius_and_attached_load_safety(self):
        try:
            root = tk.Tk()
        except tk.TclError as error:
            self.skipTest(f"Tk display is unavailable: {error}")
        root.withdraw()
        try:
            game = CraneOperator(root)
            game._start_game()
            graph = game.capacity_graph
            game._draw_scene()
            scene_text = {
                game.canvas.itemcget(item, "text")
                for item in game.canvas.find_withtag("scene")
                if game.canvas.type(item) == "text"
            }
            for weight in (5_000, 8_000, 12_000, 14_000, 18_000):
                self.assertIn(f"{weight:,} lb", scene_text)

            self.assertTrue(game.tutorial.active)
            self.assertFalse(game.controls_frame.winfo_manager())
            self.assertLessEqual(self._required_sidebar_height(game), 720)
            current_marker = graph.find_withtag("current-radius")
            self.assertTrue(current_marker)
            self.assertAlmostEqual(graph.coords(current_marker[0])[0], 116)
            curve = graph.find_withtag("capacity-curve")
            self.assertTrue(curve)
            expected_curve = (
                42.0,
                8.0,
                79.0,
                33.9,
                116.0,
                48.7,
                153.0,
                56.1,
                190.0,
                61.65,
            )
            for actual, expected in zip(graph.coords(curve[0]), expected_curve):
                self.assertAlmostEqual(actual, expected)

            game.radius_offset = 110
            game.attached_load = Load(
                "test", "Test", 8_000, 0, 0, 0, 0, 72, 72, "#ffffff"
            )
            game._update_readouts()
            self.assertTrue(game.warning_label.winfo_manager())
            self.assertLessEqual(self._required_sidebar_height(game), 720)
            current_marker = graph.find_withtag("current-radius")
            self.assertAlmostEqual(graph.coords(current_marker[0])[0], 130.8)
            marker_dot = graph.coords(current_marker[1])
            self.assertAlmostEqual((marker_dot[0] + marker_dot[2]) / 2, 130.8)
            self.assertAlmostEqual((marker_dot[1] + marker_dot[3]) / 2, 51.66)
            self.assertTrue(graph.find_withtag("load-weight"))
            self.assertTrue(graph.find_withtag("warning-threshold"))
            self.assertTrue(graph.find_withtag("warning-zone"))
            self.assertEqual(
                graph.itemcget(current_marker[0], "fill"), PALETTE["gold"]
            )

            game.tutorial.finish_round()
            game._sync_tutorial()
            self.assertFalse(game.tutorial_frame.winfo_manager())
            self.assertTrue(game.controls_frame.winfo_manager())
            self.assertLessEqual(self._required_sidebar_height(game), 720)

            game.radius_offset = 150
            game._update_readouts()
            current_marker = graph.find_withtag("current-radius")
            self.assertEqual(
                graph.itemcget(current_marker[0], "fill"), PALETTE["red"]
            )

            game.attached_load = None
            game._update_readouts()
            self.assertFalse(graph.find_withtag("load-weight"))
            self.assertFalse(graph.find_withtag("warning-threshold"))
            self.assertFalse(graph.find_withtag("warning-zone"))
        finally:
            root.destroy()


if __name__ == "__main__":
    unittest.main()
