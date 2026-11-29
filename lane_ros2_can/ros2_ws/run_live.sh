#!/usr/bin/env bash
# 실시간 (터미널에서 직접 실행): OAK 카메라 → 칩 추론 → lane_cand → lane_state → lane_post(원래 status 규칙: Bad = 양쪽 X 3프레임 이상) → lane_can_tx 0x320 (can0)
#   + 실시간 화면 (카메라 영상 · 좌우 차선 · status · CAN 송신 · CAN 수신(버스에 실린 0x320 바이트·조향 ref)) + GPS 더미 0x321
#   → 끝나면 판정 (status 규칙 독립 검사 · Request 집계 · MATLAB 기대 바이트 대조)
# 사용:  bash ~/Desktop/matlab_result/ayolom_postprocess/9_ROS2_Humble_post_node_20261126/ros2_ws/run_live.sh            (시간 제한 없음: 화면에서 q / ESC 또는 Ctrl+C 까지, 창 계속 켜짐)
#        DUR=300 bash .../run_live.sh   (300초 뒤 끝)  ·  GPS=0 (GPS 더미 없이)  ·  OUT=out/이름  ·  MATLAB=0
#        연속(DUR=0) 기본: 화면 녹화 끔(REC=1 로 켬, 약 1.6 GB/시간) · candump 는 0x320·0x321 만(ALLBUS=1 이면 AURIX 포함 전체, 약 0.9 GB/시간) · 입력이 멈춰도 창 유지
# 끝내기: 화면 창에서 q 또는 ESC, 터미널에 quit 엔터 (또는 Ctrl+C)
# 2026-11-29 시작 질문 2개: ① 디버깅 모드? y = 아래 기록 전부 · n = 기록 안 함(노드 *.log 만)  ② 실행하시겠습니까? y = 시작
# 2026-11-29 stop/start: 실행 중 터미널에 stop 엔터 → 카메라·칩은 켠 채 발행만 멈춤 (0.5 s 안에 0x320 = Request 0 비활성, GPS 더미 계속)
#   → ~/car_setup/live_params.sh (COEF_SCALE·MAX_SPEED·LOOKAHEAD) 고쳐 저장 → start 엔터 → 파라미터 다시 읽고 후처리·송신·기록·화면 노드를 새로 띄워 이어감
#   기록은 구간마다 OUT/seg01, seg02 … (cand/state/post/can_tx.csv · rx_320.csv · live_view.avi · params.txt), cam/ · chip.csv · candump.log 는 OUT 에 하나
# 기록 (OUT, 기본 out/live_<날짜_시각>): cam/*.jpg (칩에 넣은 카메라 영상) · chip.csv · cand/state/post/can_tx.csv · candump.log · rx_320.csv · live_view.avi (화면 그대로)
set -e
WS="$(cd "$(dirname "$0")" && pwd)"; HERE="$(cd "$WS/.." && pwd)"; cd "$WS"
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
HOLD="$(pgrep -af 'oak_viewer[.]py|chip_replay[.]py|depthai_viewer|lib/lane_chip_nodes/lane_c(hip|am)_node' | grep -vE ' -c |pgrep' || true)"   # 실제 실행 파일만 (다른 셸 명령 글자에 안 걸리게)
[ -z "$HOLD" ] || fail "OAK 칩을 다른 프로그램이 쓰는 중 → 먼저 끄세요:
$HOLD"
echo "  OAK 칩 응답 · 노드 빌드 $(stat -c '%y' "$WS/install/lane_post_nodes/lib/lane_post_nodes/lane_post_node" | cut -d. -f1) · 화면 $DISPLAY"

say "2. 실행 설정"
while :; do   # 2026-11-29 디버깅 모드: y = 화면 영상·카메라 jpg·chip.csv·candump·노드 3개(cand/state/post) 출력·can_tx·rx_320 전부 기록, n = 기록 안 함 (노드 *.log 만)
  read -r -p "  디버깅 모드로 실행하시겠습니까? [y/n] " DBG
  case "$DBG" in y|Y) DEBUG=1; REC=1; ALLBUS=1; break ;; n|N) DEBUG=0; REC=0; break ;; *) echo "  y 또는 n 을 입력하세요" ;; esac
done
[ "$DEBUG" = 1 ] && echo "  → 디버깅 모드: 전부 기록 (화면 녹화 약 1.6 GB/시간 · candump 버스 전체 약 0.9 GB/시간 · 카메라 jpg)" || echo "  → 일반 모드: 기록 안 함"
echo "  0x320 으로 Request 2 + 경로(C0~C3)를 실시간으로 보냅니다. AURIX 가 버스에 있으면 차가 움직일 수 있습니다."
read -r -p "  실행하시겠습니까? [y/N] " ANS
[ "$ANS" = y ] || [ "$ANS" = Y ] || fail "실행 안 함 → 아무것도 보내지 않고 끝냄"

