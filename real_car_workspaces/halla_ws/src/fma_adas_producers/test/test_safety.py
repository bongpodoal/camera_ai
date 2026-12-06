import math

from fma_adas_producers.safety import (
    FUNCTION_AVOIDANCE,
    FUNCTION_MRM,
    FUNCTION_TRAFFIC,
    FUNCTION_WAYPOINT,
    MRM_DIRECTION_BOTH,
    MRM_DIRECTION_FRONT,
    MRM_DIRECTION_NONE,
    MRM_REASON_STALE,
    REQUEST_ACTIVE_DEGRADED,
    REQUEST_ACTIVE_GOOD,
    REQUEST_COMPLETED,
    REQUEST_INACTIVE,
    TRAFFIC_GREEN,
    TRAFFIC_RED,
    TRAFFIC_STOP_REQUIRED,
    TRAJECTORY_PROFILES,
    MrmDecisionEngine,
    TrafficDecisionEngine,
    TrajectoryAdapterPolicy,
    TrajectoryData,
    canonicalize_trajectory,
    classify_scan,
    validate_trajectory,
)


def active_trajectory(function_id, segment, speed=2.0):
    return TrajectoryData(
        function_id=function_id,
        enable=True,
        request_status=REQUEST_ACTIVE_GOOD,
        course_segment=segment,
        max_speed_kph=speed,
        valid_length_m=3.0,
        confidence_pct=100,
    )


def test_avoidance_retains_lifecycle_without_segment_gate():
    profile = TRAJECTORY_PROFILES["avoidance"]
    policy = TrajectoryAdapterPolicy(profile, timeout_sec=0.10)
    assert policy.observe(active_trajectory(FUNCTION_AVOIDANCE, 1), 1.0) is None
    assert policy.output(1.05, True).request_status == REQUEST_ACTIVE_GOOD

    stale = policy.output(1.20, True)
    assert stale.enable
    assert stale.request_status == REQUEST_ACTIVE_DEGRADED
    assert stale.course_segment == 1

    completed = TrajectoryData(
        function_id=FUNCTION_AVOIDANCE,
        request_status=REQUEST_COMPLETED,
        course_segment=0,
    )
    assert policy.observe(completed, 1.21) is None
    assert policy.output(1.22, True).request_status == REQUEST_COMPLETED
    assert policy.output(1.40, True).request_status == REQUEST_INACTIVE


def test_waypoint_stale_and_disarm_are_canonical_inactive():
    profile = TRAJECTORY_PROFILES["waypoint"]
    policy = TrajectoryAdapterPolicy(profile, timeout_sec=0.10)
    policy.observe(active_trajectory(FUNCTION_WAYPOINT, 5, 6.0), 2.0)
    assert policy.output(2.01, False) == TrajectoryData.inactive(FUNCTION_WAYPOINT)
    assert policy.output(2.20, True) == TrajectoryData.inactive(FUNCTION_WAYPOINT)


def test_trajectory_rejects_nonfinite_and_wrong_function():
    profile = TRAJECTORY_PROFILES["waypoint"]
    bad = active_trajectory(FUNCTION_WAYPOINT, 0)
    bad = TrajectoryData(**{**bad.__dict__, "c0_m": math.nan})
    assert "NaN" in validate_trajectory(bad, profile)
    wrong = active_trajectory(FUNCTION_AVOIDANCE, 1)
    assert "function_id" in validate_trajectory(wrong, profile)


def test_disabled_trajectory_is_forced_to_canonical_zero_data():
    profile = TRAJECTORY_PROFILES["avoidance"]
    dirty_release = TrajectoryData(
        function_id=FUNCTION_AVOIDANCE,
        request_status=REQUEST_COMPLETED,
        course_segment=1,
        c0_m=1.0,
        valid_length_m=3.0,
        confidence_pct=80,
        context=7,
    )
    assert "canonical zero" in validate_trajectory(dirty_release, profile)
    clean = canonicalize_trajectory(dirty_release)
    assert validate_trajectory(clean, profile) is None
    assert clean.c0_m == clean.valid_length_m == 0.0
    assert clean.confidence_pct == clean.context == 0


def test_scan_classifier_accepts_infinity_and_detects_corridor_obstacle():
    clear = classify_scan(
        [math.inf] * 9,
        -0.4,
        0.1,
        0.05,
        10.0,
        0.0,
        0.5,
        2.0,
        0.4,
        0.5,
        2,
    )
    assert clear.valid and not clear.blocked
    ranges = [math.inf] * 9
    ranges[3:6] = [1.0, 1.0, 1.0]
    blocked = classify_scan(
        ranges,
        -0.4,
        0.1,
        0.05,
        10.0,
        0.0,
        0.5,
        2.0,
        0.4,
        0.5,
        2,
    )
    assert blocked.valid and blocked.blocked


def test_mrm_is_one_or_aggregated_latched_authority():
    engine = MrmDecisionEngine(2, 2, 2)
    assert engine.decide(True, MRM_DIRECTION_FRONT).request_status == REQUEST_INACTIVE
    active = engine.decide(True, MRM_DIRECTION_BOTH)
    assert active.function_id == FUNCTION_MRM
    assert active.enable and active.request_status == REQUEST_ACTIVE_GOOD
    assert active.min_speed_kph == active.max_speed_kph == 0.0

    fault = engine.decide(
        True, MRM_DIRECTION_NONE, MRM_DIRECTION_FRONT, MRM_REASON_STALE
    )
    assert fault.request_status == REQUEST_ACTIVE_DEGRADED
    assert fault.enable
    assert engine.decide(True, MRM_DIRECTION_NONE).enable
    released = engine.decide(True, MRM_DIRECTION_NONE)
    assert not released.enable and released.request_status == REQUEST_COMPLETED
    assert released.context == 0


def test_traffic_requires_green_and_green_release_is_disabled_completed():
    engine = TrafficDecisionEngine(3, 0.1, 2)
    for index in range(3):
        engine.observe(TRAFFIC_RED, index * 0.01)
    red = engine.decide(0.03, True)
    assert red.function_id == FUNCTION_TRAFFIC
    assert red.enable and red.request_status == REQUEST_ACTIVE_GOOD
    assert red.context & TRAFFIC_STOP_REQUIRED

    stale = engine.decide(0.20, True)
    assert stale.enable and stale.request_status == REQUEST_ACTIVE_DEGRADED
    for index in range(3):
        engine.observe(TRAFFIC_GREEN, 0.21 + index * 0.01)
    green = engine.decide(0.24, True)
    assert not green.enable
    assert green.request_status == REQUEST_COMPLETED
    assert green.context == 0
