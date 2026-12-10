#!/usr/bin/env bash
# 최신화: 2026-12-09 00:21 — 시뮬레이터 v7 (state_node 도로 주행 · 실차 설정 · 맥북 실행)
# 차선 시뮬레이터 실행 — v7 (위에서 내려오는 state_node 도로 위를 차가 주행 · 실차와 같은 설정: 폐루프·post→0x320·후보정·즉시 송신·GPS 헤딩 보정 · 2026-12-08 생성 코드 = ROS2 실차 노드와 같은 cand·std·post)
# 처음 한 번: 아래가 C++ 라이브러리 빌드 + 파이썬 환경(~/venvs/lane_sim) 을 자동으로 만든다
# 옵션 예: bash 실행.sh --closed-loop --start 3400 --end 4600   ·  화면 없이 CSV 만: --headless
set -e; cd "$(dirname "$0")"
[ -f core/libcand.so ] && [ -f core/libpost.so ] || bash core/build.sh
[ -f core_v6/libstd_v6.so ] || bash core_v6/build_v6.sh
PY=${LANE_SIM_PY:-$HOME/venvs/lane_sim/bin/python}
if [ ! -x "$PY" ]; then
  B=$(command -v python3.12 || command -v python3); "$B" -m venv "$HOME/venvs/lane_sim"
  "$HOME/venvs/lane_sim/bin/pip" install -q numpy pandas opencv-python-headless pygame
fi
exec "$PY" lane_sim_v7.py "$@"
