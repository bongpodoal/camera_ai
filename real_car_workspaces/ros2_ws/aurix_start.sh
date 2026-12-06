#!/usr/bin/env bash
# aurix_start.sh
# systemd user services로 전체 자율주행 스택을 띄운다.
# 사용법:  ./aurix_start.sh

set -euo pipefail

export XDG_RUNTIME_DIR="${XDG_RUNTIME_DIR:-/run/user/$(id -u)}"

if ip link show can0 >/dev/null 2>&1; then
    echo "[start] can0 확인 OK."
else
    echo "[start] 경고: can0가 안 보임. can0.service 또는 CAN USB 연결 확인."
fi

systemctl --user daemon-reload
systemctl --user restart drive-integration.service
systemctl --user status drive-integration.service three-camera-drive.service lidar-navigation.service waypoint-nav.service route-phase-manager.service --no-pager
