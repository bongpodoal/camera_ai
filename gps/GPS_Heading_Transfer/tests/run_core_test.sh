#!/usr/bin/env bash
set -eo pipefail
cd "$(dirname "$0")/.."
p=src/hfi_a9_gps_ros2_node
bin=$(mktemp)
trap 'rm -f "$bin"' EXIT
g++ -std=c++17 -I"$p/include/hfi_a9_gps_ros2_node" tests/test_gps_step.cpp "$p/src/"{hfi_gps_step,atan2,hypot,mod,rt_nonfinite,rtGetNaN,rtGetInf}.cpp -o "$bin"
"$bin"
