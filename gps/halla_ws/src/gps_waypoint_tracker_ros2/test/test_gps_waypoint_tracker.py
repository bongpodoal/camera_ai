import math
import os
import tempfile
import unittest
from unittest.mock import patch

import numpy as np
from sensor_msgs.msg import NavSatFix, NavSatStatus
from ublox_msgs.msg import NavPVT

import gps_waypoint_tracker_ros2.gps_waypoint_tracker as tracker
from gps_waypoint_tracker_ros2 import course_segment_config as segment_config


class _FakePublisher:
    def __init__(self):
        self.messages = []

    def publish(self, message):
        self.messages.append(message)


class _FakeStamp:
    def to_msg(self):
        from builtin_interfaces.msg import Time

        return Time()


class _FakeClock:
    def now(self):
        return _FakeStamp()


class _FakeLogger:
    def warning(self, _message):
        pass


class _FakeNode:
    def get_clock(self):
        return _FakeClock()

    def get_logger(self):
        return _FakeLogger()


def make_fix(status=NavSatStatus.STATUS_FIX, variance=0.01):
    message = NavSatFix()
    message.status.status = status
    message.latitude = 37.0
    message.longitude = 127.0
    message.position_covariance_type = (
        NavSatFix.COVARIANCE_TYPE_DIAGONAL_KNOWN
    )
    message.position_covariance[0] = variance
    message.position_covariance[4] = variance
    return message


def make_navpvt(
    carrier_phase,
    h_acc=100,
    differential=True,
    ground_speed_mps=0.0,
    heading_deg=0.0,
    heading_accuracy_deg=180.0,
):
    message = NavPVT()
    message.flags = NavPVT.FLAGS_GNSS_FIX_OK | carrier_phase
    if differential:
        message.flags |= NavPVT.FLAGS_DIFF_SOLN
    message.h_acc = h_acc
    message.g_speed = int(round(ground_speed_mps * 1000.0))
    message.heading = int(round(heading_deg * 100000.0))
    message.head_acc = int(round(heading_accuracy_deg * 100000.0))
    return message


class RtkQualityHelpersTest(unittest.TestCase):
    def test_navsat_covariance_gate_accepts_bounded_known_covariance(self):
        self.assertTrue(
            tracker.navsat_fix_has_bounded_horizontal_covariance(
                make_fix(variance=0.09)
            )
        )
        self.assertFalse(
            tracker.navsat_fix_has_bounded_horizontal_covariance(
                make_fix(variance=0.090001)
            )
        )

        unknown = make_fix()
        unknown.position_covariance_type = NavSatFix.COVARIANCE_TYPE_UNKNOWN
        self.assertFalse(
            tracker.navsat_fix_has_bounded_horizontal_covariance(unknown)
        )

    def test_legacy_gbas_helper_keeps_downloaded_contract(self):
        self.assertTrue(
            tracker.navsat_fix_is_rtk_float_or_fixed(
                make_fix(NavSatStatus.STATUS_GBAS_FIX)
            )
        )
        self.assertFalse(
            tracker.navsat_fix_is_rtk_float_or_fixed(
                make_fix(NavSatStatus.STATUS_FIX)
            )
        )

    def test_navpvt_accepts_float_and_fixed(self):
        self.assertTrue(
            tracker.navpvt_is_rtk_float_or_fixed(
                make_navpvt(NavPVT.CARRIER_PHASE_FLOAT)
            )
        )
        self.assertTrue(
            tracker.navpvt_is_rtk_float_or_fixed(
                make_navpvt(NavPVT.CARRIER_PHASE_FIXED, h_acc=300)
            )
        )

    def test_navpvt_rejects_missing_differential_bad_phase_and_accuracy(self):
        self.assertFalse(
            tracker.navpvt_is_rtk_float_or_fixed(
                make_navpvt(
                    NavPVT.CARRIER_PHASE_FLOAT,
                    differential=False,
                )
            )
        )
        self.assertFalse(
            tracker.navpvt_is_rtk_float_or_fixed(
                make_navpvt(NavPVT.CARRIER_PHASE_NO_SOLUTION)
            )
        )
        self.assertFalse(
            tracker.navpvt_is_rtk_float_or_fixed(
                make_navpvt(NavPVT.CARRIER_PHASE_FIXED, h_acc=301)
            )
        )

    def test_continuous_gate_holds_two_seconds_and_fails_immediately(self):
        ready, since = tracker.update_continuous_quality_gate(
            True, 10.0, None, 2.0
        )
        self.assertFalse(ready)
        self.assertEqual(since, 10.0)

        ready, since = tracker.update_continuous_quality_gate(
            True, 11.999, since, 2.0
        )
        self.assertFalse(ready)
        ready, since = tracker.update_continuous_quality_gate(
            True, 12.0, since, 2.0
        )
        self.assertTrue(ready)

        ready, since = tracker.update_continuous_quality_gate(
            False, 12.001, since, 2.0
        )
        self.assertFalse(ready)
        self.assertIsNone(since)


