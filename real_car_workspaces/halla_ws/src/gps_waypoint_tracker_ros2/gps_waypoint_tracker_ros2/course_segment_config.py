"""Competition-course segment schedule edited in one place.

``COURSE_SEGMENT_RANGES`` contains optional competition event-entry ranges.
The default is intentionally empty so standalone GPS driving keeps every
waypoint in segment 0.  Each configured dictionary must contain these fields:

* ``start_original_wp``: first original CSV data-row index (zero based)
* ``end_original_wp``: last original CSV data-row index (inclusive)
* ``segment``: AURIX segment value, 0 through 9
* ``section_id``: operator-defined section label retained as internal metadata
* ``intersection_id``: -1 when not an intersection, otherwise 0, 1, or 2

The tracker keeps the original CSV row index even after waypoint distance
reduction, so these ranges do not need to be converted to reduced indices.
Unlisted points use segment 0.  Invalid or overlapping entries fail safely to
segment 0 at the affected waypoint; they never select an event segment.

Segment contract:
    0 Straight / normal nominal driving
    1 Hill / GPS
    2 Traffic longitudinal overlay (Classical CAN 0x313)
    3 Avoidance trajectory authority (CAN FD 0x322)
    4 T Parking trajectory authority (CAN FD 0x312)
    5 MRM stop overlay (Classical CAN 0x310)
    6 Parallel Parking trajectory authority (CAN FD 0x311)
    7 Lane Selection trajectory authority (CAN FD 0x323)
    8 GPS Only (GPS source required)
    9 Normal Low Speed (same Camera/GPS selection as Normal, AURIX speed cap)

Operator-facing waypoint numbers are one based while stored original CSV row
indices are zero based.  Event ranges may still be supplied explicitly through
``course_segment_ranges_json`` when another driving mode needs them.
"""

from dataclasses import dataclass
import json
import math


COURSE_SEGMENT_RANGES = []


@dataclass(frozen=True)
class CourseSegmentRange:
    """Validated inclusive range in original (pre-reduction) CSV indices."""

    start_original_wp: int
    end_original_wp: int
    segment: int
    section_id: str
    intersection_id: int
    valid: bool = True


@dataclass(frozen=True)
class WaypointCourseMetadata:
    """Course metadata retained beside one reduced waypoint."""

    original_wp_index: int
    segment: int = 0
    section_id: str = ''
    intersection_id: int = -1
    schedule_valid: bool = True


def _strict_int(value):
    """Convert an integer-like schedule field without silently truncating."""
    if isinstance(value, bool):
        raise ValueError('boolean is not an integer schedule value')
    converted = int(value)
    if isinstance(value, float) and not value.is_integer():
        raise ValueError('fractional schedule value')
    if isinstance(value, str) and str(converted) != value.strip():
        raise ValueError('non-canonical integer string')
    return converted


def normalize_course_segment_ranges(entries):
    """Validate the one-place course schedule.

    Invalid range bounds are ignored.  An invalid segment value is retained as
    segment 0 with ``valid=False`` so it can never select an event mode.
    Overlaps are reported here and resolved point-by-point to segment 0 by
    :func:`resolve_course_metadata`.
    """
    warnings = []
    if entries is None:
        return (), ()
    if not isinstance(entries, (list, tuple)):
        return (), ('course segment schedule must be a list',)

    normalized = []
    for entry_index, entry in enumerate(entries):
        label = f'COURSE_SEGMENT_RANGES[{entry_index}]'
        if not isinstance(entry, dict):
            warnings.append(f'{label}: entry must be a dictionary; ignored')
            continue
        try:
            start = _strict_int(entry['start_original_wp'])
            end = _strict_int(entry['end_original_wp'])
        except (KeyError, TypeError, ValueError, OverflowError) as error:
            warnings.append(
                f'{label}: invalid/missing waypoint range ({error}); ignored'
            )
            continue
        if start < 0 or end < start:
            warnings.append(
                f'{label}: expected 0 <= start_original_wp <= end_original_wp; ignored'
            )
            continue

        valid = True
        try:
            segment = _strict_int(entry.get('segment', 0))
        except (TypeError, ValueError, OverflowError):
            segment = 0
            valid = False
        if not 0 <= segment <= 9:
            segment = 0
            valid = False
        if not valid:
            warnings.append(
                f'{label}: segment must be 0..9; using safe segment 0'
            )

        raw_section_id = entry.get('section_id', '')
        section_id = (
            '' if raw_section_id is None else str(raw_section_id).strip()
        )

        try:
            intersection_id = _strict_int(entry.get('intersection_id', -1))
        except (TypeError, ValueError, OverflowError):
            intersection_id = -1
            valid = False
            warnings.append(
                f'{label}: intersection_id must be -1, 0, 1, or 2; using -1'
            )
        if intersection_id not in (-1, 0, 1, 2):
            intersection_id = -1
            valid = False
            warnings.append(
                f'{label}: intersection_id must be -1, 0, 1, or 2; using -1'
            )

        normalized.append(
            CourseSegmentRange(
                start_original_wp=start,
                end_original_wp=end,
                segment=segment,
                section_id=section_id,
                intersection_id=intersection_id,
                valid=valid,
            )
        )

    normalized.sort(
        key=lambda item: (item.start_original_wp, item.end_original_wp)
    )
    for left_index, left in enumerate(normalized):
        for right in normalized[left_index + 1:]:
            if right.start_original_wp > left.end_original_wp:
                break
            warnings.append(
                'overlapping course ranges '
                f'{left.start_original_wp}..{left.end_original_wp} and '
                f'{right.start_original_wp}..{right.end_original_wp}; '
                'overlap points use safe segment 0'
            )

    return tuple(normalized), tuple(warnings)


