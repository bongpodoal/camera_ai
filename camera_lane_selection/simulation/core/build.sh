#!/usr/bin/env bash
# 시뮬레이터용 C++ 라이브러리 3개 빌드 (ROS2 노드와 같은 MATLAB Coder 생성 코드를 그대로 씀)
#   기본 소스: 저장소 real_car_workspaces/ros2_ws/src (2026-12-08 생성 코드) · 다른 곳을 쓰려면 GEN_ROOT=<.../ros2_ws/src>
#   macOS(clang) / Linux(g++) 둘 다 됨
set -e; cd "$(dirname "$0")"
G=${GEN_ROOT:-$(cd ../../../real_car_workspaces/ros2_ws/src && pwd)}
F="-O2 -fPIC -shared -ffp-contract=off -fvisibility=hidden -std=c++14"
S=""; [ "$(uname -m)" = arm64 ] && S="-Isse_shim"   # 애플 실리콘: post 의 SSE2 → sse_shim/emmintrin.h
if [ "$(uname)" = Darwin ]; then CXX=${CXX:-clang++}; else CXX=${CXX:-g++}; F="$F -Wl,-Bsymbolic"; fi
$CXX $F -I$G/lane_nodes/gen/std  -I$G/lane_nodes/gen/common      std_wrap.cpp  $G/lane_nodes/gen/std/*.cpp       -o libstd.so
$CXX $F $S -I$G/lane_post_nodes/gen/post -I$G/lane_post_nodes/gen/common post_wrap.cpp $G/lane_post_nodes/gen/post/*.cpp -o libpost.so
$CXX $F -I$G/lane_nodes/gen/cand -I$G/lane_nodes/gen/common      cand_wrap.cpp $G/lane_nodes/gen/cand/*.cpp      -o libcand.so
echo "빌드 완료 ($G): libstd.so libpost.so libcand.so"
