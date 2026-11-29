#!/usr/bin/env bash
# 실차 주행 테스트: OAK 카메라 → 칩 → 차선 노드 → 후처리 → 0x320 (can0)  — run_live.sh 를 실차 설정으로 부름
#   GPS 더미 켬(GPS=1, 사용자 결정 2026-11-29: 카메라 비활성 시 GPS 쪽 속도 0 = 정지 명령) · 기록은 시작할 때 '디버깅 모드' 질문으로 정함(y = 화면 녹화·candump 버스 전체·노드 출력 전부) · 시간 제한 없음(q/ESC 로 끝)
# 사용 (데스크톱 터미널에서):  GO=시작 bash ~/car_setup/drive_start.sh
#   GO=시작 없으면 점검만 하고 칩·CAN 은 열지 않음.
WS=~/Desktop/matlab_result/ayolom_postprocess/9_ROS2_Humble_post_node_20261126/ros2_ws
ok=1; chk() { if eval "$2" >/dev/null 2>&1; then echo "  OK  $1"; else echo "  !!  $1"; ok=0; fi; }
echo "== 주행 전 점검"
chk "can0 켜짐 (안 켜졌으면: sudo bash ~/car_setup/can0_up.sh)" "ip link show can0 | grep -q 'state UP'"
chk "can0 ERROR-ACTIVE" "ip -details link show can0 | grep -q 'state ERROR-ACTIVE'"
chk "OAK 169.254.1.222 응답" "ping -c 1 -W 1 169.254.1.222"
chk "OAK 칩을 잡은 다른 프로그램 없음" "! pgrep -af '^[^ ]*python[^ ]* .*(oak_viewer|chip_replay|depthai_viewer|lane_c(hip|am|am_direct)_node|can_demo|lane_raw_record|depth_record)'"
chk "노드 빌드 있음" "test -x $WS/install/lane_post_nodes/lib/lane_post_nodes/lane_post_node"
if [ -z "$DISPLAY" ]; then export DISPLAY=:0; X=$(ls /run/user/$(id -u)/.mutter-Xwaylandauth.* 2>/dev/null | head -1); [ -n "$X" ] && export XAUTHORITY="$X"; fi
chk "화면 $DISPLAY" "test -S /tmp/.X11-unix/X${DISPLAY#:}"
[ "$ok" = 1 ] || { echo "점검 실패 → 위 !! 항목 해결 후 다시"; exit 1; }
[ "$GO" = "시작" ] || { echo "점검 통과. 주행 시작은:  GO=시작 bash $0"; exit 0; }
echo "== 시작: 0x320 입력 = 실시간 카메라 · 유효길이 7 m · GPS 0x321 = live_params.sh GPS_MODE (halla = 한라 GPS 추종 · dummy = 더미) · 조향 배율·최대속도·화면 주시·축거·카메라 높이·피치·GPS 헤딩 지연 보정(HEADING_COMP·GPS_PORT)은 ~/car_setup/live_params.sh (실행 중 stop → 파일 고침 → start)"
GPS=1 REC="${REC:-1}" ALLBUS="${ALLBUS:-1}" exec bash "$WS/run_live.sh"
