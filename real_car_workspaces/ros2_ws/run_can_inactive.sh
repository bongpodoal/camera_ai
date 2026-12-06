#!/usr/bin/env bash
# 비활성 프레임만 보내는 연결 확인 (AURIX ACK 확인용, 경로 값 없음 → 안전):
#   lane_can_tx_node 를 단독으로 띄우면 /lane/post 가 없으므로 0x320 비활성 프레임(헤더 0x00 · Request 0 · 계수 0)만 20 Hz 로 나간다.
#   전·후 can0 통계(전송 완료 수·버스 오류·상태)와 전송 완료된 프레임(candump, 모든 ID)을 기록한다.
#   판단: 전송 완료 수 = 보낸 시간 × 20 이고 버스 오류 증가 0 이면 → 버스의 누군가가 ACK 함.
#         canpc(VN1630A) 수신을 끈 상태에서 통과하면 → AURIX 가 ACK 함.  전송 완료 0 + 오류 증가 → 아무도 ACK 안 함.
# 사용(ros2_ws 에서): SECS=5 IFACE=can0 OUT=out/inactive_test bash run_can_inactive.sh
set -e
WS="$(cd "$(dirname "$0")" && pwd)"; SECS="${SECS:-5}"; IFACE="${IFACE:-can0}"; OUT="${OUT:-$WS/out/inactive_test}"
ip link show "$IFACE" > /dev/null 2>&1 || { echo "인터페이스 $IFACE 없음"; exit 1; }
export ROS_DOMAIN_ID="${ROS_DOMAIN_ID:-81}"; export ROS_LOCALHOST_ONLY=1
source /opt/ros/humble/setup.bash; source "$WS/install/setup.bash"
mkdir -p "$OUT"; OUT="$(cd "$OUT" && pwd)"
st() { s=/sys/class/net/$IFACE/statistics; echo "전송완료 $(cat $s/tx_packets) tx_err $(cat $s/tx_errors) 수신 $(cat $s/rx_packets) rx_err $(cat $s/rx_errors) | $(ip -details link show $IFACE | grep -oE 'state [A-Z-]+' | tail -1) | $(ip -details -statistics link show $IFACE | grep -A1 re-started | tail -1 | awk '{print "bus-err",$2,"err-pass",$5,"bus-off",$6}')"; }
B=$(st); T0=$(cat /sys/class/net/$IFACE/statistics/tx_packets)
candump -L "$IFACE" > "$OUT/candump.log" 2>/dev/null & CD=$!
sleep 0.3
ros2 run lane_can_nodes lane_can_tx_node --ros-args -p can_interface:=$IFACE > "$OUT/can_tx_node.log" 2>&1 &
sleep "$SECS"
pkill -f "lib/lane_can_nodes/lane_can_tx_""node" || true; sleep 0.5; kill $CD 2>/dev/null || true
A=$(st); T1=$(cat /sys/class/net/$IFACE/statistics/tx_packets)
echo "전: $B" | tee "$OUT/result.txt"; echo "후: $A" | tee -a "$OUT/result.txt"
echo "보낸 시간 ${SECS}s → 기대 약 $((SECS * 20))프레임 · 전송 완료 $((T1 - T0))프레임 · 기록 $(wc -l < "$OUT/candump.log")줄 (ID별: $(awk '{print $3}' "$OUT/candump.log" | sed 's/#.*//' | sort | uniq -c | tr '\n' ' '))" | tee -a "$OUT/result.txt"
