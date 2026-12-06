# fma_adas_producers

This package is the ROS-only producer layer for the 2026 FMA AURIX stack.  It
does not open SocketCAN and does not encode CAN frames.  Only
`fma_aurix_bridge` owns the physical CAN interface and sequence counters.

The four `trajectory_adapter` instances validate and heartbeat Camera,
Waypoint, Parking, and Avoidance commands.  A course segment is only an entry
reference.  Once Parking or Avoidance publishes an active request, that
producer retains ownership until it publishes Completed/Inactive.  The
adapter never terminates an active event merely because a segment value
changes.

`mrm_lidar_aggregator` combines front and rear `sensor_msgs/LaserScan` inputs
into one `/fma/adas/mrm` publisher.  Missing or invalid required scan data
fails closed while armed.  Its context byte is `[7:6] direction, [5:4] phase,
[3:2] reason, [1:0] release target`.

`traffic_constraint` accepts `std_msgs/UInt8` values `0 Unknown, 1 Red,
2 Green, 3 Yellow`.  Red/Yellow are debounced and latched as a stop.  Only a
debounced Green releases the latch, using a disabled Completed heartbeat.

All nodes default to `armed:=false`.  Use the integrated bringup package to
apply a consistent configuration.
