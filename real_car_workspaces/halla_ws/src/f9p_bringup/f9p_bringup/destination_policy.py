"""Pure-Python RViz click-to-FUSED-waypoint destination policy.

No path replanning, polynomial fitting, or steering control lives here.
All points use the same first-waypoint spherical local tangent approximation as
WaypointRvizVisualizer and gps_waypoint_tracker.
"""
from __future__ import annotations

import csv
import math
from dataclasses import dataclass
from typing import Optional, Sequence, Tuple

EARTH_RADIUS_M = 6378137.0


def read_route_csv(filename: str) -> Tuple[Tuple[float, float], ...]:
    with open(filename, newline='', encoding='utf-8-sig') as stream:
        reader = csv.DictReader(stream)
        if not reader.fieldnames:
            raise ValueError('FUSED waypoint CSV requires a header')
        lookup = {name.strip().lower(): name for name in reader.fieldnames}
        latitude = lookup.get('latitude') or lookup.get('lat')
        longitude = lookup.get('longitude') or lookup.get('lon')
        if not latitude or not longitude:
            raise ValueError('FUSED CSV requires latitude, longitude columns')
        rows = []
        for item in reader:
            try:
                lat, lon = float(item[latitude]), float(item[longitude])
            except (ValueError, TypeError):
                continue
            if math.isfinite(lat) and math.isfinite(lon) and -90 <= lat <= 90 and -180 <= lon <= 180:
                rows.append((lat, lon))
    if len(rows) < 2:
        raise ValueError('Need at least two FUSED waypoints')
    return tuple(rows)


def metric_route(points: Sequence[Tuple[float, float]]) -> Tuple[Tuple[float, float], ...]:
    lat0, lon0 = points[0]
    factor = math.pi / 180 * EARTH_RADIUS_M
    cos_lat0 = math.cos(math.radians(lat0))
    return tuple(((lon - lon0)*factor*cos_lat0, (lat - lat0)*factor) for lat, lon in points)


def local_fix(lat: float, lon: float, origin: Tuple[float, float]) -> Tuple[float, float]:
    lat0, lon0 = origin
    factor = math.pi/180 * EARTH_RADIUS_M
    return ((lon-lon0)*factor*math.cos(math.radians(lat0)), (lat-lat0)*factor)


@dataclass
class GoalState:
    waypoints: Tuple[Tuple[float, float], ...]
    click_tolerance_m: float = 6.0
    stop_radius_m: float = 0.8
    goal_index: Optional[int] = None
    current_index: Optional[int] = None
    position: Optional[Tuple[float, float]] = None
    reached: bool = False

    def __post_init__(self):
        if len(self.waypoints) < 2:
            raise ValueError('Insufficient waypoints')
        if self.click_tolerance_m <= 0 or self.stop_radius_m <= 0:
            raise ValueError('Tolerance and stop radius must be positive')

    def select(self, x: float, y: float) -> Tuple[bool, str]:
        if not math.isfinite(x) or not math.isfinite(y):
            return False, 'Click rejected: non-finite coordinates'
        idx = min(range(len(self.waypoints)),
                  key=lambda i: math.hypot(x-self.waypoints[i][0], y-self.waypoints[i][1]))
        dist = math.hypot(x-self.waypoints[idx][0], y-self.waypoints[idx][1])
        if dist > self.click_tolerance_m:
            return False, f'Click rejected: {dist:.2f}m off FUSED waypoints (limit {self.click_tolerance_m:.1f}m)'
        if self.current_index is not None and idx < self.current_index:
            return False, f'Click rejected: WP {idx+1} is behind current WP {self.current_index+1}'
        self.goal_index = idx
        self.reached = False
        self._check_reached()
        return True, f'Goal WP {idx+1}/{len(self.waypoints)} selected ({dist:.2f}m from click)'

    def update_progress(self, current_index: int):
        self.current_index = max(0, min(int(current_index), len(self.waypoints)-1))
        self._check_reached()

    def update_position(self, x: float, y: float):
        if math.isfinite(x) and math.isfinite(y):
            self.position = (float(x), float(y))
            self._check_reached()

    def distance_m(self) -> Optional[float]:
        if self.position is None or self.goal_index is None:
            return None
        gx, gy = self.waypoints[self.goal_index]
        return math.hypot(self.position[0]-gx, self.position[1]-gy)

    def _check_reached(self):
        if self.goal_index is None or self.reached:
            return
        if self.position is None or self.current_index is None:
            return
        distance = self.distance_m()
        # The original tracker advances the *target* up to 2.8 m early.
        # The independent goal gate therefore also requires actual GPS distance.
        if self.current_index >= max(0, self.goal_index - 1) and distance <= self.stop_radius_m:
            self.reached = True
        elif self.current_index >= self.goal_index + 2:
            # If original target index has advanced beyond the chosen goal,
            # disable drive rather than allow an unbounded overshoot.
            self.reached = True

    @property
    def can_drive(self) -> bool:
        return self.goal_index is not None and not self.reached

    @property
    def destination_wp_number(self) -> int:
        return self.goal_index+1 if self.goal_index is not None else 0
