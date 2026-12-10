#!/bin/bash
# ROS 노드와 같은 생성 C++(ros2_ws_src/lane_nodes/gen)로 ros_cmp_std · ros_cmp_cand 를 빌드 (show_results('err') 가 자동으로 부름)
set -e
here="$(cd "$(dirname "$0")" && pwd)"; G="$here/../../../ros2_ws_src/lane_nodes/gen"; out="${1:-$here/bin}"; mkdir -p "$out"
CXX="${CXX:-c++}"; F="-O2 -std=c++17 -w -ffp-contract=off"   # ROS CMakeLists 와 같게 (FMA 끔)
$CXX $F -DMODE_STD  -I"$G/std" -I"$G/common"  "$here/ros_cmp.cpp" "$G"/std/*.cpp  -o "$out/ros_cmp_std"
$CXX $F -DMODE_CAND -I"$G/cand" -I"$G/common" "$here/ros_cmp.cpp" "$G"/cand/*.cpp -o "$out/ros_cmp_cand"
echo "빌드 완료: $out"
