#!/bin/bash
# 이 PC 에서 시뮬레이터 실행 (2026-12-06 추가, 원래 시뮬레이터_실행.sh 는 그대로)
# 원래 실행기가 안 되던 이유: ① 기본 모드가 chip(12-02 칩 실차 기록) 인데 그 폴더가 이 PC 에 없음
#                           ② 시스템 python3 의 pandas 1.3.5 로는 pkl 을 못 읽음 (pandas 2.x 필요)
# 그래서: 묶음의 .venv(pandas 2.x · onnxruntime) 로, 기본 모드 pc(PC 추론) 로 돌림
# 사용: ./시뮬레이터_실행_이PC.sh            → pc 모드, 3357 프레임부터
#       ./시뮬레이터_실행_이PC.sh pc 2502    → 2502 프레임부터
#       ./시뮬레이터_실행_이PC.sh scen:B28   → RGB 시나리오
W="$(cd "$(dirname "$(readlink -f "$0")")" && pwd)"
V="$(dirname "$W")/.venv"
[ -x "$V/bin/python3" ] || { echo "파이썬 환경이 없음: $V"; exit 1; }
MODE="${1:-pc}"
CHIP=/home/kwakjunyoung/Desktop/실차_표준데이터전체_SHAVE6_T2_NCE1_20261202
if [ "$MODE" = chip ] && [ ! -d "$CHIP" ]; then
  echo "chip 모드는 칩 실차 기록 폴더가 있어야 함: $CHIP  (이 PC 에 없음) → pc 모드로 실행"; MODE=pc
fi
export PATH="$V/bin:$PATH"
exec "$W/시뮬레이터_실행.sh" "$MODE" "${2:-3357}"
