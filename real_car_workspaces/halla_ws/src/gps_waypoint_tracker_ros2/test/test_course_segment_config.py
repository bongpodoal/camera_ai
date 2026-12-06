import unittest

from gps_waypoint_tracker_ros2 import course_segment_config as config


class CourseSegmentConfigTest(unittest.TestCase):
    def test_default_schedule_keeps_every_waypoint_in_segment_zero(self):
        ranges, warnings = config.course_segment_ranges_from_json("")
        self.assertEqual(ranges, ())
        self.assertEqual(warnings, ())
        self.assertEqual(config.resolve_course_metadata(5, ranges).segment, 0)
        self.assertEqual(config.resolve_course_metadata(6, ranges).segment, 0)
        self.assertEqual(config.resolve_course_metadata(38, ranges).segment, 0)

    def test_empty_schedule_is_normal_segment_zero(self):
        ranges, warnings = config.course_segment_ranges_from_json('', [])
        self.assertEqual(ranges, ())
        self.assertEqual(warnings, ())
        metadata = config.resolve_course_metadata(123, ranges)
        self.assertEqual(metadata.original_wp_index, 123)
        self.assertEqual(metadata.segment, 0)
        self.assertTrue(metadata.schedule_valid)

    def test_valid_range_preserves_section_and_intersection_subtype(self):
        ranges, warnings = config.normalize_course_segment_ranges(
            [
                {
                    'start_original_wp': 10,
                    'end_original_wp': 20,
                    'segment': 5,
                    'section_id': 'INTERSECTION',
                    'intersection_id': 2,
                }
            ]
        )
        self.assertEqual(warnings, ())
        metadata = config.resolve_course_metadata(15, ranges)
        self.assertEqual(metadata.segment, 5)
        self.assertEqual(metadata.section_id, 'INTERSECTION')
        self.assertEqual(metadata.intersection_id, 2)
        self.assertTrue(metadata.schedule_valid)

    def test_invalid_segment_and_overlap_fail_safely_to_zero(self):
        invalid, warnings = config.normalize_course_segment_ranges(
            [
                {
                    'start_original_wp': 0,
                    'end_original_wp': 9,
                    'segment': 10,
                    'section_id': 'BAD',
                    'intersection_id': -1,
                }
            ]
        )
        self.assertTrue(warnings)
        metadata = config.resolve_course_metadata(5, invalid)
        self.assertEqual(metadata.segment, 0)
        self.assertFalse(metadata.schedule_valid)

        lane_selection, warnings = config.normalize_course_segment_ranges(
            [
                {
                    'start_original_wp': 20,
                    'end_original_wp': 20,
                    'segment': 7,
                    'section_id': 'lane_selection',
                    'intersection_id': -1,
                }
            ]
        )
        metadata = config.resolve_course_metadata(20, lane_selection)
        self.assertEqual(metadata.segment, 7)
        self.assertTrue(metadata.schedule_valid)
        self.assertFalse(warnings)

        overlapping, warnings = config.normalize_course_segment_ranges(
            [
                {
                    'start_original_wp': 0,
                    'end_original_wp': 10,
                    'segment': 1,
                    'section_id': 'A',
                    'intersection_id': -1,
                },
                {
                    'start_original_wp': 10,
                    'end_original_wp': 20,
                    'segment': 3,
                    'section_id': 'B',
                    'intersection_id': -1,
                },
            ]
        )
        self.assertTrue(any('overlapping' in item for item in warnings))
        metadata = config.resolve_course_metadata(10, overlapping)
        self.assertEqual(metadata.segment, 0)
        self.assertFalse(metadata.schedule_valid)

    def test_gps_only_and_normal_low_speed_segments(self):
        ranges, warnings = config.normalize_course_segment_ranges([
            {'start_original_wp': 0, 'end_original_wp': 9, 'segment': 8,
             'section_id': 'GPS_ONLY', 'intersection_id': -1},
            {'start_original_wp': 10, 'end_original_wp': 19, 'segment': 9,
             'section_id': 'NORMAL_LOW_SPEED', 'intersection_id': -1},
        ])
        self.assertFalse(warnings)
        self.assertEqual(config.resolve_course_metadata(0, ranges).segment, 8)
        self.assertEqual(config.resolve_course_metadata(9, ranges).segment, 8)
        self.assertEqual(config.resolve_course_metadata(10, ranges).segment, 9)
        self.assertEqual(config.resolve_course_metadata(19, ranges).segment, 9)
        self.assertEqual(config.resolve_course_metadata(20, ranges).segment, 0)

    def test_bad_json_and_bad_reduced_index_fail_safely(self):
        ranges, warnings = config.course_segment_ranges_from_json('{bad')
        self.assertEqual(ranges, ())
        self.assertTrue(warnings)
        metadata = config.metadata_for_reduced_index((), -1)
        self.assertEqual(metadata.segment, 0)
        self.assertFalse(metadata.schedule_valid)

    def test_reduction_keeps_original_index_and_short_course_boundaries(self):
        ranges, warnings = config.normalize_course_segment_ranges(
            [
                {
                    'start_original_wp': 1,
                    'end_original_wp': 1,
                    'segment': 1,
                    'section_id': 'STATIC_OBSTACLE',
                    'intersection_id': -1,
                }
            ]
        )
        self.assertEqual(warnings, ())
        reduced_x, _, metadata = config.reduce_waypoint_coordinates(
            [0.0, 1.0, 2.0, 5.0],
            [0.0, 0.0, 0.0, 0.0],
            ranges,
            2.8,
        )
        # Rows 1 and 2 are closer than 2.8 m but must be retained as the
        # enter/exit boundaries. Row 3 is retained by normal spacing.
        self.assertEqual(reduced_x, (0.0, 1.0, 2.0, 5.0))
        self.assertEqual(
            [item.original_wp_index for item in metadata],
            [0, 1, 2, 3],
        )
        self.assertEqual([item.segment for item in metadata], [0, 1, 0, 0])


if __name__ == '__main__':
    unittest.main()