def course_segment_ranges_from_json(override_json, default_entries=None):
    """Load an optional ROS JSON override, otherwise use the global table."""
    text = '' if override_json is None else str(override_json).strip()
    if not text:
        return normalize_course_segment_ranges(
            COURSE_SEGMENT_RANGES if default_entries is None else default_entries
        )
    try:
        decoded = json.loads(text)
    except (TypeError, ValueError) as error:
        return (), (
            f'course_segment_ranges_json is invalid ({error}); '
            'all points use segment 0',
        )
    return normalize_course_segment_ranges(decoded)


def resolve_course_metadata(original_wp_index, normalized_ranges):
    """Resolve one original waypoint; ambiguity always becomes segment 0."""
    try:
        original_index = _strict_int(original_wp_index)
    except (TypeError, ValueError, OverflowError):
        return WaypointCourseMetadata(-1, schedule_valid=False)

    matches = [
        item for item in normalized_ranges
        if item.start_original_wp <= original_index <= item.end_original_wp
    ]
    if not matches:
        return WaypointCourseMetadata(original_index)
    if len(matches) != 1:
        return WaypointCourseMetadata(original_index, schedule_valid=False)

    selected = matches[0]
    return WaypointCourseMetadata(
        original_wp_index=original_index,
        segment=selected.segment if selected.valid else 0,
        section_id=selected.section_id,
        intersection_id=selected.intersection_id,
        schedule_valid=selected.valid,
    )


def metadata_for_reduced_index(metadata, reduced_index):
    """Return selected target metadata with a safe fallback for bad indices."""
    try:
        index = _strict_int(reduced_index)
        if index < 0:
            raise IndexError('negative reduced waypoint index')
        selected = metadata[index]
    except (IndexError, TypeError, ValueError, OverflowError):
        return WaypointCourseMetadata(-1, schedule_valid=False)
    if not isinstance(selected, WaypointCourseMetadata):
        return WaypointCourseMetadata(-1, schedule_valid=False)
    if not selected.schedule_valid or not 0 <= selected.segment <= 9:
        return WaypointCourseMetadata(
            selected.original_wp_index,
            section_id=selected.section_id,
            intersection_id=selected.intersection_id,
            schedule_valid=False,
        )
    return selected


def reduce_waypoint_coordinates(
    waypoint_x,
    waypoint_y,
    normalized_ranges,
    minimum_distance,
):
    """Reduce geometry while retaining original-index course boundaries.

    Returns ``(reduced_x, reduced_y, metadata)`` as tuples.  A transition in
    segment/section/intersection validity is always retained even when its
    geometric spacing is below ``minimum_distance``.
    """
    if len(waypoint_x) != len(waypoint_y):
        raise ValueError('waypoint x/y arrays have different lengths')
    if len(waypoint_x) == 0:
        raise ValueError('waypoint arrays are empty')
    try:
        spacing_limit = max(0.0, float(minimum_distance))
        first_x = float(waypoint_x[0])
        first_y = float(waypoint_y[0])
    except (TypeError, ValueError, OverflowError) as error:
        raise ValueError(f'invalid waypoint coordinate ({error})') from error
    if not math.isfinite(first_x) or not math.isfinite(first_y):
        raise ValueError('waypoint coordinates must be finite')

    reduced_x = [first_x]
    reduced_y = [first_y]
    reduced_metadata = [resolve_course_metadata(0, normalized_ranges)]

    for original_index, (raw_x, raw_y) in enumerate(
        zip(waypoint_x[1:], waypoint_y[1:]),
        start=1,
    ):
        try:
            x = float(raw_x)
            y = float(raw_y)
        except (TypeError, ValueError, OverflowError) as error:
            raise ValueError(
                f'invalid waypoint coordinate at original index '
                f'{original_index} ({error})'
            ) from error
        if not math.isfinite(x) or not math.isfinite(y):
            raise ValueError(
                f'waypoint coordinates must be finite at original index '
                f'{original_index}'
            )

        candidate_metadata = resolve_course_metadata(
            original_index,
            normalized_ranges,
        )
        previous_metadata = reduced_metadata[-1]
        course_boundary = (
            candidate_metadata.segment,
            candidate_metadata.section_id,
            candidate_metadata.intersection_id,
            candidate_metadata.schedule_valid,
        ) != (
            previous_metadata.segment,
            previous_metadata.section_id,
            previous_metadata.intersection_id,
            previous_metadata.schedule_valid,
        )
        spacing_ok = math.hypot(
            x - reduced_x[-1],
            y - reduced_y[-1],
        ) >= spacing_limit
        if spacing_ok or course_boundary:
            reduced_x.append(x)
            reduced_y.append(y)
            reduced_metadata.append(candidate_metadata)

    return tuple(reduced_x), tuple(reduced_y), tuple(reduced_metadata)
