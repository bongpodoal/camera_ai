"""Pure-Python codec for the 2026-11-13 TC275 FD+BRS control contract.

This module mirrors ``Can_TrajectoryFd.c``, ``Adas_Input.c`` and
``Can_SpeedTx.c`` in the active AURIX project.  It has no ROS or SocketCAN
dependency and is therefore the single testable wire-format source of truth.
"""

from __future__ import annotations

from dataclasses import dataclass
import math
import struct
from typing import Dict, Final, Mapping


# PC -> AURIX, standard 11-bit identifiers.
CAN_ID_MRM: Final = 0x310
CAN_ID_PARKING: Final = 0x312
CAN_ID_TRAFFIC: Final = 0x313
CAN_ID_CAMERA: Final = 0x320
CAN_ID_WAYPOINT: Final = 0x321
CAN_ID_AVOIDANCE: Final = 0x322

# AURIX -> PC diagnostics/feedback used by this bridge.
CAN_ID_SENSOR_FEEDBACK: Final = 0x130
CAN_ID_AVOIDANCE_DIAGNOSTIC: Final = 0x136

FUNCTION_CAMERA: Final = 1
FUNCTION_TRAFFIC: Final = 2
FUNCTION_AVOIDANCE: Final = 3
FUNCTION_PARKING: Final = 4
FUNCTION_MRM: Final = 5
FUNCTION_WAYPOINT: Final = 6

REQUEST_INACTIVE: Final = 0
REQUEST_READY: Final = 1
REQUEST_ACTIVE_GOOD: Final = 2
REQUEST_ACTIVE_DEGRADED: Final = 3
REQUEST_COMPLETED: Final = 4
REQUEST_ABORTED: Final = 5
REQUEST_FAULT: Final = 6

HEADER_VERSION_1: Final = 0x80
HEADER_ENABLE: Final = 0x40
HEADER_ATOMIC: Final = 0x20
HEADER_LATERAL_VALID: Final = 0x10
HEADER_LONGITUDINAL_VALID: Final = 0x08

TRAJECTORY_FD_LENGTH: Final = 32
CLASSIC_COMMAND_LENGTH: Final = 8
CRC8_POLY: Final = 0x1D
CRC8_INIT: Final = 0xFF
CRC8_XOROUT: Final = 0xFF

TRAFFIC_SIGNAL_UNKNOWN: Final = 0
TRAFFIC_SIGNAL_RED: Final = 1
TRAFFIC_SIGNAL_GREEN: Final = 2
TRAFFIC_SIGNAL_YELLOW: Final = 3
TRAFFIC_STOP_REQUIRED_MASK: Final = 0x80

TRAJECTORY_FUNCTION_BY_ID: Final[Mapping[int, int]] = {
    CAN_ID_CAMERA: FUNCTION_CAMERA,
    CAN_ID_WAYPOINT: FUNCTION_WAYPOINT,
    CAN_ID_PARKING: FUNCTION_PARKING,
    CAN_ID_AVOIDANCE: FUNCTION_AVOIDANCE,
}
LONGITUDINAL_FUNCTION_BY_ID: Final[Mapping[int, int]] = {
    CAN_ID_MRM: FUNCTION_MRM,
    CAN_ID_TRAFFIC: FUNCTION_TRAFFIC,
}
# 1113_fix: MRM(0x310) and Traffic(0x313) are also CAN FD+BRS 32B,
# not legacy classic-CAN 8B. Feedback 0x130/0x136 remains classic CAN.
FD_CAN_IDS: Final = frozenset(TRAJECTORY_FUNCTION_BY_ID) | frozenset(LONGITUDINAL_FUNCTION_BY_ID)
CLASSIC_CAN_IDS: Final = frozenset()
COMMAND_CAN_IDS: Final = FD_CAN_IDS
RETIRED_COLLISION_CAN_ID: Final = 785
FORBIDDEN_CAN_IDS: Final = frozenset({RETIRED_COLLISION_CAN_ID})


