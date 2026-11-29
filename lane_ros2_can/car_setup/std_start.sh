#!/usr/bin/env bash
# 실차 주행 테스트 (표준데이터 영상 입력): ~/Desktop/표준데이터_rgb_5fps.mp4 프레임 2500~7149(4650장)를 칩에 5 fps 로 → 칩 → 차선 노드 → 후처리 → 0x320 (can0)  — ~/car_setup/run_std_live.sh(run_rgb_live.sh 사본, RGB 폴더만 바꿈)를 부름
#   GPS 더미 켬(GPS=1, 사용자 결정 2026-11-29: 카메라 비활성 시 GPS 쪽 속도 0 = 정지 명령) · 화면 녹화 켬(REC=1) · candump 버스 전체(ALLBUS=1) · 기본 한 번(LOOP=0, 약 15.5분; LOOP=1 이면 반복) · q/ESC 로 언제든 끝
# 사용 (데스크톱 터미널에서):  GO=시작 bash ~/car_setup/std_start.sh
#   GO=시작 없으면 점검만 하고 칩·CAN 은 열지 않음.
WS=~/Desktop/matlab_result/ayolom_postprocess/9_ROS2_Humble_post_node_20261126/ros2_ws
ok=1; chk() { if eval "$2" >/dev/null 2>&1; then echo "  OK  $1"; else echo "  !!  $1"; ok=0; fi; }
echo "== 주행 전 점검"
chk "can0 켜짐 (안 켜졌으면: sudo bash ~/car_setup/can0_up.sh)" "ip link show can0 | grep -q 'state UP'"
chk "can0 ERROR-ACTIVE" "ip -details link show can0 | grep -q 'state ERROR-ACTIVE'"
chk "OAK 169.254.1.222 응답" "ping -c 1 -W 1 169.254.1.222"
chk "OAK 칩을 잡은 다른 프로그램 없음" "! pgrep -af '^[^ ]*python[^ ]* .*(oak_viewer|chip_replay|depthai_viewer|lane_c(hip|am)_node|can_demo|lane_raw_record|depth_record)'"
chk "표준데이터 프레임 7149장" "[ \$(ls ~/Desktop/표준데이터_rgb_5fps_frames | grep -c png) = 7149 ]"
chk "노드 빌드 있음" "test -x $WS/install/lane_post_nodes/lib/lane_post_nodes/lane_post_node"
if [ -z "$DISPLAY" ]; then export DISPLAY=:0; X=$(ls /run/user/$(id -u)/.mutter-Xwaylandauth.* 2>/dev/null | head -1); [ -n "$X" ] && export XAUTHORITY="$X"; fi
chk "화면 $DISPLAY" "test -S /tmp/.X11-unix/X${DISPLAY#:}"
[ "$ok" = 1 ] || { echo "점검 실패 → 위 !! 항목 해결 후 다시"; exit 1; }
[ "$GO" = "시작" ] || { echo "점검 통과. 주행 시작은:  GO=시작 bash $0"; exit 0; }
echo "== 시작: 0x320 C0~C3 x${COEF_SCALE:-1.0}(조향 약 x${COEF_SCALE:-1.0}, 가드 한계로 자름) · 최대속도 2 km/h (MAX_SPEED=${MAX_SPEED:-200}, km/h×100) · 유효길이 7 m · GPS 더미 0x321 켬(직선 구간 · 속도 0)"
GPS=1 REC="${REC:-1}" ALLBUS="${ALLBUS:-1}" LOOP="${LOOP:-0}" HZ=5 exec bash ~/car_setup/run_std_live.sh
