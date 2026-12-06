"""Visualization-only projection of the 59 original GRP road edges.

Source: src(1).zip -> halla_destination_sim/road_edges.json
Coordinates in source are ENU meters anchored at SIM_LAT0/SIM_LON0.
No GPS publisher, planner, or motion control is run here.
"""
import json
import math

R = 6378137.0
SIM_LAT0 = 37.30792010083193
SIM_LON0 = 127.90585749346718
SIM_M_PER_DEG_LAT = math.radians(1.0) * R
SIM_M_PER_DEG_LON = SIM_M_PER_DEG_LAT * 0.7953897063656615


def point_to_fused_map(east_m, north_m, fused_lat0, fused_lon0):
    """GRP ENU -> WGS84 -> FUSED relative XY, in meters."""
    lat = SIM_LAT0 + float(north_m) / SIM_M_PER_DEG_LAT
    lon = SIM_LON0 + float(east_m) / SIM_M_PER_DEG_LON
    x = math.radians(lon - fused_lon0) * R * math.cos(math.radians(fused_lat0))
    y = math.radians(lat - fused_lat0) * R
    return x, y


def load_road_segments(path, fused_lat0, fused_lon0):
    """Return [(x1,y1),(x2,y2),...] suitable for Marker.LINE_LIST."""
    with open(path, encoding='utf-8') as handle:
        data = json.load(handle)
    edges = data.get('edges')
    if not isinstance(edges, list) or not edges:
        raise ValueError('GRP road_edges.json must have nonempty edges')
    segments = []
    for e_idx, edge in enumerate(edges):
        if not isinstance(edge, list) or len(edge) < 2:
            raise ValueError(f'GRP edge {e_idx}: expected at least two vertices')
        local_points = []
        for xy in edge:
            if not isinstance(xy, list) or len(xy) != 2:
                raise ValueError(f'GRP edge {e_idx}: invalid vertex {xy!r}')
            if not all(math.isfinite(float(v)) for v in xy):
                raise ValueError(f'GRP edge {e_idx}: nonfinite vertex')
            local_points.append(point_to_fused_map(*xy, fused_lat0, fused_lon0))
        for p1,p2 in zip(local_points, local_points[1:]):
            segments.extend((p1, p2))
    return len(edges), segments