@dataclass(frozen=True)
class TrajectoryRequest:
    """Physical-unit representation of one 32-byte trajectory command."""

    function_id: int
    enable: bool = False
    request_status: int = REQUEST_INACTIVE
    course_segment: int = 0
    c0_m: float = 0.0
    c1: float = 0.0
    c2_inv_m: float = 0.0
    c3_inv_m2: float = 0.0
    min_speed_kph: float = 0.0
    max_speed_kph: float = 0.0
    valid_length_m: float = 0.0
    confidence_pct: int = 0
    context: int = 0


@dataclass(frozen=True)
class LongitudinalRequest:
    """Physical-unit representation of an MRM or Traffic constraint."""

    function_id: int
    enable: bool = False
    request_status: int = REQUEST_INACTIVE
    min_speed_kph: float = 0.0
    max_speed_kph: float = 0.0
    context: int = 0


def crc8_sae_j1850(can_id: int, data: bytes) -> int:
    """Return SAE-J1850 CRC-8 over ID-high, ID-low and the payload body."""

    _validate_standard_id(can_id)
    crc = CRC8_INIT
    for value in bytes(((can_id >> 8) & 0xFF, can_id & 0xFF)) + bytes(data):
        crc ^= value
        for _ in range(8):
            crc = (((crc << 1) ^ CRC8_POLY) if crc & 0x80 else (crc << 1)) & 0xFF
    return crc ^ CRC8_XOROUT


def _validate_standard_id(can_id: int) -> None:
    if not isinstance(can_id, int) or not 0 <= can_id <= 0x7FF:
        raise ValueError("CAN identifier must be an 11-bit integer")
    if can_id in FORBIDDEN_CAN_IDS:
        raise ValueError("retired collision CAN ID is not received by active AURIX")


def _u8(value: int, name: str) -> int:
    if not isinstance(value, int) or isinstance(value, bool) or not 0 <= value <= 0xFF:
        raise ValueError(f"{name} must be an integer in 0..255")
    return value


def _finite(value: float, name: str) -> float:
    value = float(value)
    if not math.isfinite(value):
        raise ValueError(f"{name} must be finite")
    return value


def _scaled_s16(value: float, scale: float, name: str) -> int:
    value = _finite(value, name)
    scaled = int(round(value * scale))
    if not -32768 <= scaled <= 32767:
        raise ValueError(f"{name} is outside signed 16-bit wire range")
    return scaled


def _active_status(enable: bool, status: int) -> None:
    _u8(status, "request_status")
    if enable and status not in (REQUEST_ACTIVE_GOOD, REQUEST_ACTIVE_DEGRADED):
        raise ValueError("enabled command requires request_status 2 or 3")
    if not enable and status not in (REQUEST_INACTIVE, REQUEST_READY, REQUEST_COMPLETED):
        raise ValueError("disabled command permits request_status 0, 1, or 4")


