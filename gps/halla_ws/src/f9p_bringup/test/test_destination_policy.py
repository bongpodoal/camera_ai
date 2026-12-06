"""Pure destination selector and end-stop: runnable without ROS2."""
import math
import unittest
from f9p_bringup.destination_policy import GoalState


class DestinationPolicyTest(unittest.TestCase):
    def test_click_snaps_to_waypoint_and_rejects_off_route(self):
        state = GoalState(((0., 0.), (3., 0.), (6., 0.)), 2.0)
        self.assertEqual(state.select(3.5, 0.2)[0], True)
        self.assertEqual(state.destination_wp_number, 2)
        self.assertFalse(state.select(3.5, 9.0)[0])
        self.assertEqual(state.destination_wp_number, 2)

    def test_goal_reached_requires_physical_proximity(self):
        state = GoalState(((0., 0.), (3., 0.), (6., 0.)), stop_radius_m=0.8)
        state.update_progress(0)
        state.update_position(0., 0.)
        self.assertTrue(state.select(6.0, 0.0)[0])
        self.assertTrue(state.can_drive)
        state.update_progress(2)
        self.assertTrue(state.can_drive)
        state.update_position(5.3, 0.)
        self.assertFalse(state.can_drive)
        self.assertTrue(state.reached)

    def test_behind_current_rejected(self):
        state = GoalState(((0., 0.), (3., 0.), (6., 0.)))
        state.update_progress(2)
        ok, reason = state.select(0, 0)
        self.assertFalse(ok)
        self.assertIn('behind', reason)

    def test_fresh_new_goal_clears_stop_latch(self):
        state = GoalState(((0., 0.), (3., 0.), (6., 0.)))
        state.update_progress(0)
        state.update_position(0., 0.)
        state.select(0, 0)
        self.assertTrue(state.reached)
        state.select(6, 0)
        self.assertFalse(state.reached)
        self.assertTrue(state.can_drive)

    def test_index_overshoot_stop(self):
        state = GoalState(((0., 0.), (3., 0.), (6., 0.), (9., 0.), (12., 0.)))
        state.update_progress(0)
        state.update_position(0., 0.)
        state.select(6, 0)
        state.update_progress(4)
        self.assertTrue(state.reached)

    def test_nan_rejected(self):
        state = GoalState(((0., 0.), (3., 0.)))
        self.assertFalse(state.select(math.nan,0)[0])


if __name__ == '__main__':
    unittest.main()