export ROS_DOMAIN_ID="${ROS_DOMAIN_ID:-81}"; export ROS_LOCALHOST_ONLY=1
source /opt/ros/humble/setup.bash; source "$WS/install/setup.bash"
P="lib/lane_"; GPID=""; CD=""
PARAMS="${PARAMS:-$HOME/car_setup/live_params.sh}"; PAUSE="$OUT/.pause"; rm -f "$PAUSE"; SEG=0; VW=""
num() { [[ "$1" =~ ^-?[0-9]+(\.[0-9]+)?$ ]]; }
load_params() {   # 파일 값이 기준 (파일에 없으면 1.0 · 200 · 2.0). 숫자가 아니면 거부
  local C="${COEF_SCALE:-1.0}" M="${MAX_SPEED:-200}" L="${LOOKAHEAD:-2.0}" B="${WHEELBASE:-0.44}" H="${CAM_HEIGHT:-1.2}" T="${CAM_PITCH:-2.4}" k v
  if [ -f "$PARAMS" ]; then
    while IFS='=' read -r k v; do v="${v%%#*}"; v="${v//[[:space:]]/}"
      case "$k" in COEF_SCALE) C="$v";; MAX_SPEED) M="$v";; LOOKAHEAD) L="$v";; WHEELBASE) B="$v";; CAM_HEIGHT) H="$v";; CAM_PITCH) T="$v";; esac
    done < <(grep -E '^(COEF_SCALE|MAX_SPEED|LOOKAHEAD|WHEELBASE|CAM_HEIGHT|CAM_PITCH)=' "$PARAMS")
  fi
  num "$C" && [[ "$M" =~ ^[0-9]+$ ]] && num "$L" && num "$B" && num "$H" && num "$T" || { echo "  !! 파라미터 값이 숫자가 아님: COEF_SCALE=$C MAX_SPEED=$M LOOKAHEAD=$L WHEELBASE=$B CAM_HEIGHT=$H CAM_PITCH=$T ($PARAMS)"; return 1; }
  COEF_SCALE="$C"; MAX_SPEED="$M"; LOOKAHEAD="$L"; WHEELBASE="$B"; CAM_HEIGHT="$H"; CAM_PITCH="$T"
}
SEGN="lib/lane_(nodes/lane_(cand|state)_node|post_nodes/lane_post_node|can_nodes/lane_can_tx_node|chip_nodes/(realtest_record|lane_live_viewer))"
stop_seg() {      # 후처리·송신·기록·화면 노드만 끔 (카메라 노드·GPS 더미·candump 는 그대로)
  VW=""
  pkill -TERM -f "chip_nodes/lane_live_""viewer" 2>/dev/null || true; pkill -INT -f "chip_nodes/realtest_""record" 2>/dev/null || true
  for i in $(seq 1 24); do pgrep -f "chip_nodes/(lane_live_""viewer|realtest_""record)" >/dev/null || break; sleep 0.25; done   # 영상·CSV 저장 기다림
  for n in "nodes/lane_cand_""node" "nodes/lane_state_""node" "post_nodes/lane_post_""node" "can_nodes/lane_can_tx_""node" "chip_nodes/realtest_""record" "chip_nodes/lane_live_""viewer"; do pkill -f "$P$n" 2>/dev/null || true; done
  for i in $(seq 1 20); do pgrep -f "$SEGN" >/dev/null || break; sleep 0.25; done
}
start_seg() {     # 새 구간: 이전 구간 노드 끄고, 읽은 파라미터로 다시 띄움
  stop_seg
  SEG=$((SEG + 1)); SD="$OUT/seg$(printf %02d $SEG)"; mkdir -p "$SD"
  VARGS=(); [ "$DEBUG" = 1 ] && VARGS=(-p record_avi:="$SD/live_view.avi" -p rx_csv:="$SD/rx_320.csv")
  printf 'COEF_SCALE=%s MAX_SPEED=%s LOOKAHEAD=%s WHEELBASE=%s CAM_HEIGHT=%s CAM_PITCH=%s start=%s\n' "$COEF_SCALE" "$MAX_SPEED" "$LOOKAHEAD" "$WHEELBASE" "$CAM_HEIGHT" "$CAM_PITCH" "$(date '+%F_%T')" > "$SD/params.txt"
  ros2 run lane_can_nodes lane_can_tx_node --ros-args -p can_interface:=$IFACE -p coef_scale:=$COEF_SCALE -p max_speed:=$MAX_SPEED > "$SD/can_tx_node.log" 2>&1 &
  ros2 run lane_nodes lane_cand_node --ros-args -p cam_height_m:=$CAM_HEIGHT -p cam_pitch_deg:=$CAM_PITCH > "$SD/cand_node.log" 2>&1 &
  ros2 run lane_nodes lane_state_node > "$SD/state_node.log" 2>&1 &
  ros2 run lane_post_nodes lane_post_node > "$SD/post_node.log" 2>&1 &
  [ "$DEBUG" = 1 ] && { ros2 run lane_chip_nodes realtest_record.py --ros-args -p out_dir:="$SD" -p idle_s:=4.0 > "$SD/record.log" 2>&1 & }
  ros2 run lane_chip_nodes lane_live_viewer.py --ros-args -p can_interface:=$IFACE -p lookahead:=$LOOKAHEAD -p wheelbase:=$WHEELBASE -p cam_height_m:=$CAM_HEIGHT -p cam_pitch_deg:=$CAM_PITCH "${VARGS[@]}" -p pause_file:="$PAUSE" -p idle_exit_s:=$IDLE_EXIT.0 > "$SD/viewer.log" 2>&1 & VW=$!
  echo "  구간 $(basename "$SD"): 조향 x$COEF_SCALE · 최대속도 $MAX_SPEED (km/h×100) · 화면 주시 $LOOKAHEAD m · 화면 축거 $WHEELBASE m · 카메라 높이 $CAM_HEIGHT m · 피치 $CAM_PITCH° → $SD"
}
stop_all() { stop_seg; pkill -f "chip_nodes/lane_cam_""node" 2>/dev/null || true; }
cleanup() { stop_all; [ -n "$GPID" ] && kill "$GPID" 2>/dev/null || true; sleep 0.7; [ -n "$CD" ] && kill "$CD" 2>/dev/null || true; rm -f "$PAUSE"; }
trap cleanup EXIT
stop_all; sleep 1; rm -f "$OUT"/*.csv "$OUT"/*.log
load_params || fail "파라미터 파일 확인: $PARAMS"

if [ "$GPS" = 1 ] && ! pgrep -f dummy_gps_activegood_can0.py >/dev/null; then
  say "3. GPS 더미 0x321 시작"
  python3 "$HERE/bench/dummy_gps_activegood_can0.py" --confirm-drive-disabled > "$OUT/gps_dummy_0x321.txt" 2>&1 & GPID=$!; sleep 3
  kill -0 "$GPID" 2>/dev/null || fail "GPS 더미가 바로 끝남 → $OUT/gps_dummy_0x321.txt"
  grep -q "CAN send failed" "$OUT/gps_dummy_0x321.txt" && fail "GPS 더미 송신 실패 → $OUT/gps_dummy_0x321.txt"
  echo "  송신 중"
fi

say "4. 노드 + 화면 시작 (DUR=${DUR}s) → $OUT"
cd_on()  { [ "$DEBUG" = 1 ] && [ -z "$CD" ] && { candump -L "$IFACE" >> "$OUT/candump.log" 2>/dev/null & CD=$!; } || true; }   # stop 중엔 끄고 start 때 이어 붙임
cd_off() { [ -n "$CD" ] && { kill "$CD" 2>/dev/null || true; wait "$CD" 2>/dev/null || true; CD=""; } || true; }
cd_on
CARGS=(); [ "$DEBUG" = 1 ] && CARGS=(-p save_dir:="$OUT/cam" -p log_csv:="$OUT/chip.csv")
start_seg
sleep 3
ros2 run lane_chip_nodes lane_cam_node.py --ros-args -p trigger:=${TRIGGER:-camera} -p cam_fps:=${CAM_FPS:-5.0} -p duration_s:=$DUR "${CARGS[@]}" -p pause_file:="$PAUSE" 2>&1 | tee "$OUT/cam_node.log" | grep --line-buffered -E "연결|워밍업|시작|발행|멈춤|끝|Error|error|Traceback" &
CAM=$!
for i in $(seq 1 60); do pgrep -f "chip_nodes/lane_cam_""node" >/dev/null && break; sleep 0.5; done   # ros2 run 이 실제 노드를 띄울 때까지 (안 기다리면 감시가 바로 끝남)
echo "  ── 터미널 명령: stop 엔터 (카메라 켠 채 송신 비활성) · start 엔터 (파라미터 다시 읽고 이어감) · quit 엔터 (끝)"
STATE=run
while pgrep -f "chip_nodes/lane_cam_""node" >/dev/null; do                                         # 카메라 끝(DUR) · 화면 닫음 · quit
  if [ -n "$VW" ] && ! kill -0 "$VW" 2>/dev/null; then echo "  화면 창 닫힘 → 끝"; break; fi
  CMD=""; if [ -t 0 ]; then read -r -t 1 CMD || true; else sleep 1; fi
  case "$CMD" in
    stop)  if [ "$STATE" = stop ]; then echo "  이미 멈춤 (start 로 이어감)"; continue; fi
           touch "$PAUSE"; STATE=stop; sleep 1; cd_off                                              # 1 s 뒤 candump 끔 (Request 0 으로 바뀌는 순간까지는 남김)
           echo "  ■ 멈춤: 카메라·칩은 켜 둠 · 0x320 = Request 0 (비활성) · GPS 더미 계속 · 기록 전부 멈춤"
           echo "    파라미터 고치기: $PARAMS 저장 후 start 엔터" ;;
    start) if [ "$STATE" = run ]; then echo "  이미 실행 중 (먼저 stop)"; continue; fi
           if ! load_params; then echo "  → 멈춘 상태 유지. 파일 고친 뒤 다시 start"; continue; fi
           cd_on; start_seg; sleep 2
           pgrep -f "can_nodes/lane_can_tx_""node" >/dev/null || { echo "  !! 송신 노드가 안 떴음 → $SD/can_tx_node.log 확인. 멈춘 상태 유지"; continue; }
           rm -f "$PAUSE"; STATE=run; echo "  ▶ 이어감 (0x320 다시 실제 경로 송신)" ;;
    quit|q|exit) echo "  끝냄"; break ;;
    "") ;;
    *) echo "  모르는 명령: $CMD  (stop · start · quit)" ;;
  esac
done
touch "$PAUSE"                                                                                       # 끝낼 때 먼저 발행 멈춤 → Request 0
for SIG in INT INT TERM KILL; do pgrep -f "chip_nodes/lane_cam_""node" >/dev/null || break; pkill -$SIG -f "chip_nodes/lane_cam_""node" 2>/dev/null || true; for i in 1 2 3 4 5 6 7 8; do pgrep -f "chip_nodes/lane_cam_""node" >/dev/null || break; sleep 0.5; done; done   # 칩 라이브러리가 첫 SIGINT 를 삼킬 때가 있어 단계적으로
wait $CAM 2>/dev/null || true
stop_seg; [ -n "$GPID" ] && kill "$GPID" 2>/dev/null || true; GPID=""
cleanup; trap - EXIT
if [ "$DEBUG" != 1 ]; then say "끝 (일반 모드: 기록·판정 없음, 노드 로그만 $OUT)"; exit 0; fi
echo "  기록: candump $(wc -l < "$OUT/candump.log")줄 · 구간 $SEG개"

say "5. 판정"
grep ' 320##' "$OUT/candump.log" > "$OUT/candump_320.log" || true
for SD in "$OUT"/seg*/; do
  SD="${SD%/}"; [ -s "$SD/post.csv" ] || { echo "  $(basename "$SD"): post.csv 없음 → $SD/*.log 확인"; continue; }
  echo "  [$(basename "$SD")] $(cat "$SD/params.txt")"
  python3 "$WS/pkg_scripts/check_status_rule.py" "$SD/post.csv" || echo "  !! status 규칙 불일치"
