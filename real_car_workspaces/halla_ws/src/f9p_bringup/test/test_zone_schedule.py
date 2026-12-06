import json
import tempfile
import unittest
from pathlib import Path
from f9p_bringup.zone_schedule import load_zone_plan


class ZoneScheduleTest(unittest.TestCase):
    def check(self, plan):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "zone_plan.json"
            path.write_text(json.dumps(plan), encoding="utf-8")
            return load_zone_plan(path)

    def base(self, zones=None):
        return {"waypoint_count":363,"default_mode":"NORMAL", "zones": zones or []}

    def test_default_is_empty(self):
        self.assertEqual(self.check(self.base()), [])

    def test_1_based_to_0_based_and_segment_values(self):
        result=self.check(self.base([
            {"start_wp":1,"end_wp":25,"mode":"GPS_ONLY"},
            {"start_wp":26,"end_wp":60,"mode":"NORMAL"},
            {"start_wp":150,"end_wp":175,"mode":"NORMAL_LOW_SPEED"},
        ]))
        self.assertEqual([(r['start_original_wp'],r['end_original_wp'],r['segment']) for r in result],
                          [(0,24,8),(25,59,0),(149,174,9)])

    def test_out_of_range_rejected(self):
        for start,end in [(0,1),(1,364),(10,9),(-1,2)]:
            with self.subTest(start=start,end=end):
                with self.assertRaises(ValueError):
                    self.check(self.base([{'start_wp':start,'end_wp':end,'mode':'GPS_ONLY'}]))

    def test_overlap_or_unsorted_rejected(self):
        for zones in [
            [{'start_wp':1,'end_wp':60,'mode':'GPS_ONLY'},
             {'start_wp':60,'end_wp':70,'mode':'NORMAL_LOW_SPEED'}],
            [{'start_wp':300,'end_wp':363,'mode':'NORMAL'},
             {'start_wp':1,'end_wp':10,'mode':'GPS_ONLY'}],
        ]:
            with self.assertRaises(ValueError):
                self.check(self.base(zones))

    def test_bad_mode_rejected(self):
        with self.assertRaises(ValueError):
            self.check(self.base([{'start_wp':1,'end_wp':2,'mode':'STOP'}]))

    def test_invalid_count_and_bool_rejected(self):
        with self.assertRaises(ValueError):
            self.check({'waypoint_count':364,'default_mode':'NORMAL','zones':[]})
        with self.assertRaises(ValueError):
            self.check(self.base([{'start_wp':True,'end_wp':2,'mode':'NORMAL'}]))

if __name__=='__main__':
    unittest.main()
