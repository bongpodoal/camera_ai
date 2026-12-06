#!/usr/bin/env bash
set -euo pipefail
# Only installs the visualization plugin. DOES NOT start CAN or ROS navigation.
if [[ "${ROS_DISTRO:-humble}" != "humble" ]]; then
  echo "[WARN] This package was built for ROS2 Humble (ROS_DISTRO=${ROS_DISTRO:-unset})."
fi
if command -v ros2 >/dev/null 2>&1 && ros2 pkg prefix rviz_satellite >/dev/null 2>&1; then
  echo "[OK] rviz_satellite already available."; exit 0
fi
sudo apt-get update
sudo apt-get install -y ros-humble-rviz-satellite
source /opt/ros/humble/setup.bash
ros2 pkg prefix rviz_satellite
