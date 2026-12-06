#!/usr/bin/env bash
# ROS2 작업공간의 생성 코드(gen/cand, gen/std, gen/post)를 그대로 공유 라이브러리로 빌드 (원본은 건드리지 않음)
set -e; cd "$(dirname "$0")"
G=${GEN_ROOT:-$HOME/Desktop/ayolom_postprocess/9_ROS2_Humble_post_node_20261126/ros2_ws/src}
F="-O2 -fPIC -shared -ffp-contract=off -fvisibility=hidden -Wl,-Bsymbolic"
g++ $F -I$G/lane_nodes/gen/std -I$G/lane_nodes/gen/common std_wrap.cpp $G/lane_nodes/gen/std/*.cpp -o libstd.so
g++ $F -I$G/lane_post_nodes/gen/post -I$G/lane_post_nodes/gen/common post_wrap.cpp $G/lane_post_nodes/gen/post/*.cpp -o libpost.so
g++ $F -I$G/lane_nodes/gen/cand -I$G/lane_nodes/gen/common cand_wrap.cpp $G/lane_nodes/gen/cand/*.cpp -o libcand.so
echo "빌드 완료: $(pwd)/libstd.so libpost.so libcand.so"
