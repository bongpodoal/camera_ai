"""Strictly validated, human-friendly 1-based FUSED waypoint zone schedule.

No changes to trajectory fitting or position control. Invalid schedules abort
live launch rather than silently enabling a wrong zone on a real vehicle.
"""
import json
from pathlib import Path

ALLOWED_MODES = {"NORMAL": 0, "GPS_ONLY": 8, "NORMAL_LOW_SPEED": 9}
EXPECTED_WAYPOINT_COUNT = 363


def load_zone_plan(path):
    with Path(path).open(encoding="utf-8") as stream:
        plan = json.load(stream)
    if not isinstance(plan, dict):
        raise ValueError("Zone plan must be a JSON object")
    if plan.get("waypoint_count") != EXPECTED_WAYPOINT_COUNT:
        raise ValueError("Zone waypoint_count must equal FUSED 363")
    if plan.get("default_mode") != "NORMAL":
        raise ValueError("Unassigned waypoints must default to NORMAL")
    zones = plan.get("zones")
    if not isinstance(zones, list):
        raise ValueError("zones must be a list")
    previous_end = 0
    converted = []
    for number, zone in enumerate(zones, start=1):
        if not isinstance(zone, dict):
            raise ValueError(f"Zone {number}: expected a JSON object")
        start, end, mode = (zone.get("start_wp"), zone.get("end_wp"),
                            zone.get("mode"))
        if isinstance(start, bool) or not isinstance(start, int) or isinstance(end, bool) or not isinstance(end, int):
            raise ValueError(f"Zone {number}: start_wp/end_wp must be integers")
        if not 1 <= start <= end <= EXPECTED_WAYPOINT_COUNT:
            raise ValueError(f"Zone {number}: expected 1 <= start_wp <= end_wp <= 363")
        if not isinstance(mode, str) or mode not in ALLOWED_MODES:
            raise ValueError(f"Zone {number}: mode must be NORMAL/GPS_ONLY/NORMAL_LOW_SPEED")
        if start <= previous_end:
            raise ValueError("Zones must be in ascending order with no overlaps")
        previous_end = end
        converted.append({"start_original_wp": start - 1,
                          "end_original_wp": end - 1,
                          "segment": ALLOWED_MODES[mode],
                          "section_id": str(zone.get("section_id", mode)),
                          "intersection_id": -1})
    return converted


def zone_ranges_json(path):
    return json.dumps(load_zone_plan(path), ensure_ascii=False, separators=(",", ":"))
