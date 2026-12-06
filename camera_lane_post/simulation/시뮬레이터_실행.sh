#!/bin/bash
# 차선 추종 시뮬레이터 실행. 사용: ./시뮬레이터_실행.sh [chip|pc|scen:B28] [시작 프레임]
#   후보정(상태기 출력 직선/곡선 판정·직선 C0 유지): POSTCORR=1(기본, 실차와 같음) · 0 = 끔. 값 바꾸기: PC_C1=0.07 PC_NMODE=5 PC_C0=0.3 PC_NHOLD=3
#   chip = 12-02 칩 추론 실차 기록(표준 데이터) · pc = PC 추론 기준 · scen:<ID> = RGB 시나리오(결과/20261202_2208_RGB시나리오_평가/RGB_시나리오_전체.csv 의 sid)
cd "$(dirname "$0")/simulator"
if [ -z "$DISPLAY" ]; then for d in 1 0; do [ -S /tmp/.X11-unix/X$d ] && export DISPLAY=:$d && break; done; fi
X=$(ls /run/user/$(id -u)/.mutter-Xwaylandauth.* 2>/dev/null | head -1); [ -n "$X" ] && [ -z "$XAUTHORITY" ] && export XAUTHORITY="$X"
PCA=(--postcorr "${POSTCORR:-1}"); [ -n "$PC_C1" ] && PCA+=(--pc_c1 "$PC_C1"); [ -n "$PC_NMODE" ] && PCA+=(--pc_nmode "$PC_NMODE"); [ -n "$PC_C0" ] && PCA+=(--pc_c0 "$PC_C0"); [ -n "$PC_NHOLD" ] && PCA+=(--pc_nhold "$PC_NHOLD")
python3 lane_sim.py --src "${1:-chip}" --start "${2:-3357}" "${PCA[@]}" 2> >(grep -v -E "Warning|from pandas" >&2)
