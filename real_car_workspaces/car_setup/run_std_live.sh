#!/usr/bin/env bash
# 저장 RGB → 카메라 칩 (촬영하듯 5 fps) → lane_cand → lane_state → lane_post(원래 status 규칙: Bad = 양쪽 X 3프레임 이상) → lane_can_tx 0x320 (can0, AURIX 액티브 값)
#   + 실시간 화면 (지금 칩에 들어간 RGB 이름·진행률 · 좌우 차선 · status · CAN 송신 · CAN 수신 바이트 · AURIX 가드) + GPS 더미 0x321
#   시간 제한 없음 (기본 LOOP=1): RGB 끝까지 넣으면 처음부터 다시, 화면 창에서 q / ESC 를 누를 때까지 계속 → 그때 송신·GPS 멈춤 → 판정
#   LOOP=0: 한 번만 (다 넣으면 송신·GPS 멈춤 → 판정 → 화면 창은 q / ESC 까지 유지)
# 사용:  bash ~/Desktop/matlab_result/ayolom_postprocess/9_ROS2_Humble_post_node_20261126/ros2_ws/run_rgb_live.sh           (2502~7007 반복, 시간 제한 없음)
#        START=2502 END=2801 bash .../run_rgb_live.sh   (300프레임 반복)  ·  LOOP=0 (한 번만, 전체 약 15분)
#        NOCAN=1 ...  CAN 없이 (칩 → 노드 → 화면만, 송신·GPS 없음, 안전 질문 없음)
#        GPS=0 (GPS 더미 없이) · HZ=5 (칩에 넣는 속도) · REC=1 (화면 녹화) · ALLBUS=1 (candump 에 AURIX 등 전체) · OUT=out/이름 · MATLAB=0
# 끝내기: 화면 창에서 q 또는 ESC (재생 도중이면 그 자리에서 멈추고 판정), 또는 터미널 Ctrl+C
# 기록 (OUT, 기본 out/rgb_live_<날짜_시각>): chip.csv · cand/state/post/can_tx.csv · candump.log · rx_320.csv · (live_view.avi)
set -e
WS="$HOME/Desktop/matlab_result/ayolom_postprocess/9_ROS2_Humble_post_node_20261126/ros2_ws"; HERE="$(cd "$WS/.." && pwd)"; cd "$WS"   # (~/car_setup 사본: run_rgb_live.sh 에서 RGB 폴더만 바꿈)
START="${START:-2500}"; END="${END:-7149}"; HZ="${HZ:-5}"; LOOP="${LOOP:-1}"; NOCAN="${NOCAN:-0}"; GPS="${GPS:-1}"; REC="${REC:-0}"; ALLBUS="${ALLBUS:-0}"; MATLAB="${MATLAB:-1}"
IFACE="${IFACE:-can0}"; OAK_IP=169.254.1.222; RGB_DIR="${RGB_DIR:-$HOME/Desktop/표준데이터_rgb_5fps_frames}"
[ "$NOCAN" = 1 ] && GPS=0
OUT="${OUT:-out/std_live_$(date +%Y%m%d_%H%M%S)}"; mkdir -p "$OUT"; OUT="$(cd "$OUT" && pwd)"
export DISPLAY="${DISPLAY:-:1}"
say() { printf '\n== %s\n' "$*"; }
fail() { printf '\n!! %s\n' "$*"; exit 1; }

say "1. 점검"
if [ "$NOCAN" != 1 ]; then
  ip link show "$IFACE" >/dev/null 2>&1 || fail "$IFACE 없음 → Kvaser USB 연결 후 can0 켜기 (sudo)"
  ip link show "$IFACE" | grep -qE "state UP|[<,]UP[,>]" || fail "$IFACE 꺼져 있음 → can0 켜기 (sudo)"
  echo "  $IFACE: UP · $(ip -details link show "$IFACE" | grep -oP 'can <[^>]*> state \K\S+' || true)"
else echo "  NOCAN=1: CAN 송신 없음 (화면은 can0 이 켜져 있으면 듣기만)"; fi
ping -c 1 -W 1 "$OAK_IP" >/dev/null 2>&1 || fail "OAK 칩($OAK_IP) 응답 없음"
HOLD="$(pgrep -af 'oak_viewer[.]py|chip_replay[.]py|depthai_viewer|lib/lane_chip_nodes/lane_c(hip|am)_node' | grep -vE ' -c |pgrep' || true)"
[ -z "$HOLD" ] || fail "OAK 칩을 다른 프로그램이 쓰는 중 → 먼저 끄세요:
$HOLD"
N_RGB=$(ls "$RGB_DIR" 2>/dev/null | grep -cE '^[0-9]+\.png$' || true); [ "$N_RGB" -gt 0 ] || fail "RGB 없음: $RGB_DIR"
echo "  OAK 칩 응답 · RGB $START~$END ($RGB_DIR, ${HZ} fps, $([ "$LOOP" = 1 ] && echo '반복·시간 제한 없음' || echo '한 번')) · 송신 노드 빌드 $(stat -c '%y' "$WS/install/lane_can_nodes/lib/lane_can_nodes/lane_can_tx_node" | cut -d. -f1) · 화면 $DISPLAY"

