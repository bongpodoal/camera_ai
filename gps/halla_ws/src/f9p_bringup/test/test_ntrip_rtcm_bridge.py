import base64
import math
import time
import unittest

from sensor_msgs.msg import NavSatFix, NavSatStatus

from f9p_bringup.ntrip_rtcm_bridge import (
    build_ntrip_request,
    make_gga,
    navsat_fix_to_gga,
    normalize_gga,
    read_ntrip_response,
    serial_devices_are_same,
)


class ChunkSocket:
    def __init__(self, chunks):
        self._chunks = list(chunks)

    def recv(self, _size):
        if not self._chunks:
            return b""
        return self._chunks.pop(0)


class NtripHelpersTest(unittest.TestCase):
    def test_make_gga_has_valid_checksum_and_crlf(self):
        timestamp = time.struct_time((2026, 8, 18, 7, 8, 9, 1, 230, 0))
        sentence = make_gga(37.3, 127.9, 161.3, timestamp)
        self.assertTrue(sentence.startswith(b"$GPGGA,070809.00,"))
        self.assertTrue(sentence.endswith(b"\r\n"))
        body, checksum = sentence[1:-2].split(b"*")
        expected = 0
        for byte in body:
            expected ^= byte
        self.assertEqual(checksum, f"{expected:02X}".encode("ascii"))

    def test_normalize_gga_accepts_gn_and_gp_talkers(self):
        gp = make_gga(37.3, 127.9, 161.3).decode("ascii").strip()
        gn_body = "GNGGA" + gp.split("*", 1)[0][6:]
        gn_checksum = 0
        for character in gn_body:
            gn_checksum ^= ord(character)
        gn = f"${gn_body}*{gn_checksum:02X}"
        self.assertEqual(
            normalize_gga(gn + "\n"),
            (gn + "\r\n").encode("ascii"),
        )
        self.assertEqual(
            normalize_gga(gp),
            (gp + "\r\n").encode("ascii"),
        )
        self.assertIsNone(normalize_gga("$GNRMC,not-gga*00"))
        self.assertIsNone(normalize_gga("$GPGGA,bad-checksum*00"))

    def test_navsat_fix_generates_live_vrs_gga(self):
        fix = NavSatFix()
        fix.status.status = NavSatStatus.STATUS_FIX
        fix.latitude = 37.3
        fix.longitude = 127.9
        fix.altitude = math.nan
        timestamp = time.struct_time((2026, 8, 18, 7, 8, 9, 1, 230, 0))
        sentence = navsat_fix_to_gga(
            fix,
            fallback_altitude_m=161.3,
            now_utc=timestamp,
        )
        self.assertIsNotNone(sentence)
        self.assertIn(b",3718.00000,N,12754.00000,E,", sentence)
        self.assertIn(b",161.3,M,", sentence)

        fix.status.status = NavSatStatus.STATUS_NO_FIX
        self.assertIsNone(navsat_fix_to_gga(fix))

    def test_request_contains_mountpoint_and_basic_auth(self):
        request = build_ntrip_request(
            "caster.example",
            2101,
            "/MOUNT",
            "dummy-user",
            "dummy-password",
        )
        encoded = base64.b64encode(b"dummy-user:dummy-password")
        self.assertIn(b"GET /MOUNT HTTP/1.0\r\n", request)
        self.assertIn(b"Authorization: Basic " + encoded + b"\r\n", request)

    def test_response_parser_returns_initial_rtcm(self):
        socket = ChunkSocket(
            [
                b"HTTP/1.1 200 OK\r\nServer: test\r\n",
                b"\r\n\xd3\x00\x01",
            ]
        )
        first_line, payload = read_ntrip_response(socket)
        self.assertEqual(first_line, "HTTP/1.1 200 OK")
        self.assertEqual(payload, b"\xd3\x00\x01")

    def test_response_parser_accepts_canonical_icy_without_blank_line(self):
        socket = ChunkSocket([b"ICY 200 OK\r\n\xd3\x00\x01"])
        first_line, payload = read_ntrip_response(socket)
        self.assertEqual(first_line, "ICY 200 OK")
        self.assertEqual(payload, b"\xd3\x00\x01")

    def test_response_parser_rejects_source_table(self):
        socket = ChunkSocket(
            [
                b"HTTP/1.1 200 OK\r\n"
                b"Content-Type: gnss/sourcetable\r\n\r\n"
            ]
        )
        with self.assertRaises(ConnectionError):
            read_ntrip_response(socket)

    def test_response_parser_rejects_auth_failure(self):
        socket = ChunkSocket([b"HTTP/1.1 401 Unauthorized\r\n\r\n"])
        with self.assertRaises(ConnectionError):
            read_ntrip_response(socket)

    def test_serial_device_collision_check(self):
        self.assertTrue(
            serial_devices_are_same("/dev/ttyACM0", "/dev/ttyACM0")
        )
        self.assertFalse(
            serial_devices_are_same("/dev/ttyACM0", "/dev/ttyUSB1")
        )


if __name__ == "__main__":
    unittest.main()