done
python3 "$WS/pkg_scripts/check_aurix_guard.py" "$OUT/candump.log" || true                     # AURIX(1113_fix) 가드: OK-ACTIVE = 액티브 명령으로 받음
python3 - "$OUT" <<'PY'
import csv, sys, collections, os, glob
out = sys.argv[1]
req = collections.Counter(int(l.split('##')[1].strip()[1:][4:6], 16) for l in open(f'{out}/candump_320.log'))
chip = list(csv.DictReader(open(f'{out}/chip.csv'))) if os.path.exists(f'{out}/chip.csv') else []
lat = sorted(float(r['latency_ms']) for r in chip if r['dropped'] == '0')
print(f'  카메라 프레임 {len(chip)} · 칩 발행 {len(lat)} · 칩 밀림 {sum(r["dropped"]=="1" for r in chip)} · 카메라 없음 {sum(r["dropped"]=="2" for r in chip)}'
      + (f' · 칩 지연 중앙값 {lat[len(lat)//2]:.0f} ms' if lat else ''))
for p in sorted(glob.glob(f'{out}/seg*/post.csv')):
    P = [r for r in csv.DictReader(open(p)) if r['valid'] in ('1', '1.0')]
    st = collections.Counter(int(float(r['status'])) for r in P)
    print(f'  {os.path.basename(os.path.dirname(p))} /lane/post {len(P)}프레임: Good {st[1]} · Normal {st[2]} · Bad {st[3]}')
print(f'  can0 0x320 전체 {sum(req.values())}프레임: Request 2 = {req[2]} · Request 0 = {req[0]}')
PY
if [ "$MATLAB" = 1 ] && command -v matlab >/dev/null; then
  echo "  MATLAB 기대 바이트 대조 (verify_realtest_tx, 약 1분) ..."
  matlab -batch "cd('$HERE'); verify_realtest_tx('$OUT');" 2>&1 | grep -v '^\s*$' | tail -3
fi
say "끝: $OUT  (구간별 seg01 … 안에 live_view.avi · post.csv)"
