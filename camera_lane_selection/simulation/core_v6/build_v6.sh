#!/usr/bin/env bash
# 시뮬레이터 v6 용 스테이트머신: 저장소 gen/std(2026-12-08) 그대로 + 번호 검사 자리(idcheck_off.cpp, 항상 끔)
# (11-26 생성 코드에 번호 검사를 넣은 예전 복사본 core_v6/std/ 는 12-08 반영 때 삭제 — git 기록에 있음)
set -e; cd "$(dirname "$0")"
G=${GEN_ROOT:-$(cd ../../../real_car_workspaces/ros2_ws/src && pwd)}
F="-O2 -fPIC -shared -ffp-contract=off -fvisibility=hidden -std=c++14"
if [ "$(uname)" = Darwin ]; then CXX=${CXX:-clang++}; else CXX=${CXX:-g++}; F="$F -Wl,-Bsymbolic"; fi
$CXX $F -I$G/lane_nodes/gen/std -I$G/lane_nodes/gen/common ../core/std_wrap.cpp idcheck_off.cpp $G/lane_nodes/gen/std/*.cpp -o libstd_v6.so
echo "빌드 완료: $(pwd)/libstd_v6.so"
