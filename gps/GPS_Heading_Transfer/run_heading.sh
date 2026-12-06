#!/usr/bin/env bash
set -eo pipefail
cd "$(dirname "$0")"
source /opt/ros/humble/setup.bash
source install/setup.bash
exec ros2 run hfi_a9_gps_ros2_node hfi_a9_gps_ros2_node "$@"
