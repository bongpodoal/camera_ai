# gps_waypoint_tracker_ros2

This is the ROS2 waypoint trajectory producer reused from the 2026 FMA drive
integration.  It publishes `fma_adas_msgs/TrajectoryCommand` on
`/fma/source/waypoint`; it never opens a CAN interface.  Validation,
heartbeats, arming, and AURIX transport are owned by `fma_adas_producers` and
`fma_aurix_bridge`.

The included `config/waypoints/competition_waypoints_20260826.csv` contains
the 39 competition points.  `course_segment_ranges_json` may annotate waypoint
ranges, but the segment is only an event-entry reference.  Parking and
Avoidance producers own their active/completed lifecycle after entry.

The competition default keeps all 39 waypoints in Straight/GPS segment 0, both
for standalone and integrated launch.  A non-empty
`course_segment_ranges_json` launch argument can explicitly enable event-entry
segments when another driving mode needs them.

On the first RTK-ready fix, the tracker snaps once to the nearest route point
instead of restarting from waypoint 1.  It then advances only forward through
the route.

Standalone example after building and sourcing the workspace:

```bash
ros2 launch gps_waypoint_tracker_ros2 gps_waypoint_tracker.launch.py \
  csv_path:=$(ros2 pkg prefix gps_waypoint_tracker_ros2)/share/gps_waypoint_tracker_ros2/config/waypoints/competition_waypoints_20260826.csv \
  trajectory_topic:=/fma/source/waypoint enable_plot:=false
```