if [ "$NOCAN" != 1 ]; then
  say "2. 안전 확인"
  echo "  0x320 으로 Request 2 + 경로(C0~C3) + 최대 $(( ${MAX_SPEED:-200} / 100 )) km/h (max_speed ${MAX_SPEED:-200}) 를 보냅니다. AURIX 가 액티브 명령으로 받아 조향·주행할 수 있습니다."
  read -r -p "  차량 구동 전원 상태(바퀴 띄움·구동 끔 등)를 확인했나요? [y/N] " ANS
  [ "$ANS" = y ] || [ "$ANS" = Y ] || fail "확인 안 됨 → 아무것도 보내지 않고 끝냄"
fi

export ROS_DOMAIN_ID="${ROS_DOMAIN_ID:-81}"; export ROS_LOCALHOST_ONLY=1
source /opt/ros/humble/setup.bash; source "$WS/install/setup.bash"
P="lib/lane_"; GPID=""; CD=""; VW=""
stop_nodes() { for n in "nodes/lane_cand_""node" "nodes/lane_state_""node" "post_nodes/lane_post_""node" "can_nodes/lane_can_tx_""node" "chip_nodes/realtest_""record" "chip_nodes/lane_chip_""node"; do pkill -f "$P$n" 2>/dev/null || true; done; }
stop_tx() { stop_nodes; [ -n "$GPID" ] && kill "$GPID" 2>/dev/null || true; GPID=""; sleep 0.7; [ -n "$CD" ] && kill "$CD" 2>/dev/null || true; CD=""; }
cleanup() { stop_tx; pkill -f "chip_nodes/lane_live_""viewer" 2>/dev/null || true; }
trap cleanup EXIT
stop_nodes; sleep 1; rm -f "$OUT"/*.csv "$OUT"/*.log

if [ "$GPS" = 1 ] && ! pgrep -f dummy_gps_activegood_can0.py >/dev/null; then
  say "3. GPS 더미 0x321 시작"
  python3 "$HERE/bench/dummy_gps_activegood_can0.py" --confirm-drive-disabled > "$OUT/gps_dummy_0x321.txt" 2>&1 & GPID=$!; sleep 3
  kill -0 "$GPID" 2>/dev/null || fail "GPS 더미가 바로 끝남 → $OUT/gps_dummy_0x321.txt"
  grep -q "CAN send failed" "$OUT/gps_dummy_0x321.txt" && fail "GPS 더미 송신 실패 → $OUT/gps_dummy_0x321.txt"
  echo "  송신 중"
fi

say "4. 노드 + 화면 시작 → 칩에 RGB $START~$END 를 ${HZ} fps 로 → $OUT"
if [ "$NOCAN" != 1 ]; then
  if [ "$ALLBUS" = 1 ]; then candump -L "$IFACE" > "$OUT/candump.log" 2>/dev/null & CD=$!
  else candump -L "$IFACE,320:7FF,321:7FF" > "$OUT/candump.log" 2>/dev/null & CD=$!; fi
fi
ros2 run lane_nodes lane_cand_node > "$OUT/cand_node.log" 2>&1 &
ros2 run lane_nodes lane_state_node > "$OUT/state_node.log" 2>&1 &
ros2 run lane_post_nodes lane_post_node > "$OUT/post_node.log" 2>&1 &
[ "$NOCAN" != 1 ] && { ros2 run lane_can_nodes lane_can_tx_node --ros-args -p can_interface:=$IFACE -p coef_scale:=${COEF_SCALE:-1.0} -p max_speed:=${MAX_SPEED:-200} > "$OUT/can_tx_node.log" 2>&1 & }
ros2 run lane_chip_nodes realtest_record.py --ros-args -p out_dir:="$OUT" -p idle_s:=4.0 > "$OUT/record.log" 2>&1 & REC_PID=$!
RECP=none; [ "$REC" = 1 ] && RECP="$OUT/live_view.avi"
ros2 run lane_chip_nodes lane_live_viewer.py --ros-args -p can_interface:=$IFACE -p lookahead:=${LOOKAHEAD:-2.0} -p record_avi:="$RECP" -p rx_csv:="$OUT/rx_320.csv" -p idle_exit_s:=0.0 \
  -p source_label:="표준데이터 영상 → 칩 ${HZ} fps$([ "$LOOP" = 1 ] && echo ' (반복)')" -p frame_start:=$START -p frame_end:=$END > "$OUT/viewer.log" 2>&1 & VW=$!
sleep 3
LOOPP=false; [ "$LOOP" = 1 ] && LOOPP=true
[ "$LOOP" = 1 ] && echo "  시간 제한 없음 — 끝내기: 화면 창에서 q / ESC"
ros2 run lane_chip_nodes lane_chip_node.py --ros-args -p rgb_dir:="$RGB_DIR" -p start:=$START -p end:=$END -p hz:=$HZ -p loop:=$LOOPP -p log_csv:="$OUT/chip.csv" 2>&1 | tee "$OUT/chip_node.log" \
  | grep --line-buffered -E "칩 연결|워밍업|시작|바퀴째|끝|Error|error|Traceback" &
CHIP=$!
for i in $(seq 1 60); do pgrep -f "chip_nodes/lane_chip_""node" >/dev/null && break; sleep 0.5; done   # ros2 run 이 실제 노드를 띄울 때까지 (안 기다리면 감시가 바로 끝남)
while kill -0 $VW 2>/dev/null && pgrep -f "chip_nodes/lane_chip_""node" >/dev/null; do sleep 0.5; done      # 화면 닫음 (또는 LOOP=0 에서 RGB 다 넣음)
for SIG in INT INT TERM KILL; do pgrep -f "chip_nodes/lane_chip_""node" >/dev/null || break; pkill -$SIG -f "chip_nodes/lane_chip_""node" 2>/dev/null || true; for i in 1 2 3 4 5 6 7 8; do pgrep -f "chip_nodes/lane_chip_""node" >/dev/null || break; sleep 0.5; done; done   # 칩 라이브러리가 첫 SIGINT 를 삼킬 때가 있어 단계적으로
wait $CHIP 2>/dev/null || true
for i in $(seq 1 30); do kill -0 $REC_PID 2>/dev/null || break; sleep 0.5; done                             # 기록 노드 저장 끝까지
stop_tx
echo "  재생 끝 → 송신·GPS 멈춤 (화면 창은 그대로)"

say "5. 판정"
[ -s "$OUT/post.csv" ] || fail "post.csv 없음 → $OUT/*.log 확인"
python3 "$WS/pkg_scripts/check_status_rule.py" "$OUT/post.csv" || echo "  !! status 규칙 불일치"
python3 - "$OUT" <<'PY'
import csv, sys, collections, os
out = sys.argv[1]
P = [r for r in csv.DictReader(open(f'{out}/post.csv')) if r['valid'] in ('1', '1.0')]
st = collections.Counter(int(float(r['status'])) for r in P)
chip = list(csv.DictReader(open(f'{out}/chip.csv'))) if os.path.exists(f'{out}/chip.csv') else []
lat = sorted(float(r['latency_ms']) for r in chip if r['dropped'] == '0')
laps = (max(int(r['frame']) for r in chip) - min(int(r.get('rgb') or r['frame']) for r in chip)) // max(1, len({r.get('rgb') for r in chip})) + 1 if chip else 0
print(f'  RGB {len(chip)}장 넣음 (약 {laps}바퀴) · 칩 발행 {len(lat)} · 버림 {sum(r["dropped"]=="1" for r in chip)}' + (f' · 칩 지연 중앙값 {lat[len(lat)//2]:.0f} ms' if lat else ''))
print(f'  /lane/post {len(P)}프레임: Good {st[1]} · Normal {st[2]} · Bad {st[3]}')
if os.path.exists(f'{out}/candump.log'):
    req = collections.Counter(int(l.split('##')[1].strip()[1:][4:6], 16) for l in open(f'{out}/candump.log') if ' 320##' in l)
    print(f'  can0 0x320 {sum(req.values())}프레임: Request 2 = {req[2]} · Request 0 = {req[0]}')
PY
if [ "$NOCAN" != 1 ]; then
  grep ' 320##' "$OUT/candump.log" > "$OUT/candump_320.log" || true
  python3 "$WS/pkg_scripts/check_aurix_guard.py" "$OUT/candump.log" || true                     # AURIX(1113_fix) 가드: OK-ACTIVE = 액티브 명령으로 받음
  if [ "$MATLAB" = 1 ] && command -v matlab >/dev/null; then
    echo "  MATLAB 기대 바이트 대조 (verify_realtest_tx, 약 1분) ..."
    matlab -batch "cd('$HERE'); verify_realtest_tx('$OUT');" 2>&1 | grep -v '^\s*$' | tail -3
  fi
fi
say "끝: $OUT"
if kill -0 $VW 2>/dev/null; then echo "  화면 창은 켜 둠 — 창에서 q / ESC 로 닫으세요"; while kill -0 $VW 2>/dev/null; do sleep 1; done; fi
trap - EXIT; cleanup
