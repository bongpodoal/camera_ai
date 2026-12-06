"""Pure safety policies shared by the ROS2 producer nodes.

This module intentionally has no ROS imports so it can be unit-tested on a
development PC.  It mirrors the input limits in the 2026-08-24 AURIX
``Can_TrajectoryFd`` and ``Adas_Input`` implementations.
"""

from __future__ import annotations

from dataclasses import dataclass
import math
from typing import Iterable, Optional


REQUEST_INACTIVE = 0
REQUEST_READY = 1
REQUEST_ACTIVE_GOOD = 2
REQUEST_ACTIVE_DEGRADED = 3
REQUEST_COMPLETED = 4
REQUEST_ABORTED = 5
REQUEST_FAULT = 6

FUNCTION_CAMERA = 1
FUNCTION_TRAFFIC = 2
FUNCTION_AVOIDANCE = 3
FUNCTION_PARKING = 4
FUNCTION_MRM = 5
FUNCTION_WAYPOINT = 6

SEGMENT_STRAIGHT = 0
SEGMENT_STATIC_OBSTACLE = 1
SEGMENT_PARKING = 4

TRAFFIC_UNKNOWN = 0
TRAFFIC_RED = 1
TRAFFIC_GREEN = 2
TRAFFIC_YELLOW = 3
TRAFFIC_STOP_REQUIRED = 0x80

MRM_DIRECTION_NONE = 0
MRM_DIRECTION_FRONT = 1
MRM_DIRECTION_REAR = 2
MRM_DIRECTION_BOTH = 3
MRM_PHASE_INACTIVE = 0
MRM_PHASE_ACTIVE = 1
MRM_PHASE_RELEASING = 2
MRM_PHASE_FAULT = 3
MRM_REASON_OBSTACLE = 0
MRM_REASON_STALE = 1
MRM_REASON_INVALID = 2
MRM_REASON_CONFIG = 3
MRM_RELEASE_NONE = 0
MRM_RELEASE_NOMINAL = 1


@dataclass(frozen=True)
class TrajectoryData:
    function_id: int
    enable: bool = False
    request_status: int = REQUEST_INACTIVE
    course_segment: int = SEGMENT_STRAIGHT
    c0_m: float = 0.0
    c1: float = 0.0
    c2_inv_m: float = 0.0
    c3_inv_m2: float = 0.0
    min_speed_kph: float = 0.0
    max_speed_kph: float = 0.0
    valid_length_m: float = 0.0
    confidence_pct: int = 0
    context: int = 0

    @classmethod
    def inactive(cls, function_id: int) -> "TrajectoryData":
        return cls(function_id=function_id)

    @classmethod
    def degraded_stop(
        cls,
        function_id: int,
        course_segment: int,
        valid_length_m: float = 3.0,
        context: int = 0,
    ) -> "TrajectoryData":
        return cls(
            function_id=function_id,
            enable=True,
            request_status=REQUEST_ACTIVE_DEGRADED,
            course_segment=course_segment,
            valid_length_m=valid_length_m,
            confidence_pct=100,
            context=context,
        )


@dataclass(frozen=True)
class TrajectoryProfile:
    name: str
    function_id: int
    max_speed_kph: float
    max_valid_length_m: float
    fallback_segment: int
    hold_active_on_fault: bool


TRAJECTORY_PROFILES = {
    "camera": TrajectoryProfile(
        "camera", FUNCTION_CAMERA, 13.0, 12.0, SEGMENT_STRAIGHT, False
    ),
    "waypoint": TrajectoryProfile(
        "waypoint", FUNCTION_WAYPOINT, 13.0, 12.0, SEGMENT_STRAIGHT, False
    ),
    "parking": TrajectoryProfile(
        "parking", FUNCTION_PARKING, 13.0, 12.0, SEGMENT_PARKING, True
    ),
    "avoidance": TrajectoryProfile(
        "avoidance", FUNCTION_AVOIDANCE, 6.0, 10.0,
        SEGMENT_STATIC_OBSTACLE, True
    ),
}


