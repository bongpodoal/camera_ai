"""Local, heading-independent route projection; no ROS dependencies."""
import math


def project_progress(x, y, waypoints, previous, corridor_m=3.0,
                     forward_m=12.0, ambiguity_m=0.25):
    """Return (last passed vertex, next vertex, distance), or None.

    Search a bounded forward arc from the last passed vertex. Reject ambiguous
    nonlocal candidates rather than jumping to a different branch.
    """
    n = len(waypoints[0])
    if n < 2 or not all(math.isfinite(v) for v in (x, y)):
        return None
    previous = max(0, min(int(previous), n-1))
    start = max(0, min(previous-1, n-2))
    candidates = []
    arc = 0.0
    for i in range(start, n-1):
        ax, ay = float(waypoints[0][i]), float(waypoints[1][i])
        dx = float(waypoints[0][i+1])-ax
        dy = float(waypoints[1][i+1])-ay
        length = math.hypot(dx, dy)
        if not math.isfinite(length) or length < 1e-6:
            continue
        if arc > forward_m:
            break
        t = max(0., min(1., ((x-ax)*dx+(y-ay)*dy)/(length*length)))
        s = arc+t*length
        distance = math.hypot(x-ax-t*dx, y-ay-t*dy)
        if s <= forward_m and distance <= corridor_m:
            candidates.append((distance, s, i, t))
        arc += length
    if not candidates:
        return None
    best = min(candidates)
    distance, s, i, t = best
    if any(abs(other[1]-s)>=4.0 and other[0]<=distance+ambiguity_m
           for other in candidates):
        return None
    passed = max(previous, i + int(t >= 1.0-1e-6))
    return passed, min(passed+1, n-1), distance


def reacquire_progress(x, y, waypoints, corridor_m=3.0, ambiguity_m=0.25,
                       separation_m=4.0):
    """2026-12-01: global re-acquisition after the local projection was lost.

    Search the whole route for the closest segment within corridor_m.  Return
    the vertex index to restart progress from, or None when nothing is inside
    the corridor or a second, distinct part of the route (arc distance >=
    separation_m) is almost as close (loop crossings / parallel legs).
    """
    n = len(waypoints[0])
    if n < 2 or not all(math.isfinite(v) for v in (x, y)):
        return None
    candidates = []
    arc = 0.0
    for i in range(n-1):
        ax, ay = float(waypoints[0][i]), float(waypoints[1][i])
        dx = float(waypoints[0][i+1])-ax
        dy = float(waypoints[1][i+1])-ay
        length = math.hypot(dx, dy)
        if not math.isfinite(length) or length < 1e-6:
            continue
        t = max(0., min(1., ((x-ax)*dx+(y-ay)*dy)/(length*length)))
        distance = math.hypot(x-ax-t*dx, y-ay-t*dy)
        if distance <= corridor_m:
            candidates.append((distance, arc+t*length, i))
        arc += length
    if not candidates:
        return None
    distance, s, i = min(candidates)
    if any(abs(other[1]-s) >= separation_m and other[0] <= distance+ambiguity_m
           for other in candidates):
        return None
    return i
