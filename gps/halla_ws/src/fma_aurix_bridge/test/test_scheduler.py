import unittest

from fma_aurix_bridge.protocol import (
    CAN_ID_AVOIDANCE,
    CAN_ID_MRM,
    COMMAND_CAN_IDS,
    FUNCTION_AVOIDANCE,
    REQUEST_ACTIVE_GOOD,
    RETIRED_COLLISION_CAN_ID,
    TrajectoryRequest,
    decode_longitudinal,
    decode_trajectory,
)
from fma_aurix_bridge.scheduler import CommandScheduler
from fma_aurix_bridge.transport import CanFrame, DryRunTransport, TransportError


def active_avoidance():
    return TrajectoryRequest(
        function_id=FUNCTION_AVOIDANCE,
        enable=True,
        request_status=REQUEST_ACTIVE_GOOD,
        course_segment=1,
        c1=0.1,
        max_speed_kph=4.0,
        valid_length_m=5.0,
        confidence_pct=90,
    )


def result_for(results, can_id):
    return next(item for item in results if item.can_id == can_id)


class SchedulerTests(unittest.TestCase):
    def test_disarmed_start_sends_all_six_disabled_with_transport_types(self):
        transport = DryRunTransport()
        scheduler = CommandScheduler(transport)
        results = scheduler.step(0.0)
        self.assertEqual(len(results), 6)
        self.assertEqual({item.can_id for item in results}, set(COMMAND_CAN_IDS))
        self.assertFalse(scheduler.armed)
        self.assertTrue(all(not item.active_source for item in results))
        for item in results:
            if item.frame.is_fd:
                decoded = decode_trajectory(item.can_id, item.frame.data)
                self.assertTrue(item.frame.bitrate_switch)
            else:
                decoded = decode_longitudinal(item.can_id, item.frame.data)
                self.assertFalse(item.frame.bitrate_switch)
            self.assertFalse(decoded["enable"])

    def test_two_neutral_primes_then_fresh_active_data(self):
        transport = DryRunTransport()
        scheduler = CommandScheduler(transport, neutral_prime_cycles=2)
        scheduler.step(0.0)
        scheduler.update(CAN_ID_AVOIDANCE, active_avoidance(), received_at=0.04)
        scheduler.set_armed(True)
        first = result_for(scheduler.step(0.05), CAN_ID_AVOIDANCE)
        self.assertFalse(decode_trajectory(CAN_ID_AVOIDANCE, first.frame.data)["enable"])
        scheduler.update(CAN_ID_AVOIDANCE, active_avoidance(), received_at=0.09)
        second = result_for(scheduler.step(0.10), CAN_ID_AVOIDANCE)
        self.assertFalse(decode_trajectory(CAN_ID_AVOIDANCE, second.frame.data)["enable"])
        scheduler.update(CAN_ID_AVOIDANCE, active_avoidance(), received_at=0.14)
        active = result_for(scheduler.step(0.15), CAN_ID_AVOIDANCE)
        self.assertTrue(decode_trajectory(CAN_ID_AVOIDANCE, active.frame.data)["enable"])
        self.assertTrue(active.active_source)
        self.assertEqual(active.sequence, 3)

    def test_stale_source_fails_disabled_and_retains_segment(self):
        transport = DryRunTransport()
        scheduler = CommandScheduler(transport, neutral_prime_cycles=1)
        scheduler.update(CAN_ID_AVOIDANCE, active_avoidance(), received_at=0.0)
        scheduler.set_armed(True)
        scheduler.step(0.0)
        active = result_for(scheduler.step(0.05), CAN_ID_AVOIDANCE)
        self.assertTrue(decode_trajectory(CAN_ID_AVOIDANCE, active.frame.data)["enable"])
        stale = result_for(scheduler.step(0.16), CAN_ID_AVOIDANCE)
        decoded = decode_trajectory(CAN_ID_AVOIDANCE, stale.frame.data)
        self.assertTrue(stale.stale)
        self.assertFalse(stale.active_source)
        self.assertFalse(decoded["enable"])
        self.assertEqual(decoded["course_segment"], 1)

    def test_send_failure_disarms_without_consuming_sequence(self):
        class FailingTransport:
            def send(self, frame):
                del frame
                raise TransportError("injected failure")

        scheduler = CommandScheduler(FailingTransport())
        scheduler.set_armed(True)
        with self.assertRaisesRegex(TransportError, "injected"):
            scheduler.step(0.0)
        self.assertFalse(scheduler.armed)
        self.assertEqual(scheduler.sequences.peek(CAN_ID_MRM), 0)

    def test_transport_rejects_forbidden_id(self):
        with self.assertRaisesRegex(ValueError, "forbidden"):
            CanFrame(RETIRED_COLLISION_CAN_ID, b"\x00" * 8)


if __name__ == "__main__":
    unittest.main()