def validate_trajectory(
    command: TrajectoryData, profile: TrajectoryProfile
) -> Optional[str]:
    """Return a rejection reason, or ``None`` for an AURIX-safe command."""

    if int(command.function_id) != profile.function_id:
        return "function_id does not match adapter profile"
    if not 0 <= int(command.course_segment) <= 9:
        return "course_segment must be in 0..9"
    if not 0 <= int(command.context) <= 255:
        return "context must be in 0..255"
    values = (
        command.c0_m,
        command.c1,
        command.c2_inv_m,
        command.c3_inv_m2,
        command.min_speed_kph,
        command.max_speed_kph,
        command.valid_length_m,
    )
    if not all(math.isfinite(float(value)) for value in values):
        return "trajectory contains NaN or infinity"
    limits = (
        (command.c0_m, 3.0, "c0_m"),
        (command.c1, 2.0, "c1"),
        (command.c2_inv_m, 5.0, "c2_inv_m"),
        (command.c3_inv_m2, 5.0, "c3_inv_m2"),
    )
    for value, limit, name in limits:
        if abs(float(value)) > limit:
            return f"{name} exceeds AURIX safety limit"

    active = int(command.request_status) in (
        REQUEST_ACTIVE_GOOD,
        REQUEST_ACTIVE_DEGRADED,
    )
    if bool(command.enable) != active:
        return "enable and request_status disagree"
    if not active and int(command.request_status) not in (
        REQUEST_INACTIVE,
        REQUEST_READY,
        REQUEST_COMPLETED,
    ):
        return "disabled command has an invalid request_status"
    if not -1.0 <= float(command.min_speed_kph):
        return "min_speed_kph is below the AURIX limit"
    if float(command.max_speed_kph) > profile.max_speed_kph:
        return "max_speed_kph exceeds the channel limit"
    if float(command.min_speed_kph) > float(command.max_speed_kph):
        return "speed envelope is inverted"
    if not active and (
        float(command.min_speed_kph) != 0.0
        or float(command.max_speed_kph) != 0.0
    ):
        return "disabled heartbeat must have an exact zero speed envelope"
    if active and not (
        0.50 <= float(command.valid_length_m) <= profile.max_valid_length_m
    ):
        return "active valid_length_m is outside the channel limit"
    if not active and not (
        0.0 <= float(command.valid_length_m) <= profile.max_valid_length_m
    ):
        return "disabled valid_length_m is outside the channel limit"
    confidence = int(command.confidence_pct)
    if not 0 <= confidence <= 100:
        return "confidence_pct must be in 0..100"
    if active and confidence == 0:
        return "active trajectory needs non-zero confidence"
    if not active and any(
        float(value) != 0.0
        for value in (
            command.c0_m,
            command.c1,
            command.c2_inv_m,
            command.c3_inv_m2,
            command.valid_length_m,
            command.confidence_pct,
            command.context,
        )
    ):
        return "disabled trajectory heartbeat must contain canonical zero data/context"
    return None


def canonicalize_trajectory(command: TrajectoryData) -> TrajectoryData:
    """Zero every non-semantic field of a disabled trajectory heartbeat."""

    if command.enable:
        return command
    return TrajectoryData(
        function_id=int(command.function_id),
        enable=False,
        request_status=int(command.request_status),
        course_segment=int(command.course_segment),
    )


class TrajectoryAdapterPolicy:
    """Validate a source and retain event ownership until explicit completion."""

    def __init__(self, profile: TrajectoryProfile, timeout_sec: float) -> None:
        self.profile = profile
        self.timeout_sec = max(0.05, float(timeout_sec))
        self.last_command: Optional[TrajectoryData] = None
        self.last_rx_time: Optional[float] = None
        self.last_input_valid = False
        self.event_active = False
        self.event_segment = profile.fallback_segment
        self.last_error: Optional[str] = None

    def observe(self, command: TrajectoryData, now_sec: float) -> Optional[str]:
        self.last_rx_time = float(now_sec)
        command = canonicalize_trajectory(command)
        error = validate_trajectory(command, self.profile)
        self.last_input_valid = error is None
        self.last_error = error
        if error is not None:
            return error

        self.last_command = command
        if command.enable and command.request_status in (
            REQUEST_ACTIVE_GOOD,
            REQUEST_ACTIVE_DEGRADED,
        ):
            self.event_active = True
            self.event_segment = int(command.course_segment)
        elif command.request_status in (REQUEST_COMPLETED, REQUEST_INACTIVE):
            self.event_active = False
        return None

    def output(self, now_sec: float, armed: bool) -> TrajectoryData:
        if not armed:
            return TrajectoryData.inactive(self.profile.function_id)

        fresh = (
            self.last_rx_time is not None
            and float(now_sec) - self.last_rx_time <= self.timeout_sec
        )
        if fresh and self.last_input_valid and self.last_command is not None:
            return self.last_command

        if self.profile.hold_active_on_fault and self.event_active:
            return TrajectoryData.degraded_stop(
                self.profile.function_id,
                self.event_segment,
                min(3.0, self.profile.max_valid_length_m),
            )
        return TrajectoryData.inactive(self.profile.function_id)


