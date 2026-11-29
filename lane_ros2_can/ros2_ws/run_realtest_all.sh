#!/usr/bin/env bash
# 실전 시험 한 번에 (터미널에서 직접 실행):
#   점검(can0·OAK 칩·칩을 잡은 다른 프로그램·빌드) → 차량 구동 전원 분리 확인(y) → GPS 더미 0x321 시작
#   → 칩 추론 → lane_cand → lane_state → lane_post(원래 status 규칙: Bad = 양쪽 X 3프레임 이상) → lane_can_tx 0x320 (run_realtest.sh)
#   → GPS 더미 멈춤 → 판정 (status 규칙 독립 검사 · Request/status 집계 · MATLAB 기대 바이트 대조)
#
# 사용 (어느 폴더에서나):
#   bash ~/Desktop/matlab_result/ayolom_postprocess/9_ROS2_Humble_post_node_20261126/ros2_ws/run_realtest_all.sh                       # 전체 4506프레임 (약 15분)
#   START=2502 END=2801 bash ~/Desktop/matlab_result/ayolom_postprocess/9_ROS2_Humble_post_node_20261126/ros2_ws/run_realtest_all.sh   # 300프레임 (약 1분)
#   옵션: GPS=0 (GPS 더미 없이) · OUT=out/이름 (결과 폴더, 기본 out/realtest_<날짜_시각>) · MATLAB=0 (MATLAB 판정 생략)
#
# canpc(차) 수신까지 확인하려면: 이 스크립트를 실행하기 전에 canpc MATLAB 에서  R = car_0x320_steer('Channel', 1)  을 켜 두고,
#   끝난 뒤 canpc 가 출력한 'RESULT ...' 한 줄로 이 PC MATLAB 에서  check_car_steer('<결과 폴더>', 'RESULT ...')
# can0 켜기 (sudo, 이 스크립트 전에 한 번):
#   sudo ip link set can0 type can bitrate 500000 sample-point 0.8 dbitrate 2000000 dsample-point 0.8 fd on restart-ms 100 && sudo ip link set can0 txqueuelen 1000 && sudo ip link set up can0
set -e
WS="$(cd "$(dirname "$0")" && pwd)"; HERE="$(cd "$WS/.." && pwd)"; cd "$WS"
START="${START:-2502}"; END="${END:-7007}"; GPS="${GPS:-1}"; MATLAB="${MATLAB:-1}"; IFACE=can0; OAK_IP=169.254.1.222
OUT="${OUT:-out/realtest_$(date +%Y%m%d_%H%M%S)}"; mkdir -p "$OUT"; OUT="$(cd "$OUT" && pwd)"
say() { printf '\n== %s\n' "$*"; }
fail() { printf '\n!! %s\n' "$*"; exit 1; }

say "1. 점검"
ip link show "$IFACE" >/dev/null 2>&1 || fail "$IFACE 없음 → Kvaser USB 연결 확인 후 위 'can0 켜기' 명령 (sudo)"
ip link show "$IFACE" | grep -q "state UP" || fail "$IFACE 꺼져 있음 → 위 'can0 켜기' 명령 (sudo)"
CST="$(ip -details link show "$IFACE" | grep -oP 'can <[^>]*> state \K\S+' || true)"
echo "  $IFACE: UP · $CST · $(ip -details link show "$IFACE" | grep -oP 'bitrate \d+' | head -1) / $(ip -details link show "$IFACE" | grep -oP 'dbitrate \d+')"
[ "$CST" = "ERROR-ACTIVE" ] || echo "  (주의) $IFACE 상태 $CST — 오류가 계속되면 can0 down/up 후 다시"
ping -c 1 -W 1 "$OAK_IP" >/dev/null 2>&1 || fail "OAK 칩($OAK_IP) 응답 없음 → PoE 케이블·전원 확인"
echo "  OAK 칩 $OAK_IP 응답"
HOLD="$(pgrep -af 'oak_viewer[.]py|chip_replay[.]py|depthai_viewer|lib/lane_chip_nodes/lane_c(hip|am)_node' | grep -vE ' -c |pgrep' || true)"
[ -z "$HOLD" ] || fail "OAK 칩을 다른 프로그램이 쓰는 중 → 먼저 끄세요:
$HOLD"
[ -x "$WS/install/lane_post_nodes/lib/lane_post_nodes/lane_post_node" ] || fail "빌드 없음 → colcon build"
echo "  노드 빌드: $(stat -c '%y' "$WS/install/lane_post_nodes/lib/lane_post_nodes/lane_post_node" | cut -d. -f1)"
BUS=$(timeout 1 candump -L "$IFACE" 2>/dev/null | wc -l || true); echo "  버스 1초 수신 ${BUS}프레임 (AURIX 등)"

