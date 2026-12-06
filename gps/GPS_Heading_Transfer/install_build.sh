#!/usr/bin/env bash
set -eo pipefail
cd "$(dirname "$0")"
if [ ! -f /opt/ros/humble/setup.bash ]; then echo 'Install ROS 2 Humble first (README.md).'; exit 1; fi
source /opt/ros/humble/setup.bash
sudo apt update
sudo apt install -y build-essential python3-colcon-common-extensions python3-rosdep python3-serial ros-humble-ament-cmake-ros ros-humble-rosidl-default-generators
if [ ! -f /etc/ros/rosdep/sources.list.d/20-default.list ]; then sudo rosdep init; fi
rosdep update
rosdep install --from-paths src --ignore-src -r -y --rosdistro humble
colcon build --symlink-install