@dataclass(frozen=True)
class ScanClassification:
    valid: bool
    blocked: bool
    valid_fraction: float
    obstacle_beams: int


def _wrapped_angle(angle_rad: float) -> float:
    return math.atan2(math.sin(angle_rad), math.cos(angle_rad))


def classify_scan(
    ranges: Iterable[float],
    angle_min_rad: float,
    angle_increment_rad: float,
    range_min_m: float,
    range_max_m: float,
    center_angle_rad: float,
    half_cone_rad: float,
    trigger_distance_m: float,
    corridor_half_width_m: float,
    min_valid_fraction: float,
    min_obstacle_beams: int,
) -> ScanClassification:
    """Classify a front- or rear-facing 2D LiDAR safety sector."""

    values = tuple(float(value) for value in ranges)
    metadata = (
        angle_min_rad,
        angle_increment_rad,
        range_min_m,
        range_max_m,
        center_angle_rad,
        half_cone_rad,
        trigger_distance_m,
        corridor_half_width_m,
        min_valid_fraction,
    )
    if (
        not values
        or not all(math.isfinite(float(value)) for value in metadata)
        or angle_increment_rad == 0.0
        or range_max_m <= range_min_m
        or half_cone_rad <= 0.0
        or trigger_distance_m <= 0.0
        or corridor_half_width_m <= 0.0
    ):
        return ScanClassification(False, False, 0.0, 0)

    sector_beams = 0
    valid_beams = 0
    obstacle_beams = 0
    for index, distance_m in enumerate(values):
        angle = angle_min_rad + index * angle_increment_rad
        relative = _wrapped_angle(angle - center_angle_rad)
        if abs(relative) > half_cone_rad:
            continue
        sector_beams += 1
        positive_infinity = math.isinf(distance_m) and distance_m > 0.0
        finite_valid = (
            math.isfinite(distance_m)
            and range_min_m <= distance_m <= range_max_m
        )
        if not (positive_infinity or finite_valid):
            continue
        valid_beams += 1
        if not finite_valid or distance_m > trigger_distance_m:
            continue
        longitudinal = distance_m * math.cos(relative)
        lateral = distance_m * math.sin(relative)
        if longitudinal >= 0.0 and abs(lateral) <= corridor_half_width_m:
            obstacle_beams += 1

    valid_fraction = valid_beams / sector_beams if sector_beams else 0.0
    valid = sector_beams > 0 and valid_fraction >= min_valid_fraction
    blocked = valid and obstacle_beams >= max(1, int(min_obstacle_beams))
    return ScanClassification(valid, blocked, valid_fraction, obstacle_beams)


def encode_mrm_context(
    direction: int,
    phase: int,
    reason: int,
    release_target: int = MRM_RELEASE_NONE,
) -> int:
    """Pack the documented MRM B5 front/rear ownership context."""

    return (
        ((int(direction) & 0x03) << 6)
        | ((int(phase) & 0x03) << 4)
        | ((int(reason) & 0x03) << 2)
        | (int(release_target) & 0x03)
    )


@dataclass(frozen=True)
class ConstraintData:
    function_id: int
    enable: bool = False
    request_status: int = REQUEST_INACTIVE
    min_speed_kph: float = 0.0
    max_speed_kph: float = 0.0
    context: int = 0