say "2. 안전 확인"
echo "  0x320 으로 Request 2 + 경로(C0~C3)를 보냅니다. AURIX 가 버스에 있으면 차가 움직일 수 있습니다."
read -r -p "  차량 구동 전원 분리(바퀴 띄움·구동 끔)를 확인했나요? [y/N] " ANS
[ "$ANS" = y ] || [ "$ANS" = Y ] || fail "확인 안 됨 → 아무것도 보내지 않고 끝냄"

GPID=""
cleanup() { [ -n "$GPID" ] && kill "$GPID" 2>/dev/null && echo "  GPS 더미 멈춤" || true; }
trap cleanup EXIT
if [ "$GPS" = 1 ]; then
  say "3. GPS 더미 0x321 시작"
  if pgrep -f dummy_gps_activegood_can0.py >/dev/null; then echo "  이미 실행 중 → 그대로 사용"
  else
    ( source /opt/ros/humble/setup.bash; export ROS_DOMAIN_ID=81 ROS_LOCALHOST_ONLY=1
      exec python3 "$HERE/bench/dummy_gps_activegood_can0.py" --confirm-drive-disabled ) > "$OUT/gps_dummy_0x321.txt" 2>&1 &
    GPID=$!; sleep 3
    kill -0 "$GPID" 2>/dev/null || fail "GPS 더미가 바로 끝남 → $OUT/gps_dummy_0x321.txt"
    grep -q "CAN send failed" "$OUT/gps_dummy_0x321.txt" && fail "GPS 더미 송신 실패 (ACK 없음?) → $OUT/gps_dummy_0x321.txt"
    echo "  송신 중: $(grep 'TX ' "$OUT/gps_dummy_0x321.txt" | tail -1 | sed 's/.*TX/TX/' | cut -c1-40) ..."
  fi
fi

say "4. 실전 시험 $START~$END → $OUT"
START="$START" END="$END" OUT="$OUT" bash "$WS/run_realtest.sh"
cleanup; GPID=""

say "5. 판정"
grep ' 320##' "$OUT/candump.log" > "$OUT/candump_320.log" || true
N320=$(wc -l < "$OUT/candump_320.log"); echo "  can0 로 실제 나간 0x320: ${N320}프레임 · 시험 뒤 $IFACE: $(ip -details link show "$IFACE" | grep -oP 'can <[^>]*> state \K\S+')"
[ "$N320" -gt 0 ] || fail "0x320 이 하나도 안 나감"
python3 "$WS/pkg_scripts/check_status_rule.py" "$OUT/post.csv" || echo "  !! status 규칙 불일치 (위 목록)"
python3 "$WS/pkg_scripts/check_aurix_guard.py" "$OUT/candump.log" || true                     # AURIX(1113_fix) 가드: OK-ACTIVE = 액티브 명령으로 받음
python3 - "$OUT" <<'EOF'
import csv, sys, collections
out = sys.argv[1]
P = [r for r in csv.DictReader(open(f'{out}/post.csv')) if r['valid'] in ('1', '1.0')]
st = collections.Counter(int(float(r['status'])) for r in P)
req = collections.Counter()
for line in open(f'{out}/candump_320.log'):
    h = line.split('##')[1].strip()[1:]          # 플래그 1자리 뒤가 데이터
    req[int(h[4:6], 16)] += 1
chip = list(csv.DictReader(open(f'{out}/chip.csv'))) if __import__('os').path.exists(f'{out}/chip.csv') else []
pub = sum(1 for r in chip if r.get('dropped') == '0')
print(f'  칩 발행 {pub}/{len(chip)} · /lane/post {len(P)}프레임: Good {st[1]} · Normal {st[2]} · Bad {st[3]}')
print(f'  0x320 Request 2 = {req[2]}프레임 · Request 0 = {req[0]}프레임 (Bad·시작 전·끝 = 0)')
EOF
if [ "$MATLAB" = 1 ] && command -v matlab >/dev/null; then
  echo "  MATLAB 기대 바이트 대조 (verify_realtest_tx, 약 1분) ..."
  matlab -batch "cd('$HERE'); verify_realtest_tx('$OUT');" 2>&1 | grep -v '^\s*$' | tail -3
fi
say "끝: $OUT"
echo "  canpc 를 켜 두었다면: canpc 의 RESULT 줄로  check_car_steer('$OUT', 'RESULT ...')"