def validate_trajectory(can_id: int, request: TrajectoryRequest) -> None:
    """Validate the same semantic boundaries enforced by the TC275 decoder."""

    _validate_standard_id(can_id)
    if can_id not in TRAJECTORY_FUNCTION_BY_ID:
        raise ValueError(f"0x{can_id:03X} is not a TRAJ_FD input")
    expected_function = TRAJECTORY_FUNCTION_BY_ID[can_id]
    if int(request.function_id) != expected_function:
        raise ValueError(
            f"0x{can_id:03X} requires function_id={expected_function}"
        )
    _active_status(bool(request.enable), int(request.request_status))
    _u8(int(request.course_segment), "course_segment")
    _u8(int(request.confidence_pct), "confidence_pct")
    _u8(int(request.context), "context")

    coefficients = (
        (_finite(request.c0_m, "c0_m"), 3.0, "c0_m"),
        (_finite(request.c1, "c1"), 2.0, "c1"),
        (_finite(request.c2_inv_m, "c2_inv_m"), 5.0, "c2_inv_m"),
        (_finite(request.c3_inv_m2, "c3_inv_m2"), 5.0, "c3_inv_m2"),
    )
    minimum = _finite(request.min_speed_kph, "min_speed_kph")
    maximum = _finite(request.max_speed_kph, "max_speed_kph")
    length = _finite(request.valid_length_m, "valid_length_m")

    if request.enable:
        if can_id == CAN_ID_WAYPOINT and int(request.course_segment) > 9:
            raise ValueError("active WayPoint course_segment must be in 0..9")
        for value, limit, name in coefficients:
            if abs(value) > limit:
                raise ValueError(f"{name} exceeds AURIX limit +/-{limit}")
        if minimum < -1.0 or maximum > 13.0 or minimum > maximum:
            raise ValueError("active speed envelope must satisfy -1 <= min <= max <= 13 km/h")
        if can_id == CAN_ID_AVOIDANCE and maximum > 6.0:
            raise ValueError("active Avoidance max_speed_kph must be <= 6.0")
        maximum_length = 10.0 if can_id == CAN_ID_AVOIDANCE else 12.0
        if not 0.50 <= length <= maximum_length:
            raise ValueError(
                f"active valid_length_m must be in 0.50..{maximum_length:.2f}"
            )
        if not 1 <= int(request.confidence_pct) <= 100:
            raise ValueError("active confidence_pct must be in 1..100")
    else:
        disabled_values = tuple(value for value, _, _ in coefficients) + (
            minimum,
            maximum,
            length,
            float(request.confidence_pct),
            float(request.context),
        )
        if any(value != 0.0 for value in disabled_values):
            raise ValueError("disabled trajectory heartbeat must contain zero data/context")


def encode_trajectory(can_id: int, request: TrajectoryRequest, sequence: int) -> bytes:
    """Encode an exact 32-byte FD+BRS payload for one trajectory input."""

    validate_trajectory(can_id, request)
    header = (
        HEADER_VERSION_1
        | HEADER_LATERAL_VALID
        | HEADER_LONGITUDINAL_VALID
        | int(request.function_id)
    )
    if can_id in (CAN_ID_PARKING, CAN_ID_AVOIDANCE):
        header |= HEADER_ATOMIC
    if request.enable:
        header |= HEADER_ENABLE

    min_x100 = _scaled_s16(request.min_speed_kph, 100.0, "min_speed_kph")
    max_x100 = _scaled_s16(request.max_speed_kph, 100.0, "max_speed_kph")
    length_cm = int(round(float(request.valid_length_m) * 100.0))
    if not 0 <= length_cm <= 0xFFFF:
        raise ValueError("valid_length_m is outside unsigned 16-bit centimetre range")
    body = struct.pack(
        "<BBBBffffhhHBB3x",
        header,
        int(sequence) & 0xFF,
        int(request.request_status),
        int(request.course_segment),
        float(request.c0_m),
        float(request.c1),
        float(request.c2_inv_m),
        float(request.c3_inv_m2),
        min_x100,
        max_x100,
        length_cm,
        int(request.confidence_pct),
        int(request.context),
    )
    if len(body) != 31:
        raise AssertionError(f"unexpected trajectory body size {len(body)}")
    return body + bytes((crc8_sae_j1850(can_id, body),))


