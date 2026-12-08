# 실차 파라미터 — run_live.sh(drive_start.sh) 가 처음 시작할 때와 터미널에서 'start' 할 때마다 다시 읽음.
# 고치는 법: 터미널에 stop 엔터 → 이 파일 숫자만 고쳐 저장 → start 엔터. 빌드·카메라 재시작 불필요.
# 차량 실제 제원(AURIX 축거·조향각·최대속도 한계 등)은 펌웨어 VehicleManager.h 값이라 여기서 못 바꿈.
COEF_SCALE=1.0   # 조향 배율: C0~C3 에 곱함 (1.0 = 원래 값)
MAX_SPEED=200    # 최대속도 km/h×100 (200 = 2 km/h, 300 = 3 km/h), 정수
LOOKAHEAD=3.5    # 화면 주시거리 m (화면·δ 표시용만, AURIX 실제 주시는 펌웨어 값)
WHEELBASE=0.44   # 축거 m (화면 조향 ref δ 계산용만, AURIX 실제 축거는 펌웨어 VehicleManager.h 0.44)
CAM_HEIGHT=1.1   # 카메라 높이 m (지면→렌즈). 차선 계산(BEV)과 화면에 둘 다 적용
CAM_PITCH=0.6    # (2026-12-08 2.4 → 0.6, 표준영상 분석) 카메라 피치 deg (아래로 숙인 각, +). 차선 계산과 화면에 둘 다 적용
HEADING_COMP=1   # GPS 헤딩 지연 보정 (1 켬 / 0 끔): 카메라 장 → 0x320 송신 사이 차가 돈 각·간 거리만큼 C0~C3 를 옮김. GPS 헤딩이 없으면 원래 계수
SEND_ON_NEW=1    # 2026-12-02 0x320 즉시 송신 (1 = 새 차선 결과가 오면 50 ms 주기를 기다리지 않고 바로 송신, 최소 간격 10 ms · 0 = 예전처럼 50 ms 주기만). stop → 고침 → start 로 바뀜
EGO_GPS=0        # 2026-12-03 상태기(lane_state_node)에 GPS 헤딩·AURIX 속도 넣기 (1 켬 / 0 끔): lane_ego_node 가 /navpvt(한라 F9P) 또는 /heading/gps_only_pose → /ego/yaw, /aurix/feedback/speed_kph → /ego/speed. 직전 차선 예측이 차가 돈 만큼 같이 돌아 좌우 선택이 헤딩을 따라감. stop → 고침 → start 로 바뀜
POSTCORR=1       # 2026-12-02 상태기 출력 후보정(12-03 후처리 노드 입구로 옮김) (1 = 직선/곡선 판정 + 직선 구간 C0 안정화 0.3 m·3 프레임 · 0 = 예전과 같음). stop → 고침 → start 로 바뀜
GPS_PORT=/dev/ttyACM0   # GPS 수신기 USB 포트 (처음 시작할 때만 읽음, start 로는 안 바뀜)
GPS_BAUD=115200
# 2026-11-29 GPS 0x321 출처 (처음 시작할 때만 읽음): halla = 한라 GPS·RTK FUSED 경로 추종(~/halla_ws, 0x321 만 송신, RViz 목적지 찍어야 활성) · dummy = 예전 GPS 더미 · off = 0x321 안 보냄
GPS_MODE=halla
HALLA_GPS_DEV=    # 비우면 launch 기본값 (/dev/serial/by-id/usb-u-blox_AG_-_www.u-blox.com_u-blox_GNSS_receiver-if00)
HALLA_RTCM_DEV=   # 비우면 launch 기본값 (F9P UART1 RTCM 포트)
