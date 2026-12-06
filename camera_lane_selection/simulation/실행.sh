#!/usr/bin/env bash
# 차선 시뮬레이터 실행 — v6 (2026-12-03: state_node 출력까지만 검증 · 헤딩 입력 가정(--ego gpsyaw, GPS 헤딩 1 s 늦음, 폐루프에서만) · S자 시험 Y · C0 안정화 기본 끔)
# 옵션 예: bash 실행.sh --closed-loop --start 3400 --end 4600   (헤딩 없이 = --ego none · v5 는 python3 lane_sim_v5.py)
cd "$(dirname "$0")" && exec python3 lane_sim_v6.py "$@"
