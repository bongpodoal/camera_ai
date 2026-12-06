#!/usr/bin/env bash
# [~/car_setup 사본, 2026-11-29] run_live.sh 와 같고 카메라 노드만 lane_cam_direct_node (칩 안 카메라→신경망 직결, 호스트가 RGB 를 칩에 다시 넣지 않음). 화면 주시거리 기본 0.33 m (AURIX 2 km/h×0.6 s), 축거 0.44 m (AURIX VehicleManager.h)
# 실시간 (터미널에서 직접 실행): OAK 카메라 → 칩 추론 → lane_cand → lane_state → lane_post(원래 status 규칙: Bad = 양쪽 X 3프레임 이상) → lane_can_tx 0x320 (can0)
#   + 실시간 화면 (카메라 영상 · 좌우 차선 · status · CAN 송신 · CAN 수신(버스에 실린 0x320 바이트·조향 ref)) + GPS 더미 0x321
#   → 끝나면 판정 (status 규칙 독립 검사 · Request 집계 · MATLAB 기대 바이트 대조)
# 사용:  bash ~/Desktop/matlab_result/ayolom_postprocess/9_ROS2_Humble_post_node_20261126/ros2_ws/run_live.sh            (시간 제한 없음: 화면에서 q / ESC 또는 Ctrl+C 까지, 창 계속 켜짐)
#        DUR=300 bash .../run_live.sh   (300초 뒤 끝)  ·  GPS=0 (GPS 더미 없이)  ·  OUT=out/이름  ·  MATLAB=0
#        연속(DUR=0) 기본: 화면 녹화 끔(REC=1 로 켬, 약 1.6 GB/시간) · candump 는 0x320·0x321 만(ALLBUS=1 이면 AURIX 포함 전체, 약 0.9 GB/시간) · 입력이 멈춰도 창 유지
# 끝내기: 화면 창에서 q 또는 ESC (또는 터미널 Ctrl+C)
# 기록 (OUT, 기본 out/live_<날짜_시각>): cam/*.jpg (칩에 넣은 카메라 영상) · chip.csv · cand/state/post/can_tx.csv · candump.log · rx_320.csv · live_view.avi (화면 그대로)
set -e
WS=/home/hl-global-mobility-team2/Desktop/matlab_result/ayolom_postprocess/9_ROS2_Humble_post_node_20261126/ros2_ws; HERE="$(cd "$WS/.." && pwd)"; cd "$WS"
DUR="${DUR:-0}"; GPS="${GPS:-1}"; MATLAB="${MATLAB:-1}"; IFACE=can0; OAK_IP=169.254.1.222
if [ "$DUR" = 0 ]; then REC="${REC:-0}"; ALLBUS="${ALLBUS:-0}"; IDLE_EXIT="${IDLE_EXIT:-0}"; else REC="${REC:-1}"; ALLBUS="${ALLBUS:-1}"; IDLE_EXIT="${IDLE_EXIT:-6}"; fi
OUT="${OUT:-out/live_$(date +%Y%m%d_%H%M%S)}"; mkdir -p "$OUT"; OUT="$(cd "$OUT" && pwd)"
export DISPLAY="${DISPLAY:-:1}"
say() { printf '\n== %s\n' "$*"; }
fail() { printf '\n!! %s\n' "$*"; exit 1; }

say "1. 점검"
ip link show "$IFACE" >/dev/null 2>&1 || fail "$IFACE 없음 → Kvaser USB 연결 후 can0 켜기 (sudo)"
ip link show "$IFACE" | grep -q "state UP" || fail "$IFACE 꺼져 있음 → can0 켜기 (sudo)"
CST="$(ip -details link show "$IFACE" | grep -oP 'can <[^>]*> state \K\S+' || true)"; echo "  $IFACE: UP · $CST"
ping -c 1 -W 1 "$OAK_IP" >/dev/null 2>&1 || fail "OAK 칩($OAK_IP) 응답 없음"
HOLD="$(pgrep -af 'oak_viewer[.]py|chip_replay[.]py|depthai_viewer|lib/lane_chip_nodes/lane_c(hip|am|am_direct)_node' | grep -vE ' -c |pgrep' || true)"   # 실제 실행 파일만 (다른 셸 명령 글자에 안 걸리게)
[ -z "$HOLD" ] || fail "OAK 칩을 다른 프로그램이 쓰는 중 → 먼저 끄세요:
$HOLD"
echo "  OAK 칩 응답 · 노드 빌드 $(stat -c '%y' "$WS/install/lane_post_nodes/lib/lane_post_nodes/lane_post_node" | cut -d. -f1) · 화면 $DISPLAY"

