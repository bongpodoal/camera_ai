#!/bin/bash
# v18 실테스트 연속 기록 (카메라PC용). T7 의 run_continuous.sh + run_v18.sh 와 같은 조건·같은 기록, 경로·NIC 만 이 PC 에 맞춤.
# 조건: ReLU 672x384 6SHAVE, Raw 끔 + 깊이 켬(--video on) + debug, 5 fps 요청, v18 영역 표시, Ctrl+C 까지(상한 10시간).
# 저장: raw_rgb/<seq>.png(원본 RGB) · images/<seq>.jpg(v18 화면) · images/<seq>_depth.png(depth uint16 mm) · lane_conf/seq<seq>.npy(P float16)
#       · frames/detections/depth_stats/depth_boxes/v18_log.csv(+save_ms·png_ms·p_save_ms) · 실행메모.json · console.log · SHA256SUMS
# 필요 패치(T7 20261103_v18_노트북_실행준비): 3_combined(v18) + save_timing + p_save — 적용 여부를 시작 전에 확인한다.
# 사용: GO=시작 H=<높이 m> PITCH=<피치 도, 아래가 양수> [SCENE="..."] ./run_v18_continuous.sh      (GO 없으면 점검만 하고 끝)
set -u
trap 'echo; echo "=== Ctrl+C: can_demo 기록 마무리 중 — 창을 닫지 말고 끝 표시를 기다리세요"' INT
: "${H:?높이(m)}" "${PITCH:?피치(도, 아래 양수)}"; SCENE=${SCENE:-}
HERE=$(cd "$(dirname "$0")" && pwd); REPO=$(cd "$HERE/.." && pwd)
PY=${PY:-$HOME/venvs/camera_ai/bin/python}
BLOB=${BLOB:-$HOME/models/a_yolom_n_cam01_ft1_L0_lane_relu_only_672x384_openvino_2022.1_6shave.blob}
EXPECT_SHA=be90723bec4f80c43fcd6656a2ed6fc63118a03ca3c89e4b43b40e989cd13326
V18DIR=${V18DIR:-/media/hl-global-mobility-team2/T7/20261103_주행가능영역_v18_ReLU_실테스트용/python_port}
PT=${PT:-/media/hl-global-mobility-team2/T7/20261103_v18_노트북_실행준비}
IP=169.254.1.222; NIC=enp2s0
LABEL=rawoff_depth_debug_continuous_saveall_P_depthraw
OUT=${OUT:-$HOME/Desktop/$(date +%Y%m%d_%H%M)_relu_v18_$LABEL}
fail() { echo "중단: $1"; exit 1; }

