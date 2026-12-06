#!/usr/bin/env bash
# 목적지 설정·경로 확인용 RViz만 띄움 (GPS 드라이버·CAN 송신 없음)
source /opt/ros/humble/setup.bash
source ~/FMA_ws/install/rviz_satellite/share/rviz_satellite/package.bash
source ~/halla_ws/install/setup.bash
export DISPLAY=${DISPLAY:-:0}
export XAUTHORITY=${XAUTHORITY:-$(ls /run/user/$(id -u)/.mutter-Xwaylandauth.* 2>/dev/null | head -1)}
exec ros2 launch f9p_bringup fused_gps_waypoints.launch.py enable_gps_driver:=false enable_csv_log:=false enable_rviz:=true "$@"
