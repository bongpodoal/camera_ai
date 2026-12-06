"""Regression tests for dedicated live 0x321 Waypoint on TC275 1113_fix."""
import unittest

from fma_aurix_bridge.protocol import (
    CAN_ID_WAYPOINT, COMMAND_CAN_IDS, CAN_ID_MRM, CAN_ID_TRAFFIC,
    FUNCTION_WAYPOINT, REQUEST_ACTIVE_GOOD, TrajectoryRequest,
    decode_trajectory, decode_longitudinal,
)
from fma_aurix_bridge.scheduler import CommandScheduler
from fma_aurix_bridge.transport import DryRunTransport


class LiveWayPointTests(unittest.TestCase):
    def test_all_control_ids_use_fd32_brs(self):
        s = CommandScheduler(DryRunTransport())
        frames = s.step(0.0)
        self.assertEqual({x.can_id for x in frames}, set(COMMAND_CAN_IDS))
        for item in frames:
            self.assertTrue(item.frame.is_fd)
            self.assertTrue(item.frame.bitrate_switch)
            self.assertEqual(len(item.frame.data), 32)
            decoder = (decode_longitudinal if item.can_id in
                       (CAN_ID_MRM, CAN_ID_TRAFFIC) else decode_trajectory)
            self.assertTrue(decoder(item.can_id, item.frame.data)['crc_ok'])
            self.assertFalse(decoder(item.can_id, item.frame.data)['enable'])

    def test_0x321_activates_after_two_neutral_primes_and_fails_closed(self):
        s = CommandScheduler(DryRunTransport(),neutral_prime_cycles=2)
        r = TrajectoryRequest(
            function_id=FUNCTION_WAYPOINT,
            enable=True, request_status=REQUEST_ACTIVE_GOOD,
            course_segment=0,
            c0_m=0.05, c1=0.02, c2_inv_m=0.01, c3_inv_m2=0.001,
            min_speed_kph=0.0, max_speed_kph=2.0,
            valid_length_m=5.0, confidence_pct=100,
        )
        s.update(CAN_ID_WAYPOINT, r, received_at=0.0)
        s.set_armed(True)
        for t, expected in ((0.0, False), (0.05, False), (0.10, True), (0.40, False)):
            sent=s.step(t)
            wp=next(item for item in sent if item.can_id==CAN_ID_WAYPOINT)
            body=decode_trajectory(CAN_ID_WAYPOINT, wp.frame.data)
            self.assertEqual(body['enable'], expected)
            self.assertEqual(body['request_status'], 2 if expected else 0)
            self.assertEqual(body['header'], 0xDE if expected else 0x9E)

if __name__=='__main__':
    unittest.main()
