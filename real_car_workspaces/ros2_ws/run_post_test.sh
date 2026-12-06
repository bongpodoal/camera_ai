#!/usr/bin/env bash
# lane_post_node(나의 후처리, MATLAB Coder 생성 C++)를 ROS2 Humble 에서 띄우고, 저장된 T7 출력을 /lane/state 로 재생해 /lane/post 를 기록한다.
# 사용(ros2_ws 폴더에서):  OUT=out/post_full bash run_post_test.sh
#   START·END   재생할 프레임 번호 범위 (기본 2502 ~ 7007 = 전 프레임)
#   CSV         재생할 T7 출력 (기본 8_T7후처리완료_MinRun1_20261126/결과/t7_post_all.csv)
#   DT_STAMP    true 면 노드 dt_from_stamp:=true (재생 도구에 --dt-stamp 도 함께 줄 것)
#   TIMEOUT     노드 ego_timeout_s (재생 도구 --timeout 과 같게)
#   EXTRA       재생 도구에 넘길 추가 옵션 (예: "--speed 2.0 --yaw0 0 --yaw-step 0.01 --ego-until 150")
set -e
WS="$(cd "$(dirname "$0")" && pwd)"
START="${START:-2502}"; END="${END:-7007}"; OUT="${OUT:-$WS/out/post_test}"; DT_STAMP="${DT_STAMP:-false}"; TIMEOUT="${TIMEOUT:-1.0}"; EXTRA="${EXTRA:-}"
CSV="${CSV:-$WS/../../8_T7후처리완료_MinRun1_20261126/결과/t7_post_all.csv}"
export ROS_DOMAIN_ID="${ROS_DOMAIN_ID:-81}"; export ROS_LOCALHOST_ONLY=1        # 다른 ROS2 시스템과 섞이지 않게 (Humble: ROS_LOCALHOST_ONLY 사용 가능)
source /opt/ros/humble/setup.bash; source "$WS/install/setup.bash"
mkdir -p "$OUT"; OUT="$(cd "$OUT" && pwd)"; rm -f "$OUT"/*.csv "$OUT"/*.log
stop_nodes() { pkill -f "lib/lane_post_nodes/lane_post_""node" 2>/dev/null || true; }     # ros2 run 래퍼가 아니라 실행 파일 경로로 정리
stop_nodes; sleep 1; trap 'stop_nodes' EXIT
ros2 run lane_post_nodes lane_post_node --ros-args -p dt_from_stamp:=$DT_STAMP -p ego_timeout_s:=$TIMEOUT > "$OUT/post_node.log" 2>&1 &
sleep 2
python3 "$WS/src/lane_post_nodes/tools/replay_and_record_post.py" --csv "$CSV" --out "$OUT" --start "$START" --end "$END" --timeout "$TIMEOUT" $EXTRA 2>&1 | tee "$OUT/replay.log"
echo REPLAY_DONE
