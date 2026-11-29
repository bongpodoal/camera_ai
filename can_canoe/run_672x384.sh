#!/usr/bin/env bash
# 672x384 입력 A-YOLOM(n) L0(lane only) 6 SHAVE — Raw 켬 / Raw 끔 각 1분 측정 (2026-11-01 카메라PC 준비본).
# 사용자가 "시작" 이라고 한 뒤에만 GO=시작 을 붙여 실행한다. GO 가 없으면 실행될 명령과 미확정 값만 출력하고 끝낸다.
# 필수: NIC=<카메라가 꽂힌 이더넷 이름>.  나머지는 기본값이 있다.
#   예) NIC=enp5s0 ./run_672x384.sh              (명령만 출력)
#       GO=시작 NIC=enp5s0 ./run_672x384.sh       (실제 실행: rawon → rawoff 각 DURATION 초, REPEAT 회)
# Raw 켬/끔 의 차이는 --raw (와 아래 미확정 변수) 뿐이고 모델·카메라·fps·길이는 같다.
set -u
cd "$(dirname "$0")"
NIC=${NIC:?NIC=<카메라가 꽂힌 이더넷 이름> 을 지정}
ARCHIVE=${ARCHIVE:-$HOME/models/a_yolom_n_cam01_ft1_L0_lane_only_672x384_openvino_2022.1_6shave.blob}   # 7 SHAVE 는 ..._7shave.blob 로 지정
PY=${PY:-$HOME/venvs/camera_ai/bin/python}
IP=${IP:-169.254.1.222}
FPS=${FPS:-5}                       # 5 fps 를 못 채우면 FPS=4 로 다시 (사용자 확인 후). 결과표에는 실제 fps_avg 를 적는다
DURATION=${DURATION:-60}
REPEAT=${REPEAT:-1}                 # rawon→rawoff 를 몇 번 (번갈아)
WAIT=${WAIT:-30}                    # 실행 사이 대기 초 (직전 run 직후 시작 실패 방지)
INTERFACE=${INTERFACE:-virtual}     # 이번 측정은 CAN 하드웨어 불필요 (가상). Kvaser 로 보내려면 INTERFACE=kvaser CHANNEL=0
CHANNEL=${CHANNEL:-r672}
STAMP=${STAMP:-$(date +%Y%m%d_%H%M)}
OUTROOT=${OUTROOT:-runs}

# ---- 사용자 확인 대기 중인 값 (확정되면 아래 기본값을 바꾸거나 환경변수로 지정) -------------------------------------
RAWON_VIDEO=${RAWON_VIDEO:-on}      # [미확정] Raw 켬의 영상: on = RGB+깊이 프레임, rgb = RGB 프레임만 (정의는 "RGB")
RAWOFF_VIDEO=${RAWOFF_VIDEO:-}      # [미확정] Raw 끔의 영상: 비움 = 영상 안 받음(프레임 번호·시간·지연만), rgb = RGB 프레임도 받음
TENSORS_EVERY=${TENSORS_EVERY:-0}   # [미확정] Raw 켬 원시 출력 텐서(.npz) 저장 간격 초. 0 = 저장 안 함, 0.2 = 매 프레임(60초에 약 1 GB, 저장 부하가 지연에 섞임), 1 = 초당 1장
MODE=${MODE:-vehicle}               # [미확정] vehicle | debug (이전 512x288 Raw 켬 기록은 debug)
DEPTH_CHECK=${DEPTH_CHECK:-off}     # [미확정] on 이면 Raw 켬 run 에만 --depth-check on --no-window 추가 (MODE=debug 와 RAWON_VIDEO=on 필요)
LOGFILES=${LOGFILES:-all}           # all | candidates (기록 범위. 두 조건 같은 값)
# -----------------------------------------------------------------------------------------------------------------------------------

cmd() {   # cmd <rawon|rawoff> <번호>  → 한 줄 명령
    local name=$1 i=$2 out="$OUTROOT/${STAMP}_672x384_L0_6shave_${FPS}fps_${1}_${2}" a
    a="$PY can_demo.py --model a_yolom_n --archive $ARCHIVE --ip $IP --fps $FPS --duration $DURATION --mode $MODE --log-files $LOGFILES --nic $NIC --interface $INTERFACE --channel $CHANNEL --out-dir $out"
    if [ "$name" = rawon ]; then
        a="$a --raw on --video $RAWON_VIDEO --raw-tensors-every $TENSORS_EVERY"
        [ "$DEPTH_CHECK" = on ] && a="$a --depth-check on --no-window"
    else
        a="$a --raw off"
        [ -n "$RAWOFF_VIDEO" ] && a="$a --video $RAWOFF_VIDEO"
    fi
    echo "$a"
}

echo "설정: ${DURATION}s x $REPEAT회, ${FPS} fps, mode=$MODE, 기록=$LOGFILES, CAN=$INTERFACE/$CHANNEL"
echo "미확정 값: RAWON_VIDEO=$RAWON_VIDEO  RAWOFF_VIDEO='${RAWOFF_VIDEO}'  TENSORS_EVERY=$TENSORS_EVERY  MODE=$MODE  DEPTH_CHECK=$DEPTH_CHECK"
if [ "${GO:-}" != "시작" ]; then
    echo "[출력만] GO=시작 이 없어 실행하지 않는다. 실행될 명령:"
    for i in $(seq 1 "$REPEAT"); do cmd rawon "$i"; cmd rawoff "$i"; done
    exit 0
fi

[ -f "$ARCHIVE" ] || { echo "모델 파일이 없다: $ARCHIVE"; exit 1; }
case "$(basename "$ARCHIVE")" in *672x384*_L0_*|*_L0_*672x384*) ;; *) echo "파일 이름에 _L0_ 와 672x384 가 모두 있어야 한다"; exit 1;; esac
[ -x "$PY" ] || { echo "파이썬이 없다: $PY"; exit 1; }
spd=$(cat "/sys/class/net/$NIC/speed" 2>/dev/null || echo -1)
[ "$spd" -ge 100 ] 2>/dev/null || { echo "NIC $NIC 링크가 없거나 100 Mbps 미만이다(speed=$spd). 케이블·PoE 확인"; exit 1; }
ip -4 addr show "$NIC" | grep -q "169.254.1.10/" || { echo "NIC $NIC 에 169.254.1.10/16 이 없다. 고정 IP 프로필 필요"; exit 1; }
ping -c 2 -W 2 "$IP" >/dev/null 2>&1 || { echo "카메라($IP)가 ping 에 응답하지 않는다"; exit 1; }
mkdir -p "$OUTROOT"
for i in $(seq 1 "$REPEAT"); do
    for name in rawon rawoff; do
        c=$(cmd "$name" "$i"); out="$OUTROOT/${STAMP}_672x384_L0_6shave_${FPS}fps_${name}_${i}"
        echo "=== $name #$i ($(date +%H:%M:%S), ${DURATION}s) → $out"
        eval "$c" | tee "$out.log" | tail -3
        echo "대기 ${WAIT}s"; sleep "$WAIT"
    done
done
echo "끝. 결과 폴더: $OUTROOT/${STAMP}_672x384_L0_6shave_${FPS}fps_*  (fps_avg 가 ${FPS} 에 못 미치면 사용자에게 알리고 FPS=4 재측정 여부 확인)"
