import unittest
from gps_waypoint_tracker_ros2.route_progress import project_progress

class ProgressTests(unittest.TestCase):
    def setUp(self):
        self.route = ([0, 3, 6, 9, 12, 15], [0]*6)
    def test_two_meter_offset(self):
        self.assertEqual(project_progress(7, 2, self.route, 1)[:2], (2, 3))
    def test_multiple_passed(self):
        self.assertEqual(project_progress(10, 2, self.route, 0)[:2], (3, 4))
    def test_no_reverse(self):
        self.assertEqual(project_progress(4, 0, self.route, 2)[:2], (2, 3))
    def test_outside_corridor(self):
        self.assertIsNone(project_progress(7, 4, self.route, 1))
    def test_end(self):
        self.assertEqual(project_progress(15, 0, self.route, 4)[:2], (5, 5))
    def test_ambiguous(self):
        self.assertIsNone(project_progress(2, 0, ([0,4,4,0],[0,0,0,0]), 0))
