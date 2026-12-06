#!/usr/bin/env bash
# aurix_stop.sh
# systemd user services로 떠 있는 자율주행 스택을 정지한다.

set -euo pipefail

export XDG_RUNTIME_DIR="${XDG_RUNTIME_DIR:-/run/user/$(id -u)}"

source /opt/ros/humble/setup.bash
source /home/kwakjunyoung/ros2_ws/install/setup.bash
timeout 2 ros2 topic pub /drive_mode std_msgs/String "{data: 'stop'}" --once >/dev/null 2>&1 || true
sleep 0.3

systemctl --user stop route-phase-manager.service waypoint-nav.service lidar-navigation.service three-camera-drive.service drive-integration.service
ros2 daemon stop >/dev/null 2>&1 || true
ros2 daemon start >/dev/null 2>&1 || true

echo "[stop] 완료. 이제 깨끗한 상태에서 다시 켤 수 있습니다."
