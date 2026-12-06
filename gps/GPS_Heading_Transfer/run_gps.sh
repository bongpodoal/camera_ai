#!/usr/bin/env bash
set -eo pipefail
cd "$(dirname "$0")"
source /opt/ros/humble/setup.bash
source install/setup.bash
exec ros2 run halla_gps_receiver gps_receiver --ros-args -p port:="${1:-/dev/ttyACM0}" -p baudrate:="${2:-115200}"