SHA=$(sha256sum "$BLOB" | cut -d' ' -f1) || fail "blob 없음: $BLOB"
[ "$SHA" = "$EXPECT_SHA" ] || fail "blob sha256 불일치: $SHA"
[ -f "$V18DIR/region_v18.py" ] || ls "$V18DIR"/*/region_v18.py >/dev/null 2>&1 || fail "v18 python_port 없음(T7 연결 확인): $V18DIR"
cd "$REPO" || fail "저장소 없음"
for p in "$PT/save_timing.patch" "$PT/p_save_DRAFT.patch"; do
  git apply --check -R "$p" 2>/dev/null || fail "패치가 적용돼 있지 않음: $p"
done
ping -c 2 -W 1 $IP >/dev/null || fail "카메라 ping 실패 ($IP): 호스트 쪽(프로필 가로채기·대기시간)부터 확인"
# 파이썬 인터프리터로 시작한 프로세스만 본다 (셸 래퍼의 명령 문자열에 이름이 들어 있어도 잡히지 않게 맨 앞을 고정)
pgrep -f "^[^ ]*python[^ ]* [^ ]*(can_demo|depth_record)\.py" >/dev/null && fail "다른 카메라 프로그램이 실행 중: $(pgrep -af '^[^ ]*python[^ ]* [^ ]*(can_demo|depth_record)\.py' | cut -c1-100)"
[ -e "$OUT" ] && fail "이미 있음(덮어쓰지 않음): $OUT"

# 화면 번호는 로그인마다 바뀐다 (:0, :1 ...): 붙을 수 있는 X 소켓을 고른다
if [ -z "${DISPLAY:-}" ] || [ ! -S "/tmp/.X11-unix/X${DISPLAY#:}" ]; then
  X=$(ls /tmp/.X11-unix 2>/dev/null | head -1); [ -n "$X" ] && export DISPLAY=":${X#X}"
fi
[ -z "${XAUTHORITY:-}" ] && [ -f "/run/user/$(id -u)/gdm/Xauthority" ] && export XAUTHORITY="/run/user/$(id -u)/gdm/Xauthority"

CMD=("$PY" can_demo.py --model a_yolom_n --archive "$BLOB" --ip $IP --fps 5 --duration 36000 --mode debug
     --raw off --video on --log-files all --save-every 0 --depth-check on
     --v18-region on --v18-dir "$V18DIR" --cam-height-m "$H" --cam-pitch-deg "$PITCH"
     --nic $NIC --interface virtual --channel r672 --out-dir "$OUT")
if [ "${GO:-}" != "시작" ]; then
  echo "[점검 통과, 실행은 안 함] DISPLAY=${DISPLAY:-없음}"; echo "출력: $OUT"; printf ' %q' "${CMD[@]}"; echo; echo "실행하려면 GO=시작"; exit 0
fi

mkdir -p "$OUT"
OUT="$OUT" SHA="$SHA" IP=$IP NIC=$NIC H="$H" PITCH="$PITCH" SCENE="$SCENE" REPO="$REPO" BLOB="$BLOB" "$PY" - "${CMD[@]}" <<'E'
import json, os, subprocess, sys, datetime
g = lambda *c: subprocess.run(c, capture_output=True, text=True, cwd=os.environ["REPO"]).stdout.strip()
v = {}
for m in ("depthai", "cv2", "numpy", "PIL"):
    try: v[m] = __import__(m).__version__
    except Exception as e: v[m] = f"없음 ({e.__class__.__name__})"
memo = dict(start_time=datetime.datetime.now().astimezone().isoformat(timespec="seconds"), command=" ".join(sys.argv[1:]),
            repo_head=g("git", "rev-parse", "HEAD"), repo_dirty=g("git", "status", "-s", "--untracked-files=no").splitlines(),
            patches=["3_combined_HEAD_to_current.patch (v18, 적용돼 있음)", "save_timing.patch", "p_save_DRAFT.patch"],
            blob=os.path.basename(os.environ["BLOB"]), blob_path=os.environ["BLOB"], blob_sha256=os.environ["SHA"],
            camera_ip=os.environ["IP"], nic=os.environ["NIC"], versions=v, python=sys.version.split()[0], host=os.uname().nodename,
            cam_height_m=float(os.environ["H"]), cam_pitch_deg=float(os.environ["PITCH"]), pitch_sign="아래를 향하면 양수",
            scene=os.environ["SCENE"], intrinsics="실행 후 채움")
open(os.path.join(os.environ["OUT"], "실행메모.json"), "w", encoding="utf-8").write(json.dumps(memo, indent=1, ensure_ascii=False))
E

cd "$REPO/can_canoe" || fail "저장소 없음"
echo "=== 실행: $OUT"; echo "=== 중간에 끝내려면 이 창에서 Ctrl+C 한 번 (끝 표시가 나올 때까지 창을 닫지 마세요)"
"${CMD[@]}" 2>&1 | tee -i "$OUT/console.log"
RC=${PIPESTATUS[0]}

OUT="$OUT" "$PY" - <<'E'
import json, os, re, glob
out = os.environ["OUT"]; p = os.path.join(out, "실행메모.json"); memo = json.load(open(p, encoding="utf-8"))
hit = None
for f in [os.path.join(out, "console.log"), *glob.glob(os.path.join(out, "*.json")), *glob.glob(os.path.join(out, "summary.csv"))]:
    m = re.search(r"fx=([\d.]+) fy=([\d.]+) cx=([\d.]+) cy=([\d.]+) \(([^)]*)\)", open(f, encoding="utf-8", errors="ignore").read())
    if m: hit = dict(fx=float(m[1]), fy=float(m[2]), cx=float(m[3]), cy=float(m[4]), source=m[5], found_in=os.path.basename(f)); break
memo["intrinsics"] = hit or "미기록 (v18 패치가 fx 등을 출력하지 않음)"
open(p, "w", encoding="utf-8").write(json.dumps(memo, indent=1, ensure_ascii=False))
print("내부 파라미터:", memo["intrinsics"])
E
(cd "$OUT" && find . -type f ! -name SHA256SUMS -print0 | sort -z | xargs -0 sha256sum > SHA256SUMS)
sync
echo; echo "=== 끝: $OUT  (파일 $(wc -l < "$OUT/SHA256SUMS")개, SHA256SUMS·sync 완료, can_demo 종료코드 $RC)"