def decode_trajectory(can_id: int, payload: bytes, *, verify_crc: bool = True) -> Dict[str, object]:
    """Decode a 32-byte trajectory payload into physical units."""

    _validate_standard_id(can_id)
    if can_id not in FD_CAN_IDS:
        raise ValueError(f"0x{can_id:03X} is not a TRAJ_FD input")
    payload = bytes(payload)
    if len(payload) != TRAJECTORY_FD_LENGTH:
        raise ValueError("TRAJ_FD payload must be exactly 32 bytes")
    crc_ok = crc8_sae_j1850(can_id, payload[:31]) == payload[31]
    if verify_crc and not crc_ok:
        raise ValueError("TRAJ_FD CRC mismatch")
    values = struct.unpack("<BBBBffffhhHBB3x", payload[:31])
    header = values[0]
    return {
        "header": header,
        "version_1": bool(header & HEADER_VERSION_1),
        "enable": bool(header & HEADER_ENABLE),
        "atomic": bool(header & HEADER_ATOMIC),
        "lateral_valid": bool(header & HEADER_LATERAL_VALID),
        "longitudinal_valid": bool(header & HEADER_LONGITUDINAL_VALID),
        "function_id": header & 0x07,
        "sequence": values[1],
        "request_status": values[2],
        "course_segment": values[3],
        "c0_m": values[4],
        "c1": values[5],
        "c2_inv_m": values[6],
        "c3_inv_m2": values[7],
        "min_speed_kph": values[8] / 100.0,
        "max_speed_kph": values[9] / 100.0,
        "valid_length_m": values[10] / 100.0,
        "confidence_pct": values[11],
        "context": values[12],
        "reserved": payload[28:31],
        "crc": payload[31],
        "crc_ok": crc_ok,
    }


def _encode_compact_speed(speed_kph: float) -> int:
    speed = _finite(speed_kph, "speed_kph")
    raw = int(round(speed * 10.0 + 10.0))
    if not 0 <= raw <= 0xFF:
        raise ValueError("speed is outside compact wire range")
    decoded = raw * 0.1 - 1.0
    if abs(decoded - speed) > 0.051:
        raise ValueError("speed cannot be represented at 0.1 km/h resolution")
    return raw


def _decode_compact_speed(raw: int) -> float:
    return int(raw) * 0.1 - 1.0


def traffic_context(
    signal: int,
    *,
    lane: int = 0,
    phase: int = 0,
    stop_required: bool = False,
) -> int:
    """Build byte 5 of the Traffic command."""

    if not 0 <= int(signal) <= 7:
        raise ValueError("traffic signal must be in 0..7")
    if not 0 <= int(lane) <= 3:
        raise ValueError("traffic lane must be in 0..3")
    if not 0 <= int(phase) <= 3:
        raise ValueError("traffic phase must be in 0..3")
    return (
        (int(signal) & 0x07)
        | ((int(lane) & 0x03) << 3)
        | ((int(phase) & 0x03) << 5)
        | (TRAFFIC_STOP_REQUIRED_MASK if stop_required else 0)
    )


def normalize_longitudinal(can_id: int, request: LongitudinalRequest) -> LongitudinalRequest:
    """Canonicalize disabled releases without inventing producer state.

    Active GREEN is valid in the AURIX Traffic contract.  In particular, the
    stop-line controller keeps Traffic active during its ten-result GREEN
    confirmation and controlled release ramp.  A producer that wants to
    release the overlay must explicitly publish Completed/Inactive.
    """
    if not request.enable:
        # AURIX ignores appContext for an inactive request, but canonical zero
        # bytes prevent an old producer's release metadata becoming wire state.
        return LongitudinalRequest(
            function_id=int(request.function_id),
            enable=False,
            request_status=int(request.request_status),
        )
    return request


def validate_longitudinal(can_id: int, request: LongitudinalRequest) -> None:
    _validate_standard_id(can_id)
    if can_id not in LONGITUDINAL_FUNCTION_BY_ID:
        raise ValueError(f"0x{can_id:03X} is not a longitudinal input")
    expected_function = LONGITUDINAL_FUNCTION_BY_ID[can_id]
    if int(request.function_id) != expected_function:
        raise ValueError(
            f"0x{can_id:03X} requires function_id={expected_function}"
        )
    _active_status(bool(request.enable), int(request.request_status))
    _u8(int(request.context), "context")
    minimum = _finite(request.min_speed_kph, "min_speed_kph")
    maximum = _finite(request.max_speed_kph, "max_speed_kph")

    if request.enable:
        if minimum < -1.0 or maximum > 13.0 or minimum > maximum:
            raise ValueError("active speed envelope must satisfy -1 <= min <= max <= 13 km/h")
        if can_id == CAN_ID_MRM and (minimum != 0.0 or maximum != 0.0):
            raise ValueError("MRM active command requires exact zero speed envelope")
    elif minimum != 0.0 or maximum != 0.0 or int(request.context) != 0:
        raise ValueError("disabled longitudinal heartbeat must contain zero data/context")


