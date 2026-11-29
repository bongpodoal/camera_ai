#!/usr/bin/env bash
# 672x384 레인 모델 raw 텐서 짧은 연속 기록 (기본 50프레임 ≈ 10초 @5fps). lane/<seq>.npy + rgb/<seq>.png + frames.csv + run_info.json + calibration.json + SHA256SUMS
# 사용자가 "시작" 이라고 한 뒤에만 GO=시작 을 붙여 실행한다. GO 가 없으면 실행될 명령만 출력하고 끝낸다.
#   예) GO=시작 ./run_lane_raw_record.sh                         (출력: ~/Desktop/lane_raw_<날짜_시각>_672x384/)
#       GO=시작 H=0.9 PITCH=0 ./run_lane_raw_record.sh --window   (높이·피치를 run_info 에 기록, 미리보기 창)
set -u
cd "$(dirname "$0")"
PY=${PY:-$HOME/venvs/camera_ai/bin/python}
IP=${IP:-169.254.1.222}
FPS=${FPS:-5}
FRAMES=${FRAMES:-50}
BLOB=${BLOB:-$HOME/models/a_yolom_n_cam01_ft1_L0_lane_relu_only_672x384_openvino_2022.1_6shave.blob}
OUT_ROOT=${OUT_ROOT:-$HOME/Desktop}
CMD=("$PY" lane_raw_record.py --ip "$IP" --fps "$FPS" --frames "$FRAMES" --blob "$BLOB" --out-root "$OUT_ROOT")
[ -n "${NN_THREADS:-}" ] && CMD+=(--nn-threads "$NN_THREADS")
[ -n "${H:-}" ] && CMD+=(--cam-height-m "$H")
[ -n "${PITCH:-}" ] && CMD+=(--cam-pitch-deg "$PITCH")
CMD+=("$@")
if [ "${GO:-}" != "시작" ]; then
  echo "[준비만] 실행될 명령:"; printf ' %q' "${CMD[@]}"; echo; echo "실행하려면 GO=시작 을 붙인다."; exit 0
fi
exec "${CMD[@]}"
