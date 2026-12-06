#!/usr/bin/env bash
# 시뮬레이터 v6 용 스테이트머신: ROS2 작업공간 gen/std 복사본(core_v6/std)에 '차선 번호 바뀜 검사'만 넣어 빌드 (원본은 건드리지 않음)
set -e; cd "$(dirname "$0")"
G=${GEN_ROOT:-$HOME/Desktop/ayolom_postprocess/9_ROS2_Humble_post_node_20261126/ros2_ws/src}
F="-O2 -fPIC -shared -ffp-contract=off -fvisibility=hidden -Wl,-Bsymbolic"
g++ $F -Istd -I$G/lane_nodes/gen/common ../core/std_wrap.cpp std/*.cpp -o libstd_v6.so
echo "빌드 완료: $(pwd)/libstd_v6.so"
