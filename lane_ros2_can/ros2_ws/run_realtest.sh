#!/usr/bin/env bash
# 실전 시험: 카메라(OAK) 칩 추론 → lane_cand → lane_state → lane_post → lane_can_tx(can0) → canpc(차)
#   lane_chip_node 가 저장된 RGB(START~END)를 HZ(기본 5) 간격으로 칩에 넣어 /lane/prob 발행 (촬영하듯).
#   기록: candump.log (can0 의 모든 프레임: 우리 0x320 + GPS 더미 0x321 등, 노드보다 먼저 시작), chip.csv (칩 지연·버림),
#         realtest_record → cand.csv · state.csv · post.csv · can_tx.csv, 노드별 *.log
#   GPS 더미(0x321)는 따로 실행 중이어야 함 (bench/dummy_gps_activegood_can0.py --confirm-drive-disabled).
# 사용(ros2_ws 에서):  START=2502 END=2801 OUT=out/realtest_300 bash run_realtest.sh        (300프레임 ≈ 1분)
#                      OUT=out/realtest_full bash run_realtest.sh                             (전체 4506 ≈ 15분)
set -e
WS="$(cd "$(dirname "$0")" && pwd)"
START="${START:-2502}"; END="${END:-7007}"; HZ="${HZ:-5}"; IFACE="${IFACE:-can0}"; OUT="${OUT:-$WS/out/realtest}"
[ "${NOCAN:-0}" = 1 ] || ip link show "$IFACE" 2>/dev/null | grep -q "state UP" || { echo "CAN 인터페이스 $IFACE 가 켜져 있지 않습니다 (sudo ip link set $IFACE up ...)"; exit 1; }   # NOCAN=1: CAN 없이 칩~후처리만 시험
export ROS_DOMAIN_ID="${ROS_DOMAIN_ID:-81}"; export ROS_LOCALHOST_ONLY=1
source /opt/ros/humble/setup.bash; source "$WS/install/setup.bash"
mkdir -p "$OUT"; OUT="$(cd "$OUT" && pwd)"; rm -f "$OUT"/*.csv "$OUT"/*.log
P="lib/lane_"; stop_all() { for n in "nodes/lane_cand_""node" "nodes/lane_state_""node" "post_nodes/lane_post_""node" "can_nodes/lane_can_tx_""node" "chip_nodes/realtest_""record" "chip_nodes/lane_chip_""node"; do pkill -f "$P$n" 2>/dev/null || true; done; [ -n "$CD" ] && kill "$CD" 2>/dev/null || true; }
stop_all; sleep 1; trap 'stop_all' EXIT
NOCAN="${NOCAN:-0}"; CD=""
if [ "$NOCAN" != 1 ]; then candump -L "$IFACE" > "$OUT/candump.log" 2>/dev/null & CD=$!; fi   # NOCAN=1: candump·송신 노드 둘 다 안 띄움 (can0 가 켜져 있어도 아무것도 안 보냄)
ros2 run lane_nodes lane_cand_node > "$OUT/cand_node.log" 2>&1 &
ros2 run lane_nodes lane_state_node > "$OUT/state_node.log" 2>&1 &
ros2 run lane_post_nodes lane_post_node > "$OUT/post_node.log" 2>&1 &
[ "$NOCAN" != 1 ] && { ros2 run lane_can_nodes lane_can_tx_node --ros-args -p can_interface:=$IFACE > "$OUT/can_tx_node.log" 2>&1 & }
ros2 run lane_chip_nodes realtest_record.py --ros-args -p out_dir:="$OUT" -p idle_s:=4.0 > "$OUT/record.log" 2>&1 & REC=$!
sleep 3
echo "칩 노드 시작: $START~$END, ${HZ} Hz → $OUT"
ros2 run lane_chip_nodes lane_chip_node.py --ros-args -p start:=$START -p end:=$END -p hz:=$HZ -p log_csv:="$OUT/chip.csv" 2>&1 | tee "$OUT/chip_node.log" | grep --line-buffered -E "칩 연결|시작|발행|끝|Error|error|Traceback"
for i in $(seq 1 30); do kill -0 $REC 2>/dev/null || break; sleep 0.5; done      # 기록 노드가 저장하고 끝날 때까지
CD_KEEP=$CD; CD=""; stop_all; sleep 0.7; kill "$CD_KEEP" 2>/dev/null || true      # 노드를 먼저 끄고 candump 는 나중에 (마지막 송신 프레임까지 기록)
[ "$NOCAN" = 1 ] && echo "기록 (NOCAN=1, CAN 없음): $(tail -1 "$OUT/record.log" | sed 's/.*저장/저장/')" || echo "기록: candump $(wc -l < "$OUT/candump.log")줄 (0x320 $(grep -c ' 320##' "$OUT/candump.log") · 0x321 $(grep -c ' 321##' "$OUT/candump.log")) · $(tail -1 "$OUT/record.log" | sed 's/.*저장/저장/')"
echo REALTEST_DONE
