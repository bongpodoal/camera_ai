#!/usr/bin/env bash
# CAN 송신 검증: lane_post_node + lane_can_tx_node 를 띄우고, 저장된 T7 출력을 5 Hz 로 재생하며 CAN 인터페이스에 실제로 나간 0x320 프레임을 기록한다.
# 사용(ros2_ws 폴더에서):  START=2502 END=2801 OUT=out/can_test bash run_can_test.sh       (300프레임 약 1분, 전 프레임 4506 은 약 15분)
#   IFACE  CAN 인터페이스 (기본 vcan0).  가상 CAN 만들기(한 번, 재부팅하면 다시):
#            sudo modprobe vcan && sudo ip link add dev vcan0 type vcan && sudo ip link set vcan0 mtu 72 && sudo ip link set up vcan0
#          실제 장치 can0: sudo ip link set can0 type can bitrate 500000 dbitrate 2000000 fd on && sudo ip link set up can0
# 판정: MATLAB 에서 verify_can_tx('ros2_ws/<OUT>')   ·   실장비 수신 비교: compare_can_rx('ros2_ws/<OUT>', ...)
# 기록: candump.log = 노드 시작 전부터 끝까지 이 인터페이스로 나간 0x320 전부 (candump -L 형식)
set -e
WS="$(cd "$(dirname "$0")" && pwd)"
START="${START:-2502}"; END="${END:-7007}"; OUT="${OUT:-$WS/out/can_test}"; IFACE="${IFACE:-vcan0}"; HZ="${HZ:-5}"
CSV="${CSV:-$WS/../../8_T7후처리완료_MinRun1_20261126/결과/t7_post_all.csv}"
if ! ip link show "$IFACE" > /dev/null 2>&1; then
  echo "CAN 인터페이스 '$IFACE' 가 없습니다. 가상 CAN 은 다음을 한 번 실행하세요:"
  echo "  sudo modprobe vcan && sudo ip link add dev vcan0 type vcan && sudo ip link set vcan0 mtu 72 && sudo ip link set up vcan0"
  exit 1
fi
export ROS_DOMAIN_ID="${ROS_DOMAIN_ID:-81}"; export ROS_LOCALHOST_ONLY=1
source /opt/ros/humble/setup.bash; source "$WS/install/setup.bash"
mkdir -p "$OUT"; OUT="$(cd "$OUT" && pwd)"; rm -f "$OUT"/*.csv "$OUT"/*.log
stop_nodes() { pkill -f "lib/lane_post_nodes/lane_post_""node" 2>/dev/null || true; pkill -f "lib/lane_can_nodes/lane_can_tx_""node" 2>/dev/null || true; [ -n "$CDPID" ] && kill "$CDPID" 2>/dev/null || true; }
stop_nodes; sleep 1; trap 'stop_nodes' EXIT
candump -L "$IFACE,320:7FF" > "$OUT/candump.log" 2>/dev/null & CDPID=$!     # 노드보다 먼저: 이 인터페이스로 실제 나간 0x320 전부 기록 (실장비 비교용)
sleep 0.5
ros2 run lane_post_nodes lane_post_node > "$OUT/post_node.log" 2>&1 &
ros2 run lane_can_nodes lane_can_tx_node --ros-args -p can_interface:=$IFACE > "$OUT/can_tx_node.log" 2>&1 &
sleep 2
python3 "$WS/src/lane_can_nodes/tools/can_tx_test.py" --csv "$CSV" --out "$OUT" --start "$START" --end "$END" --hz "$HZ" --iface "$IFACE" 2>&1 | tee "$OUT/test.log"
sleep 0.5; kill "$CDPID" 2>/dev/null || true; echo "candump 기록: $(wc -l < "$OUT/candump.log") 프레임 ($OUT/candump.log)"
echo CAN_TEST_DONE
