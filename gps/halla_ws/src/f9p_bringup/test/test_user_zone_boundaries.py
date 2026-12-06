"""Provisional coordinate-matched route segments: 1-based inclusive boundaries."""
import unittest
from pathlib import Path
from f9p_bringup.zone_schedule import load_zone_plan

class UserZonesTest(unittest.TestCase):
    def test_selected_waypoint_ranges_and_hill_exclusion(self):
        path = Path(__file__).resolve().parents[1] / 'config' / 'zone_plan.json'
        schedule = load_zone_plan(path)
        expected = {i: 0 for i in range(1, 364)}
        for start, end, segment in [(34, 49, 8), (124, 164, 9),
                                    (189, 208, 8), (230, 292, 8)]:
            for waypoint in range(start, end + 1):
                expected[waypoint] = segment
        actual = {i: 0 for i in range(1, 364)}
        for item in schedule:
            for wp in range(item['start_original_wp']+1,
                            item['end_original_wp']+2):
                actual[wp] = item['segment']
        self.assertEqual(actual, expected)
        self.assertNotIn(1, actual.values())  # Hill/boost MUST NOT be selected.
        self.assertEqual(list(actual.values()).count(0), 223)
        self.assertEqual(list(actual.values()).count(8), 99)
        self.assertEqual(list(actual.values()).count(9), 41)
