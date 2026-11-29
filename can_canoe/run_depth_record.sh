#!/usr/bin/env bash
# 깊이 포함 표준 영상 기록 (신경망 없음, RGB 672x384 + 16비트 깊이 mm + frames.csv). 디버깅 창이 뜨고, 창에서 q 를 누르면(또는 Ctrl+C) 기록이 끝난다.
# 사용자가 "시작" 이라고 한 뒤에만 GO=시작 을 붙여 실행한다. GO 가 없으면 실행될 명령만 출력하고 끝낸다.
#   예) GO=시작 ./run_depth_record.sh            (출력: ~/Desktop/depth_std_<날짜_시각>/)
set -u
cd "$(dirname "$0")"
PY=${PY:-$HOME/venvs/camera_ai/bin/python}
IP=${IP:-169.254.1.222}
FPS=${FPS:-5}
SIZE=${SIZE:-672x384}
CMD=("$PY" depth_record.py --ip "$IP" --fps "$FPS" --rgb-size "$SIZE" "$@")
if [ "${GO:-}" != "시작" ]; then
  echo "[준비만] 실행될 명령:"; printf ' %q' "${CMD[@]}"; echo; echo "실행하려면 GO=시작 을 붙인다."; exit 0
fi
exec "${CMD[@]}"