def encode_longitudinal(can_id: int, request: LongitudinalRequest, sequence: int) -> bytes:
    """Encode 1113_fix MRM/Traffic as 32-byte CAN FD+BRS frames.

    Wire image: header, u8 sequence, u8 request_status, u8 segment=0,
    four float32 coefficient zeros, signed speed x100 (LE),
    validLength=0, confidence=0, context, 3 reserved zeros, CRC8.
    No legacy compact-speed encoding is used on these IDs.
    """
    request = normalize_longitudinal(can_id, request)
    validate_longitudinal(can_id, request)
    header = HEADER_VERSION_1 | int(request.function_id)
    if request.enable:
        header |= HEADER_ENABLE | HEADER_LONGITUDINAL_VALID
    body = struct.pack(
        "<BBBBffffhhHBB3x",
        header,
        int(sequence) & 0xFF,
        int(request.request_status),
        0,  # MRM / Traffic do not produce course segment
        0.0, 0.0, 0.0, 0.0,  # all four polynomial coefficients must be zero
        _scaled_s16(request.min_speed_kph, 100.0, "min_speed_kph"),
        _scaled_s16(request.max_speed_kph, 100.0, "max_speed_kph"),
        0,  # ValidLengthCm
        0,  # Confidence
        int(request.context),
    )
    if len(body) != 31:
        raise AssertionError("unexpected longitudinal FD length")
    return body + bytes((crc8_sae_j1850(can_id, body),))


def decode_longitudinal(can_id: int, payload: bytes, *, verify_crc: bool = True) -> Dict[str, object]:
    """Decode 1113_fix FD32 MRM/Traffic (not historical CAN8 format)."""
    _validate_standard_id(can_id)
    if can_id not in LONGITUDINAL_FUNCTION_BY_ID:
        raise ValueError(f"0x{can_id:03X} is not a longitudinal input")
    payload = bytes(payload)
    if len(payload) != TRAJECTORY_FD_LENGTH:
        raise ValueError("longitudinal FD payload must be exactly 32 bytes")
    crc_ok = crc8_sae_j1850(can_id, payload[:31]) == payload[31]
    if verify_crc and not crc_ok:
        raise ValueError("longitudinal FD CRC mismatch")
    values = struct.unpack("<BBBBffffhhHBB3x", payload[:31])
    header = values[0]
    return {
        "header": header,
        "version_1": bool(header & HEADER_VERSION_1),
        "enable": bool(header & HEADER_ENABLE),
        "atomic": bool(header & HEADER_ATOMIC),
        "lateral_valid": bool(header & HEADER_LATERAL_VALID),
        "longitudinal_valid": bool(header & HEADER_LONGITUDINAL_VALID),
        "function_id": header & 0x07,
        "sequence": values[1],
        "request_status": values[2],
        "course_segment": values[3],
        "c0_m": values[4],
        "c1": values[5],
        "c2_inv_m": values[6],
        "c3_inv_m2": values[7],
        "min_speed_kph": values[8] / 100.0,
        "max_speed_kph": values[9] / 100.0,
        "valid_length_m": values[10] / 100.0,
        "confidence_pct": values[11],
        "context": values[12],
        "crc": payload[31],
        "crc_ok": crc_ok,
    }