say "2. 안전 확인"
echo "  0x320 으로 Request 2 + 경로(C0~C3)를 실시간으로 보냅니다. AURIX 가 버스에 있으면 차가 움직일 수 있습니다."
read -r -p "  차량 구동 전원 분리(바퀴 띄움·구동 끔)를 확인했나요? [y/N] " ANS
[ "$ANS" = y ] || [ "$ANS" = Y ] || fail "확인 안 됨 → 아무것도 보내지 않고 끝냄"

export ROS_DOMAIN_ID="${ROS_DOMAIN_ID:-81}"; export ROS_LOCALHOST_ONLY=1
source /opt/ros/humble/setup.bash; source "$WS/install/setup.bash"
P="lib/lane_"; GPID=""; CD=""
stop_all() { for n in "nodes/lane_cand_""node" "nodes/lane_state_""node" "post_nodes/lane_post_""node" "can_nodes/lane_can_tx_""node" "chip_nodes/realtest_""record" "chip_nodes/lane_cam_direct_""node"; do pkill -f "$P$n" 2>/dev/null || true; done; }
cleanup() { pkill -f "chip_nodes/lane_live_""viewer" 2>/dev/null || true; stop_all; [ -n "$GPID" ] && kill "$GPID" 2>/dev/null || true; sleep 0.7; [ -n "$CD" ] && kill "$CD" 2>/dev/null || true; }
trap cleanup EXIT
stop_all; sleep 1; rm -f "$OUT"/*.csv "$OUT"/*.log

if [ "$GPS" = 1 ] && ! pgrep -f dummy_gps_activegood_can0.py >/dev/null; then
  say "3. GPS 더미 0x321 시작"
  python3 "$HERE/bench/dummy_gps_activegood_can0.py" --confirm-drive-disabled > "$OUT/gps_dummy_0x321.txt" 2>&1 & GPID=$!; sleep 3
  kill -0 "$GPID" 2>/dev/null || fail "GPS 더미가 바로 끝남 → $OUT/gps_dummy_0x321.txt"
  grep -q "CAN send failed" "$OUT/gps_dummy_0x321.txt" && fail "GPS 더미 송신 실패 → $OUT/gps_dummy_0x321.txt"
  echo "  송신 중"
fi

say "4. 노드 + 화면 시작 (DUR=${DUR}s, 끝내기: 화면에서 q/ESC) → $OUT"
if [ "$ALLBUS" = 1 ]; then candump -L "$IFACE" > "$OUT/candump.log" 2>/dev/null & CD=$!
else candump -L "$IFACE,320:7FF,321:7FF" > "$OUT/candump.log" 2>/dev/null & CD=$!; fi
RECP=none; [ "$REC" = 1 ] && RECP="$OUT/live_view.avi"
ros2 run lane_nodes lane_cand_node > "$OUT/cand_node.log" 2>&1 &
ros2 run lane_nodes lane_state_node > "$OUT/state_node.log" 2>&1 &
ros2 run lane_post_nodes lane_post_node > "$OUT/post_node.log" 2>&1 &
ros2 run lane_can_nodes lane_can_tx_node --ros-args -p can_interface:=$IFACE -p max_speed:=${MAX_SPEED:-200} > "$OUT/can_tx_node.log" 2>&1 &
ros2 run lane_chip_nodes realtest_record.py --ros-args -p out_dir:="$OUT" -p idle_s:=4.0 > "$OUT/record.log" 2>&1 & REC=$!
ros2 run lane_chip_nodes lane_live_viewer.py --ros-args -p can_interface:=$IFACE -p lookahead:=${LOOKAHEAD:-0.33} -p record_avi:="$RECP" -p rx_csv:="$OUT/rx_320.csv" -p idle_exit_s:=$IDLE_EXIT.0 > "$OUT/viewer.log" 2>&1 & VW=$!
sleep 3
GO=시작 ros2 run lane_chip_nodes lane_cam_direct_node.py --ros-args -p nn_threads:=${NN_THREADS:-1} -p duration_s:=$DUR -p save_dir:="$OUT/cam" -p log_csv:="$OUT/chip.csv" 2>&1 | tee "$OUT/cam_node.log" | grep --line-buffered -E "연결|워밍업|시작|발행|멈춤|끝|Error|error|Traceback" &
CAM=$!
for i in $(seq 1 60); do pgrep -f "chip_nodes/lane_cam_direct_""node" >/dev/null && break; sleep 0.5; done   # ros2 run 이 실제 노드를 띄울 때까지 (안 기다리면 감시가 바로 끝남)
while kill -0 $VW 2>/dev/null && pgrep -f "chip_nodes/lane_cam_direct_""node" >/dev/null; do sleep 0.5; done   # 카메라 끝(DUR) 또는 화면 닫음
for SIG in INT INT TERM KILL; do pgrep -f "chip_nodes/lane_cam_direct_""node" >/dev/null || break; pkill -$SIG -f "chip_nodes/lane_cam_direct_""node" 2>/dev/null || true; for i in 1 2 3 4 5 6 7 8; do pgrep -f "chip_nodes/lane_cam_direct_""node" >/dev/null || break; sleep 0.5; done; done   # 칩 라이브러리가 첫 SIGINT 를 삼킬 때가 있어 단계적으로
wait $CAM 2>/dev/null || true
for i in $(seq 1 30); do kill -0 $REC 2>/dev/null || break; sleep 0.5; done                       # 기록 노드 저장 끝까지
stop_all; [ -n "$GPID" ] && kill "$GPID" 2>/dev/null || true; GPID=""                             # 송신·GPS 먼저 멈춤 (화면은 아래에서)
if [ "$DUR" = 0 ]; then
  echo "  카메라·송신 멈춤. 화면 창은 켜 둠 — 창에서 q / ESC 로 닫으면 판정으로 넘어감"
  while kill -0 $VW 2>/dev/null; do sleep 1; done
else
  for i in $(seq 1 20); do kill -0 $VW 2>/dev/null || break; sleep 0.5; done                      # 화면 노드: post 끊기면 스스로 끝 (영상 저장)
fi
kill -TERM $VW 2>/dev/null || true; sleep 1
cleanup; trap - EXIT
echo "  기록: candump $(wc -l < "$OUT/candump.log")줄 · $(tail -1 "$OUT/viewer.log" | sed 's/.*끝:/화면:/')"

say "5. 판정"
grep ' 320##' "$OUT/candump.log" > "$OUT/candump_320.log" || true
[ -s "$OUT/post.csv" ] || fail "post.csv 없음 → $OUT/*.log 확인"
python3 "$WS/pkg_scripts/check_status_rule.py" "$OUT/post.csv" || echo "  !! status 규칙 불일치"
python3 "$WS/pkg_scripts/check_aurix_guard.py" "$OUT/candump.log" || true                     # AURIX(1113_fix) 가드: OK-ACTIVE = 액티브 명령으로 받음
python3 - "$OUT" <<'PY'
import csv, sys, collections, os
out = sys.argv[1]
P = [r for r in csv.DictReader(open(f'{out}/post.csv')) if r['valid'] in ('1', '1.0')]
st = collections.Counter(int(float(r['status'])) for r in P)
req = collections.Counter(int(l.split('##')[1].strip()[1:][4:6], 16) for l in open(f'{out}/candump_320.log'))
chip = list(csv.DictReader(open(f'{out}/chip.csv'))) if os.path.exists(f'{out}/chip.csv') else []
lat = sorted(float(r['latency_ms']) for r in chip if r['dropped'] == '0')
print(f'  카메라 프레임 {len(chip)} · 칩 발행 {len(lat)} · 칩 밀림 {sum(r["dropped"]=="1" for r in chip)} · 카메라 없음 {sum(r["dropped"]=="2" for r in chip)}'
      + (f' · 칩 지연 중앙값 {lat[len(lat)//2]:.0f} ms' if lat else ''))
print(f'  /lane/post {len(P)}프레임: Good {st[1]} · Normal {st[2]} · Bad {st[3]}  |  can0 0x320 {sum(req.values())}프레임: Request 2 = {req[2]} · Request 0 = {req[0]}')
PY
if [ "$MATLAB" = 1 ] && command -v matlab >/dev/null; then
  echo "  MATLAB 기대 바이트 대조 (verify_realtest_tx, 약 1분) ..."
  matlab -batch "cd('$HERE'); verify_realtest_tx('$OUT');" 2>&1 | grep -v '^\s*$' | tail -3
fi
say "끝: $OUT  (화면 영상 live_view.avi)"
