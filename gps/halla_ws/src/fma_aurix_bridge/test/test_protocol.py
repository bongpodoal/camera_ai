import math
import unittest

from fma_aurix_bridge.protocol import (
    CAN_ID_AVOIDANCE,
    CAN_ID_CAMERA,
    CAN_ID_MRM,
    CAN_ID_PARKING,
    CAN_ID_TRAFFIC,
    CAN_ID_WAYPOINT,
    FUNCTION_AVOIDANCE,
    FUNCTION_CAMERA,
    FUNCTION_MRM,
    FUNCTION_PARKING,
    FUNCTION_TRAFFIC,
    FUNCTION_WAYPOINT,
    LongitudinalRequest,
    REQUEST_ACTIVE_GOOD,
    REQUEST_COMPLETED,
    RETIRED_COLLISION_CAN_ID,
    RollingSequences,
    TRAFFIC_SIGNAL_GREEN,
    TrajectoryRequest,
    crc8_sae_j1850,
    decode_avoidance_diagnostic,
    decode_longitudinal,
    decode_sensor_feedback,
    decode_trajectory,
    disabled_request,
    encode_command,
    encode_longitudinal,
    encode_trajectory,
    traffic_context,
)


def binary(hex_text):
    return bytes.fromhex(hex_text)


WAYPOINT_GOLDEN = binary(
    "DE 2A 02 05 00 00 00 3E 00 00 80 BE 0A D7 23 3C "
    "6F 12 03 BB C8 00 68 01 B0 04 5F A5 00 00 00 5E"
)
CAMERA_GOLDEN = binary(
    "D9 00 02 00 00 00 00 00 00 00 00 00 00 00 00 00 "
    "00 00 00 00 00 00 F4 01 B0 04 64 00 00 00 00 93"
)
PARKING_GOLDEN = binary(
    "FC 1F 02 04 00 00 00 00 CD CC CC 3D 00 00 00 00 "
    "00 00 00 00 9C FF 64 00 F4 01 64 00 00 00 00 C4"
)
AVOIDANCE_RELEASE_GOLDEN = binary(
    "BB FF 04 01 00 00 00 00 00 00 00 00 00 00 00 00 "
    "00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 71"
)
MRM_GOLDEN = binary(
    "CD 05 02 00 " + "00 " * 27 + "4B"
)
TRAFFIC_RED_GOLDEN = binary(
    "CA 07 02 00 " + "00 " * 23 + "81 00 00 00 FC"
)
TRAFFIC_COMPLETED_GOLDEN = binary(
    "82 08 04 00 " + "00 " * 27 + "B3"
)