def disabled_request(can_id: int, *, course_segment: int = 0, completed: bool = False):
    """Return a canonical zero-data heartbeat for one command identifier."""

    _validate_standard_id(can_id)
    status = REQUEST_COMPLETED if completed else REQUEST_INACTIVE
    if can_id in TRAJECTORY_FUNCTION_BY_ID:
        return TrajectoryRequest(
            function_id=TRAJECTORY_FUNCTION_BY_ID[can_id],
            request_status=status,
            course_segment=int(course_segment),
        )
    if can_id in LONGITUDINAL_FUNCTION_BY_ID:
        return LongitudinalRequest(
            function_id=LONGITUDINAL_FUNCTION_BY_ID[can_id],
            request_status=status,
        )
    raise ValueError(f"0x{can_id:03X} is not an AURIX command input")


def encode_command(can_id: int, request, sequence: int) -> bytes:
    """All six control identifiers are FD+BRS 32B in 1113_fix."""
    if can_id in TRAJECTORY_FUNCTION_BY_ID:
        if not isinstance(request, TrajectoryRequest):
            raise TypeError("trajectory FD identifiers require TrajectoryRequest")
        return encode_trajectory(can_id, request, sequence)
    if can_id in LONGITUDINAL_FUNCTION_BY_ID:
        if not isinstance(request, LongitudinalRequest):
            raise TypeError("longitudinal FD identifiers require LongitudinalRequest")
        return encode_longitudinal(can_id, request, sequence)
    _validate_standard_id(can_id)
    raise ValueError(f"0x{can_id:03X} is not an AURIX command input")


def decode_sensor_feedback(payload: bytes) -> Dict[str, object]:
    """Decode TC275 SensorFeedback (0x130, ``<hhHBB``)."""

    payload = bytes(payload)
    if len(payload) != 8:
        raise ValueError("SensorFeedback payload must be exactly 8 bytes")
    speed_x100, steering_x10, adc_raw, sequence, flags = struct.unpack("<hhHBB", payload)
    if flags & 0xF0 != 0xD0:
        raise ValueError(f"invalid SensorFeedback signature 0x{flags:02X}")
    return {
        "speed_kph": speed_x100 / 100.0,
        "steering_angle_deg": steering_x10 / 10.0,
        "steering_adc_raw": adc_raw,
        "sequence": sequence,
        "flags": flags,
        "speed_valid": bool(flags & 0x01),
        "steering_valid": bool(flags & 0x02),
        "pc_control_active": bool(flags & 0x04),
        "estop_active": bool(flags & 0x08),
    }


def decode_avoidance_diagnostic(payload: bytes) -> Dict[str, object]:
    """Decode TC275 avoidance diagnostic (0x136, classic DLC 8)."""

    payload = bytes(payload)
    if len(payload) != 8:
        raise ValueError("AvoidanceDiagnostic payload must be exactly 8 bytes")
    flags = payload[5]
    return {
        "course_segment": payload[0],
        "authority_state": payload[1],
        "longitudinal_mode": payload[2],
        "raw_reject_reason": payload[3],
        "payload_reject_reason": payload[4],
        "flags": flags,
        "receiver_initialized": bool(flags & 0x01),
        "has_packet": bool(flags & 0x02),
        "payload_valid": bool(flags & 0x04),
        "raw_fresh": bool(flags & 0x08),
        "avoidance_selected": bool(flags & 0x10),
        "mrm_active": bool(flags & 0x20),
        "accepted_count_lsb": payload[6],
        "rejected_count_lsb": payload[7],
    }


class RollingSequences:
    """Independent rolling sequence state for every command CAN identifier."""

    def __init__(self) -> None:
        self._next = {can_id: 0 for can_id in COMMAND_CAN_IDS}

    def peek(self, can_id: int) -> int:
        if can_id not in self._next:
            _validate_standard_id(can_id)
            raise ValueError(f"0x{can_id:03X} has no command sequence")
        return self._next[can_id]

    def commit(self, can_id: int) -> int:
        current = self.peek(can_id)
        mask = 0xFF if can_id in FD_CAN_IDS else 0x1F
        self._next[can_id] = (current + 1) & mask
        return current

    def reset(self) -> None:
        for can_id in self._next:
            self._next[can_id] = 0

    def snapshot(self) -> Dict[int, int]:
        return dict(self._next)
