#!/bin/bash
# 2026-12-03 ver01: 실차 패키지(ros2_ws/src) 최신 소스로 시뮬레이션용 라이브러리 빌드. 래퍼(*_c.cpp)는 lib/ 것 그대로.
set -e; cd "$(dirname "$0")"; W=/home/hl-global-mobility-team2/Desktop/matlab_result/ayolom_postprocess/9_ROS2_Humble_post_node_20261126/ros2_ws/src; L=../lib
g++ -O2 -shared -fPIC -I$W/lane_nodes/gen/cand -I$W/lane_nodes/gen/common $L/cand_c.cpp $W/lane_nodes/gen/cand/*.cpp -o libcand.so
g++ -O2 -shared -fPIC -I$W/lane_nodes/gen/std -I$W/lane_nodes/gen/common $L/std_c.cpp $W/lane_nodes/gen/std/*.cpp -o libstd.so
g++ -O2 -shared -fPIC -I$W/lane_post_nodes/gen/post -I$W/lane_post_nodes/gen/common $L/post_c.cpp $W/lane_post_nodes/gen/post/*.cpp -o libpost.so
g++ -O2 -shared -fPIC -I$W/lane_post_nodes/src $L/postcorr_c.cpp -o libpostcorr.so
md5sum $W/lane_nodes/gen/cand/lane_cand.cpp $W/lane_nodes/gen/std/lane_std_core.cpp $W/lane_post_nodes/gen/post/lane_post_entry.cpp $W/lane_post_nodes/src/lane_postcorr.hpp > 소스_md5.txt
echo 빌드 끝
