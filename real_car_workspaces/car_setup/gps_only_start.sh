#!/usr/bin/env bash
# 2026-12-01 GPS 단독 주행: 카메라·차선 노드 없이 한라 GPS(F9P·RTK·경로 추종)만 → 0x321 송신 (0x320 은 안 보냄 → AURIX 제어권 GPS)
# 사용:  GO=시작 bash ~/car_setup/gps_only_start.sh        (GO=시작 없으면 점검만)
# 끝내기: 이 터미널에서 Ctrl+C (launch 전체 종료 → 0x321 송신 멈춤)
# 기록: ~/car_setup/gps_only_logs/gps_only_<시각>/ (candump 버스 전체 · launch 로그)  + 주행 CSV 는 ~/fma_gps_logs/ (한라 drive_csv_logger)
# 주의: RViz 상단 Publish Point 로 목적지를 찍어야 0x321 활성. 경로에서 3 m 넘게 떨어지면 비활성.
IFACE=can0; HALLA_WS="${HALLA_WS:-$HOME/halla_ws}"; PARAMS="$HOME/car_setup/live_params.sh"
ok=1; chk() { if eval "$2" >/dev/null 2>&1; then echo "  OK  $1"; else echo "  !!  $1"; ok=0; fi; }
echo "== GPS 단독 주행 점검"
chk "can0 켜짐 (안 켜졌으면: sudo bash ~/car_setup/can0_up.sh)" "ip link show $IFACE | grep -q 'state UP'"
chk "can0 ERROR-ACTIVE" "ip -details link show $IFACE | grep -q 'state ERROR-ACTIVE'"
chk "버스에 AURIX 프레임 있음 (1초 수신 > 0)" "r1=\$(cat /sys/class/net/$IFACE/statistics/rx_packets); sleep 1; [ \$(cat /sys/class/net/$IFACE/statistics/rx_packets) -gt \$r1 ]"
chk "한라 GPS 빌드 있음" "test -f $HALLA_WS/install/f9p_bringup/share/f9p_bringup/launch/fused_gps_canfd_active_lift_test.launch.py"
chk "다른 한라 GPS·차선 실행 없음" "! pgrep -f 'ros2 launch f9p''_bringup|lib/fma_aurix_bridge/aurix_bridge''_node|lib/lane_can_nodes/lane_can_tx''_node'"
if [ -z "$DISPLAY" ]; then export DISPLAY=:0; X=$(ls /run/user/$(id -u)/.mutter-Xwaylandauth.* 2>/dev/null | head -1); [ -n "$X" ] && export XAUTHORITY="$X"; fi
[ "$ok" = 1 ] || { echo "점검 실패 → 위 !! 항목 해결 후 다시"; exit 1; }
[ "$GO" = "시작" ] || { echo "점검 통과. GPS 단독 주행 시작은:  GO=시작 bash $0"; exit 0; }

HARGS=(can_interface:=$IFACE tx_channels:=waypoint enable_gps_driver:=true enable_rviz:=true enable_plot:=false)
if [ -f "$PARAMS" ]; then
  G=$(grep -E '^HALLA_GPS_DEV=' "$PARAMS" | cut -d= -f2 | sed 's/#.*//; s/[[:space:]]//g'); [ -n "$G" ] && HARGS+=(gps_device:="$G")
  R=$(grep -E '^HALLA_RTCM_DEV=' "$PARAMS" | cut -d= -f2 | sed 's/#.*//; s/[[:space:]]//g'); [ -n "$R" ] && HARGS+=(rtcm_device:="$R")
fi
NENV="$HOME/car_setup/ntrip.env"; NT=false
if [ -z "${NTRIP_USERNAME:-}" ] && [ -f "$NENV" ] && [ "$(stat -c %a "$NENV")" = 600 ]; then . "$NENV"; fi
if [ -n "${NTRIP_USERNAME:-}" ] && [ -n "${NTRIP_PASSWORD:-}" ]; then export NTRIP_USERNAME NTRIP_PASSWORD; NT=true; echo "  NTRIP 계정: $NENV"; else echo "  !! NTRIP 계정 없음 → RTK 없이 (0x321 비활성일 것)"; fi
HARGS+=(enable_ntrip:=$NT)

echo "  0x321(GPS 경로 추종)을 실제로 보냅니다. 카메라 0x320 은 보내지 않습니다 → AURIX 제어권 GPS. 차가 움직일 수 있습니다."
read -r -p "  실행하시겠습니까? [y/N] " ANS
[ "$ANS" = y ] || [ "$ANS" = Y ] || { echo "  실행 안 함"; exit 1; }

OUT="$HOME/car_setup/gps_only_logs/gps_only_$(date +%Y%m%d_%H%M%S)"; mkdir -p "$OUT"
echo "ros2 launch f9p_bringup fused_gps_canfd_active_lift_test.launch.py ${HARGS[*]}" > "$OUT/launch.txt"
candump -L $IFACE > "$OUT/candump.log" 2>/dev/null & CD=$!
cleanup() { kill $CD 2>/dev/null; echo; echo "== 끝: 기록 $OUT · 주행 CSV ~/fma_gps_logs/ (가장 최근 파일)"; }
trap cleanup EXIT
export ROS_DOMAIN_ID="${ROS_DOMAIN_ID:-81}"; export ROS_LOCALHOST_ONLY=1
source /opt/ros/humble/setup.bash
RS=$HOME/FMA_ws/install/rviz_satellite/share/rviz_satellite/package.bash; [ -f "$RS" ] && source "$RS"
source "$HALLA_WS/install/setup.bash"
echo "== 시작 → $OUT  (RTK 잡히면 RViz 에서 목적지 찍기 · 끝내기 Ctrl+C)"
ros2 launch f9p_bringup fused_gps_canfd_active_lift_test.launch.py "${HARGS[@]}" 2>&1 | tee "$OUT/halla_gps.log" | grep --line-buffered -E "RTK|Initial fix|GOAL|re-acquired|Rejected|ERROR|NTRIP connected"
unset NTRIP_PASSWORD