class MrmDecisionEngine:
    """One logical MRM authority aggregating both physical LiDARs."""

    def __init__(
        self,
        trigger_confirm_count: int = 2,
        clear_confirm_count: int = 3,
        completed_heartbeat_count: int = 3,
    ) -> None:
        self.trigger_confirm_count = max(1, int(trigger_confirm_count))
        self.clear_confirm_count = max(1, int(clear_confirm_count))
        self.completed_heartbeat_count = max(
            1, int(completed_heartbeat_count)
        )
        self.trigger_count = 0
        self.clear_count = 0
        self.completion_remaining = 0
        self.latched = False
        self.last_direction = MRM_DIRECTION_NONE

    def decide(
        self,
        armed: bool,
        blocked_direction: int,
        fault_direction: int = MRM_DIRECTION_NONE,
        fault_reason: int = MRM_REASON_STALE,
    ) -> ConstraintData:
        if not armed:
            self.trigger_count = 0
            self.clear_count = 0
            self.completion_remaining = 0
            self.latched = False
            return ConstraintData(FUNCTION_MRM)

        if fault_direction != MRM_DIRECTION_NONE:
            self.latched = True
            self.last_direction = int(fault_direction)
            self.clear_count = 0
            self.completion_remaining = 0
            return ConstraintData(
                FUNCTION_MRM,
                True,
                REQUEST_ACTIVE_DEGRADED,
                0.0,
                0.0,
                encode_mrm_context(
                    fault_direction, MRM_PHASE_FAULT, fault_reason
                ),
            )

        if blocked_direction != MRM_DIRECTION_NONE:
            self.trigger_count += 1
            self.clear_count = 0
            self.completion_remaining = 0
            self.last_direction = int(blocked_direction)
            if self.latched or self.trigger_count >= self.trigger_confirm_count:
                self.latched = True
                return ConstraintData(
                    FUNCTION_MRM,
                    True,
                    REQUEST_ACTIVE_GOOD,
                    0.0,
                    0.0,
                    encode_mrm_context(
                        blocked_direction,
                        MRM_PHASE_ACTIVE,
                        MRM_REASON_OBSTACLE,
                    ),
                )
            return ConstraintData(FUNCTION_MRM)

        self.trigger_count = 0
        if self.latched:
            self.clear_count += 1
            if self.clear_count < self.clear_confirm_count:
                return ConstraintData(
                    FUNCTION_MRM,
                    True,
                    REQUEST_ACTIVE_GOOD,
                    0.0,
                    0.0,
                    encode_mrm_context(
                        self.last_direction,
                        MRM_PHASE_ACTIVE,
                        MRM_REASON_OBSTACLE,
                    ),
                )
            self.latched = False
            self.clear_count = 0
            self.completion_remaining = self.completed_heartbeat_count

        if self.completion_remaining > 0:
            self.completion_remaining -= 1
            return ConstraintData(
                FUNCTION_MRM,
                False,
                REQUEST_COMPLETED,
                0.0,
                0.0,
                # Disabled compact-CAN heartbeats use the bridge's canonical
                # all-zero payload fields, including context.
                0,
            )
        return ConstraintData(FUNCTION_MRM)


class TrafficDecisionEngine:
    """Debounced red/yellow stop latch with explicit green release."""

    def __init__(
        self,
        debounce_count: int = 3,
        stale_sec: float = 0.50,
        completed_heartbeat_count: int = 3,
        lane_id: int = 0,
    ) -> None:
        self.debounce_count = max(1, int(debounce_count))
        self.stale_sec = max(0.05, float(stale_sec))
        self.completed_heartbeat_count = max(
            1, int(completed_heartbeat_count)
        )
        self.lane_id = max(0, min(3, int(lane_id)))
        self.candidate = TRAFFIC_UNKNOWN
        self.candidate_count = 0
        self.last_signal_time: Optional[float] = None
        self.latched = False
        self.stop_signal = TRAFFIC_UNKNOWN
        self.completion_remaining = 0

    def observe(self, signal: int, now_sec: float) -> None:
        signal = int(signal)
        if signal not in (
            TRAFFIC_UNKNOWN,
            TRAFFIC_RED,
            TRAFFIC_YELLOW,
            TRAFFIC_GREEN,
        ):
            return
        self.last_signal_time = float(now_sec)
        if signal == self.candidate:
            self.candidate_count += 1
        else:
            self.candidate = signal
            self.candidate_count = 1
        if self.candidate_count < self.debounce_count:
            return

        if signal in (TRAFFIC_RED, TRAFFIC_YELLOW):
            self.latched = True
            self.stop_signal = signal
            self.completion_remaining = 0
        elif signal == TRAFFIC_GREEN and self.latched:
            self.latched = False
            self.stop_signal = TRAFFIC_UNKNOWN
            self.completion_remaining = self.completed_heartbeat_count

    def decide(self, now_sec: float, armed: bool) -> ConstraintData:
        if not armed:
            self.latched = False
            self.completion_remaining = 0
            return ConstraintData(FUNCTION_TRAFFIC)

        if self.latched:
            stale = (
                self.last_signal_time is None
                or float(now_sec) - self.last_signal_time > self.stale_sec
            )
            context = (
                (self.stop_signal & 0x07)
                | ((self.lane_id & 0x03) << 3)
                | TRAFFIC_STOP_REQUIRED
            )
            return ConstraintData(
                FUNCTION_TRAFFIC,
                True,
                REQUEST_ACTIVE_DEGRADED if stale else REQUEST_ACTIVE_GOOD,
                0.0,
                0.0,
                context,
            )

        if self.completion_remaining > 0:
            self.completion_remaining -= 1
            # Green release is deliberately a canonical disabled Completed
            # frame with context=0; this avoids a zero-speed active overlay.
            return ConstraintData(
                FUNCTION_TRAFFIC,
                False,
                REQUEST_COMPLETED,
                0.0,
                0.0,
                0,
            )
        return ConstraintData(FUNCTION_TRAFFIC)