class TrackerContractRegressionTest(unittest.TestCase):
    def test_initial_target_uses_nearest_route_point(self):
        waypoints = np.array(
            [[0.0, 10.0, 20.0, 30.0], [0.0, 0.0, 0.0, 0.0]]
        )
        self.assertEqual(
            tracker.find_nearest_waypoint_index(19.2, 0.4, waypoints),
            2,
        )

    def test_course_schedule_preserves_original_indices_after_reduction(self):
        ranges, warnings = segment_config.normalize_course_segment_ranges(
            [
                {
                    'start_original_wp': 2,
                    'end_original_wp': 3,
                    'segment': 3,
                    'section_id': 'SUDDEN_STOP',
                    'intersection_id': -1,
                }
            ]
        )
        self.assertEqual(warnings, ())

        handle = tempfile.NamedTemporaryFile(
            mode='w', suffix='.csv', delete=False, encoding='utf-8'
        )
        try:
            # Original row 1 is removed by the 2.8 m spacing reduction.  Rows
            # 2 and 3 must nevertheless keep their original schedule indices.
            handle.write('east,north\n0,0\n1,0\n3,0\n6,0\n')
            handle.close()
            with patch.object(tracker, 'loginfo'):
                points, metadata = tracker.build_reduced_waypoints(
                    handle.name,
                    ranges,
                    return_metadata=True,
                )
        finally:
            handle.close()
            os.unlink(handle.name)

        self.assertEqual(points.shape, (2, 3))
        self.assertEqual(
            [item.original_wp_index for item in metadata],
            [0, 2, 3],
        )
        self.assertEqual([item.segment for item in metadata], [0, 3, 3])
        self.assertEqual(metadata[1].section_id, 'SUDDEN_STOP')
        self.assertEqual(metadata[1].intersection_id, -1)

    def test_course_boundary_is_never_removed_by_spacing_reduction(self):
        ranges, warnings = segment_config.normalize_course_segment_ranges(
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
        handle = tempfile.NamedTemporaryFile(
            mode='w', suffix='.csv', delete=False, encoding='utf-8'
        )
        try:
            # Every geometric gap is below 2.8 m.  Rows 1 and 2 are still
            # retained because they are the enter/exit boundaries of segment 1.
            handle.write('east,north\n0,0\n1,0\n2,0\n')
            handle.close()
            with patch.object(tracker, 'loginfo'):
                _, metadata = tracker.build_reduced_waypoints(
                    handle.name,
                    ranges,
                    return_metadata=True,
                )
        finally:
            handle.close()
            os.unlink(handle.name)

        self.assertEqual(
            [item.original_wp_index for item in metadata],
            [0, 1, 2],
        )
        self.assertEqual([item.segment for item in metadata], [0, 1, 0])

    def test_invalid_and_overlapping_schedule_fails_to_segment_zero(self):
        invalid, warnings = segment_config.normalize_course_segment_ranges(
            [
                {
                    'start_original_wp': 10,
                    'end_original_wp': 20,
                    'segment': 9,
                    'section_id': 'INVALID',
                    'intersection_id': -1,
                }
            ]
        )
        self.assertTrue(warnings)
        metadata = segment_config.resolve_course_metadata(12, invalid)
        self.assertEqual(metadata.segment, 0)
        self.assertFalse(metadata.schedule_valid)

        overlapping, warnings = segment_config.normalize_course_segment_ranges(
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
        self.assertTrue(any('overlapping' in warning for warning in warnings))
        metadata = segment_config.resolve_course_metadata(10, overlapping)
        self.assertEqual(metadata.segment, 0)
        self.assertFalse(metadata.schedule_valid)

    def test_empty_schedule_and_bad_json_default_to_segment_zero(self):
        ranges, warnings = segment_config.course_segment_ranges_from_json('', [])
        self.assertEqual(ranges, ())
        self.assertEqual(warnings, ())
        self.assertEqual(
            segment_config.resolve_course_metadata(42, ranges).segment,
            0,
        )

        ranges, warnings = segment_config.course_segment_ranges_from_json('{bad')
        self.assertEqual(ranges, ())
        self.assertTrue(warnings)
        self.assertEqual(
            segment_config.resolve_course_metadata(42, ranges).segment,
            0,
        )

    def test_intersection_subtype_remains_internal_metadata(self):
        ranges, warnings = segment_config.normalize_course_segment_ranges(
            [
                {
                    'start_original_wp': 30,
                    'end_original_wp': 40,
                    'segment': 5,
                    'section_id': 'INTERSECTION',
                    'intersection_id': 2,
                }
            ]
        )
        self.assertEqual(warnings, ())
        metadata = segment_config.resolve_course_metadata(35, ranges)
        self.assertEqual(metadata.segment, 5)
        self.assertEqual(metadata.section_id, 'INTERSECTION')
        self.assertEqual(metadata.intersection_id, 2)

    def test_route_tangent_always_points_to_increasing_index(self):
        waypoints = np.array(
            [[0.0, -1.0, -3.0], [0.0, -1.0, -1.0]]
        )
        middle = tracker.route_tangent_vector(waypoints, 1)
        final = tracker.route_tangent_vector(waypoints, 2)
        np.testing.assert_allclose(middle, [-1.0, 0.0])
        np.testing.assert_allclose(final, [-1.0, 0.0])

    def test_navpvt_motion_heading_uses_clockwise_from_north(self):
        north = tracker.navpvt_motion_heading_vector(1.0, 0.0, 1.0)
        east = tracker.navpvt_motion_heading_vector(1.0, 90.0, 1.0)
        np.testing.assert_allclose(north, [0.0, 1.0], atol=1e-12)
        np.testing.assert_allclose(east, [1.0, 0.0], atol=1e-12)
        self.assertIsNone(
            tracker.navpvt_motion_heading_vector(0.2, 90.0, 1.0)
        )
        self.assertIsNone(
            tracker.navpvt_motion_heading_vector(1.0, 90.0, 15.01)
        )

    def test_motion_heading_requirement_has_speed_hysteresis(self):
        required = tracker.update_motion_heading_required(False, 0.49)
        self.assertFalse(required)
        required = tracker.update_motion_heading_required(required, 0.50)
        self.assertTrue(required)
        required = tracker.update_motion_heading_required(required, 0.31)
        self.assertTrue(required)
        required = tracker.update_motion_heading_required(required, 0.29)
        self.assertFalse(required)

    def test_stationary_uses_route_tangent_and_moving_invalid_fails_closed(self):
        waypoints = np.array([[0.0, -2.0], [0.0, -2.0]])
        vector, source = tracker.select_vehicle_heading_vector(
            waypoints, 0, 0.0, 0.0, 180.0, False
        )
        self.assertEqual(source, 'route-tangent')
        np.testing.assert_allclose(
            vector,
            [-math.sqrt(0.5), -math.sqrt(0.5)],
        )

        vector, source = tracker.select_vehicle_heading_vector(
            waypoints, 0, 1.0, 90.0, 20.0, True
        )
        self.assertIsNone(vector)
        self.assertEqual(source, 'moving-heading-invalid')

        vector, source = tracker.select_vehicle_heading_vector(
            waypoints, 0, 1.0, 225.0, 2.0, True
        )
        self.assertEqual(source, 'navpvt-motion')
        np.testing.assert_allclose(
            vector,
            [-math.sqrt(0.5), -math.sqrt(0.5)],
            atol=1e-12,
        )

    def test_heading_dropout_hold_is_bounded_and_recovers(self):
        valid = np.array([1.0, 0.0])
        vector, source, remembered, invalid_since = (
            tracker.apply_heading_dropout_hold(
                valid, 'navpvt-motion', None, None, 10.0, 0.6
            )
        )
        np.testing.assert_allclose(vector, valid)
        self.assertEqual(source, 'navpvt-motion')
        self.assertIsNone(invalid_since)

        vector, source, remembered, invalid_since = (
            tracker.apply_heading_dropout_hold(
                None, 'moving-heading-invalid', remembered, None, 10.1, 0.6
            )
        )
        np.testing.assert_allclose(vector, valid)
        self.assertEqual(source, 'moving-heading-invalid-held')
        self.assertEqual(invalid_since, 10.1)

        vector, source, remembered, invalid_since = (
            tracker.apply_heading_dropout_hold(
                None, 'moving-heading-invalid', remembered,
                invalid_since, 10.71, 0.6
            )
        )
        self.assertIsNone(vector)
        self.assertEqual(source, 'moving-heading-invalid')

        recovered = np.array([0.0, 1.0])
        vector, source, remembered, invalid_since = (
            tracker.apply_heading_dropout_hold(
                recovered, 'navpvt-motion', remembered,
                invalid_since, 10.72, 0.6
            )
        )
        np.testing.assert_allclose(vector, recovered)
        self.assertIsNone(invalid_since)

    def test_lift_mode_forces_route_tangent_over_motion_heading(self):
        waypoints = np.array([[0.0, 2.0], [0.0, 0.0]])
        vector, source = tracker.select_vehicle_heading_vector(
            waypoints,
            0,
            1.0,
            180.0,
            1.0,
            True,
            force_route_tangent=True,
        )
        np.testing.assert_allclose(vector, [1.0, 0.0])
        self.assertEqual(source, 'forced-route-tangent')

    def test_neutral_trajectory_preserves_gps_can_contract(self):
        message = tracker.build_neutral_trajectory_message()
        self.assertFalse(message.enable)
        self.assertEqual(message.function_id, 6)
        self.assertEqual(message.request_status, 0)
        self.assertEqual(message.course_segment, 0)
        self.assertEqual(message.min_speed_kph, 0.0)
        self.assertEqual(message.max_speed_kph, 0.0)
        self.assertEqual(message.valid_length_m, 0.0)
        self.assertEqual(
            (
                message.c0_m,
                message.c1,
                message.c2_inv_m,
                message.c3_inv_m2,
            ),
            (0.0, 0.0, 0.0, 0.0),
        )

    def test_bad_fix_does_not_advance_or_resnap_and_publishes_neutral(self):
        saved = {
            name: getattr(tracker, name)
            for name in (
                'ros_node',
                'trajectory_pub',
                'rtk_ready_pub',
                'rtk_ready',
                'rtk_ready_candidate_since',
                'latest_navpvt_quality_ok',
                'last_navpvt_monotonic',
                'current_waypoint_index',
                'initial_snap_done',
                'last_fix_time_sec',
                'estimated_speed_mps',
                'filtered_steering_angle',
            )
        }
        saved_x = list(tracker.current_x)
        saved_y = list(tracker.current_y)
        try:
            trajectory_pub = _FakePublisher()
            ready_pub = _FakePublisher()
            tracker.ros_node = _FakeNode()
            tracker.trajectory_pub = trajectory_pub
            tracker.rtk_ready_pub = ready_pub
            tracker.rtk_ready = True
            tracker.rtk_ready_candidate_since = 90.0
            tracker.latest_navpvt_quality_ok = True
            tracker.last_navpvt_monotonic = 100.0
            tracker.current_waypoint_index = 17
            tracker.initial_snap_done = True
            tracker.current_x[:] = [1.0, 2.0]
            tracker.current_y[:] = [3.0, 4.0]

            bad_fix = make_fix(variance=0.5)
            with patch.object(tracker.time, 'monotonic', return_value=100.1):
                tracker.gps_callback(bad_fix)

            self.assertFalse(tracker.rtk_ready)
            self.assertEqual(tracker.current_waypoint_index, 17)
            self.assertTrue(tracker.initial_snap_done)
            self.assertEqual(tracker.current_x, [])
            self.assertEqual(tracker.current_y, [])
            self.assertTrue(trajectory_pub.messages)
            self.assertFalse(trajectory_pub.messages[-1].enable)
            self.assertEqual(trajectory_pub.messages[-1].max_speed_kph, 0.0)
        finally:
            for name, value in saved.items():
                setattr(tracker, name, value)
            tracker.current_x[:] = saved_x
            tracker.current_y[:] = saved_y

    def test_pure_pursuit_and_polynomial_math_are_unchanged(self):
        expected = math.degrees(math.atan2(0.5, 2.0))
        self.assertAlmostEqual(
            tracker.pure_pursuit_steering_deg(30.0, 2.0, 0.5),
            expected,
        )
        self.assertEqual(tracker.vehicle_frame_xy(0.0, -2.0, 0.0), (0.0, 2.0))

        waypoints = np.array(
            [[1.0, 2.0, 3.0, 4.0], [0.5, 1.0, 1.5, 2.0]]
        )
        fit = tracker.compute_trajectory_poly(
            0.0, 0.0, 0.0, waypoints, 0, 10.0, 3
        )
        self.assertIsNotNone(fit)
        self.assertEqual(fit['point_count'], 4)
        for x in (1.0, 2.5, 4.0):
            y = (
                fit['c0']
                + fit['c1'] * x
                + fit['c2'] * x * x
                + fit['c3'] * x * x * x
            )
            # World +y is vehicle-left while the preserved SAE local +y is
            # vehicle-right, so the fitted lateral value is negative here.
            self.assertAlmostEqual(y, -0.5 * x, places=10)

    def test_trajectory_fit_uses_real_x_zero_lateral_anchor(self):
        # start_index is deliberately two waypoints ahead of the vehicle.
        # The old implementation used only x=9,12,15 and extrapolated c0.
        waypoints = np.array(
            [[0.0, 3.0, 6.0, 9.0, 12.0, 15.0],
             [1.0, 1.0, 1.0, 1.0, 1.0, 1.0]]
        )
        fit = tracker.compute_trajectory_poly(
            5.0, 0.0, 0.0, waypoints, 3, 10.0, 3
        )
        self.assertIsNotNone(fit)
        # World +y is vehicle-left, therefore local SAE +y is -1 m.
        self.assertAlmostEqual(fit['anchor_lateral_m'], -1.0, places=10)
        self.assertAlmostEqual(fit['c0'], -1.0, places=10)
        self.assertGreaterEqual(fit['point_count'], 3)
        self.assertGreater(fit['sample_count'], fit['point_count'])

    def test_trajectory_fit_rejects_two_original_waypoints(self):
        waypoints = np.array([[1.0, 5.0], [0.0, 0.0]])
        fit = tracker.compute_trajectory_poly(
            0.0, 0.0, 0.0, waypoints, 1, 10.0, 3
        )
        self.assertIsNone(fit)

    def test_trajectory_fit_backtracks_from_leading_target_index(self):
        waypoints = np.array(
            [[0.0, 3.0, 6.0, 9.0, 12.0, 15.0],
             [0.0, 0.0, 0.0, 0.0, 0.0, 0.0]]
        )
        fit = tracker.compute_trajectory_poly(
            5.0, 0.0, 0.0, waypoints, 4, 10.0, 3
        )
        self.assertIsNotNone(fit)
        self.assertAlmostEqual(fit['c0'], 0.0, places=10)
        self.assertAlmostEqual(fit['c1'], 0.0, places=10)
        self.assertGreaterEqual(fit['fit_valid_len_m'], 9.0)

    def test_traj_fd_cruise_default_is_two_kph(self):
        self.assertAlmostEqual(tracker.CRUISE_SPEED_MPS * 3.6, 2.0)

    def test_vehicle_wheelbase_default_is_confirmed_value(self):
        self.assertAlmostEqual(tracker.WHEELBASE_M, 0.44)


if __name__ == '__main__':
    unittest.main()