class ProtocolTests(unittest.TestCase):
    def test_waypoint_golden_vector(self):
        request = TrajectoryRequest(
            function_id=FUNCTION_WAYPOINT,
            enable=True,
            request_status=REQUEST_ACTIVE_GOOD,
            course_segment=5,
            c0_m=0.125,
            c1=-0.25,
            c2_inv_m=0.01,
            c3_inv_m2=-0.002,
            min_speed_kph=2.0,
            max_speed_kph=3.6,
            valid_length_m=12.0,
            confidence_pct=95,
            context=0xA5,
        )
        self.assertEqual(
            encode_trajectory(CAN_ID_WAYPOINT, request, 0x2A),
            WAYPOINT_GOLDEN,
        )

    def test_camera_golden_vector(self):
        request = TrajectoryRequest(
            function_id=FUNCTION_CAMERA,
            enable=True,
            request_status=REQUEST_ACTIVE_GOOD,
            max_speed_kph=5.0,
            valid_length_m=12.0,
            confidence_pct=100,
        )
        self.assertEqual(
            encode_trajectory(CAN_ID_CAMERA, request, 0), CAMERA_GOLDEN
        )

    def test_parking_golden_vector(self):
        request = TrajectoryRequest(
            function_id=FUNCTION_PARKING,
            enable=True,
            request_status=REQUEST_ACTIVE_GOOD,
            course_segment=4,
            c1=0.1,
            min_speed_kph=-1.0,
            max_speed_kph=1.0,
            valid_length_m=5.0,
            confidence_pct=100,
        )
        self.assertEqual(
            encode_trajectory(CAN_ID_PARKING, request, 0x1F), PARKING_GOLDEN
        )

    def test_avoidance_release_golden_vector(self):
        request = disabled_request(
            CAN_ID_AVOIDANCE, course_segment=1, completed=True
        )
        self.assertEqual(
            encode_trajectory(CAN_ID_AVOIDANCE, request, 0xFF),
            AVOIDANCE_RELEASE_GOLDEN,
        )

    def test_mrm_canfd32_zero_speed_golden_vector(self):
        request = LongitudinalRequest(
            function_id=FUNCTION_MRM,
            enable=True,
            request_status=REQUEST_ACTIVE_GOOD,
        )
        payload = encode_longitudinal(CAN_ID_MRM, request, 5)
        self.assertEqual(payload, MRM_GOLDEN)
        self.assertEqual(len(payload), 32)
        self.assertEqual(payload[20:24], bytes(4))

    def test_traffic_red_and_completed_golden_vectors(self):
        red = LongitudinalRequest(
            function_id=FUNCTION_TRAFFIC,
            enable=True,
            request_status=REQUEST_ACTIVE_GOOD,
            context=traffic_context(1, stop_required=True),
        )
        self.assertEqual(
            encode_longitudinal(CAN_ID_TRAFFIC, red, 7), TRAFFIC_RED_GOLDEN
        )
        release = disabled_request(CAN_ID_TRAFFIC, completed=True)
        self.assertEqual(
            encode_longitudinal(CAN_ID_TRAFFIC, release, 8),
            TRAFFIC_COMPLETED_GOLDEN,
        )

    def test_active_traffic_green_remains_active_until_producer_completion(self):
        active_green = LongitudinalRequest(
            function_id=FUNCTION_TRAFFIC,
            enable=True,
            request_status=REQUEST_ACTIVE_GOOD,
            max_speed_kph=6.0,
            context=traffic_context(TRAFFIC_SIGNAL_GREEN),
        )
        payload = encode_longitudinal(CAN_ID_TRAFFIC, active_green, 8)
        decoded = decode_longitudinal(CAN_ID_TRAFFIC, payload)
        self.assertTrue(decoded["enable"])
        self.assertEqual(decoded["request_status"], REQUEST_ACTIVE_GOOD)
        self.assertEqual(decoded["max_speed_kph"], 6.0)
        self.assertEqual(decoded["context"] & 0x07, TRAFFIC_SIGNAL_GREEN)

        green_stop = LongitudinalRequest(
            function_id=FUNCTION_TRAFFIC,
            enable=True,
            request_status=REQUEST_ACTIVE_GOOD,
            context=traffic_context(TRAFFIC_SIGNAL_GREEN, stop_required=True),
        )
        decoded = decode_longitudinal(
            CAN_ID_TRAFFIC,
            encode_longitudinal(CAN_ID_TRAFFIC, green_stop, 9),
        )
        self.assertTrue(decoded["enable"])
        self.assertTrue(decoded["context"] & 0x80)

    def test_disabled_longitudinal_is_canonicalized_to_zero_context(self):
        release_with_metadata = LongitudinalRequest(
            function_id=FUNCTION_MRM,
            enable=False,
            request_status=REQUEST_COMPLETED,
            min_speed_kph=4.0,
            max_speed_kph=5.0,
            context=0xA5,
        )
        payload = encode_longitudinal(CAN_ID_MRM, release_with_metadata, 8)
        self.assertEqual(payload[4:31], bytes(27))
        self.assertEqual(payload[1], 8)
        self.assertEqual(payload[2], REQUEST_COMPLETED)
        decoded = decode_longitudinal(CAN_ID_MRM, payload)
        self.assertFalse(decoded["enable"])
        self.assertEqual(decoded["request_status"], REQUEST_COMPLETED)
        self.assertEqual(decoded["context"], 0)

    def test_round_trip_and_crc_rejection(self):
        decoded = decode_trajectory(CAN_ID_WAYPOINT, WAYPOINT_GOLDEN)
        self.assertTrue(decoded["crc_ok"])
        self.assertEqual(decoded["function_id"], FUNCTION_WAYPOINT)
        self.assertEqual(decoded["course_segment"], 5)
        self.assertEqual(decoded["min_speed_kph"], 2.0)
        self.assertEqual(decoded["max_speed_kph"], 3.6)
        self.assertTrue(math.isclose(decoded["c3_inv_m2"], -0.002, rel_tol=1e-6))
        damaged = bytearray(WAYPOINT_GOLDEN)
        damaged[7] ^= 0x01
        with self.assertRaisesRegex(ValueError, "CRC"):
            decode_trajectory(CAN_ID_WAYPOINT, damaged)

    def test_identifier_participates_in_crc(self):
        self.assertEqual(
            crc8_sae_j1850(CAN_ID_WAYPOINT, WAYPOINT_GOLDEN[:31]), 0x5E
        )
        self.assertNotEqual(
            crc8_sae_j1850(CAN_ID_CAMERA, WAYPOINT_GOLDEN[:31]), 0x5E
        )

    def test_semantic_rejections_and_forbidden_identifier(self):
        good = TrajectoryRequest(
            function_id=FUNCTION_AVOIDANCE,
            enable=True,
            request_status=REQUEST_ACTIVE_GOOD,
            max_speed_kph=6.0,
            valid_length_m=3.0,
            confidence_pct=100,
        )
        with self.assertRaisesRegex(ValueError, "retired collision"):
            encode_command(RETIRED_COLLISION_CAN_ID, good, 0)
        too_fast = TrajectoryRequest(**{**good.__dict__, "max_speed_kph": 6.01})
        with self.assertRaisesRegex(ValueError, "<= 6.0"):
            encode_trajectory(CAN_ID_AVOIDANCE, too_fast, 0)
        no_confidence = TrajectoryRequest(**{**good.__dict__, "confidence_pct": 0})
        with self.assertRaisesRegex(ValueError, "confidence"):
            encode_trajectory(CAN_ID_AVOIDANCE, no_confidence, 0)
        bad_segment = TrajectoryRequest(
            function_id=FUNCTION_WAYPOINT,
            enable=True,
            request_status=REQUEST_ACTIVE_GOOD,
            course_segment=10,
            valid_length_m=1.0,
            confidence_pct=100,
        )
        with self.assertRaisesRegex(ValueError, "course_segment"):
            encode_trajectory(CAN_ID_WAYPOINT, bad_segment, 0)

    def test_waypoint_segment_8_and_9_active_canfd32(self):
        for segment in (8, 9):
            req = TrajectoryRequest(function_id=FUNCTION_WAYPOINT,
                enable=True, request_status=REQUEST_ACTIVE_GOOD,
                course_segment=segment, max_speed_kph=2.0,
                valid_length_m=5.0, confidence_pct=100)
            encoded = encode_trajectory(CAN_ID_WAYPOINT, req, 10)
            self.assertEqual(len(encoded), 32)
            decoded = decode_trajectory(CAN_ID_WAYPOINT, encoded)
            self.assertEqual(decoded['course_segment'], segment)
            self.assertTrue(decoded['enable'])
            self.assertTrue(decoded['crc_ok'])

    def test_sequences_are_independent_and_wrap(self):
        sequences = RollingSequences()
        for _ in range(256):
            sequences.commit(CAN_ID_WAYPOINT)
        self.assertEqual(sequences.peek(CAN_ID_WAYPOINT), 0)
        self.assertEqual(sequences.peek(CAN_ID_CAMERA), 0)
        for _ in range(256):
            sequences.commit(CAN_ID_MRM)
        self.assertEqual(sequences.peek(CAN_ID_MRM), 0)
        self.assertEqual(sequences.peek(CAN_ID_TRAFFIC), 0)

    def test_sensor_feedback_decoder(self):
        decoded = decode_sensor_feedback(binary("83 FF 7B 00 00 08 09 DF"))
        self.assertEqual(decoded["speed_kph"], -1.25)
        self.assertEqual(decoded["steering_angle_deg"], 12.3)
        self.assertEqual(decoded["steering_adc_raw"], 2048)
        self.assertEqual(decoded["sequence"], 9)
        self.assertTrue(decoded["estop_active"])

    def test_avoidance_diagnostic_decoder(self):
        decoded = decode_avoidance_diagnostic(binary("01 03 05 00 00 3F FE 02"))
        self.assertEqual(decoded["course_segment"], 1)
        self.assertEqual(decoded["authority_state"], 3)
        self.assertEqual(decoded["longitudinal_mode"], 5)
        self.assertTrue(decoded["receiver_initialized"])
        self.assertTrue(decoded["avoidance_selected"])
        self.assertTrue(decoded["mrm_active"])
        self.assertEqual(decoded["accepted_count_lsb"], 0xFE)
        self.assertEqual(decoded["rejected_count_lsb"], 2)


if __name__ == "__main__":
    unittest.main()
