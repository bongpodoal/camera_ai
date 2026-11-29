# 실차 파라미터 — run_live.sh(drive_start.sh) 가 처음 시작할 때와 터미널에서 'start' 할 때마다 다시 읽음.
# 고치는 법: 터미널에 stop 엔터 → 이 파일 숫자만 고쳐 저장 → start 엔터. 빌드·카메라 재시작 불필요.
# 차량 실제 제원(AURIX 축거·조향각·최대속도 한계 등)은 펌웨어 VehicleManager.h 값이라 여기서 못 바꿈.
COEF_SCALE=1.0   # 조향 배율: C0~C3 에 곱함 (1.0 = 원래 값)
MAX_SPEED=200    # 최대속도 km/h×100 (200 = 2 km/h, 300 = 3 km/h), 정수
LOOKAHEAD=2.5    # 화면 주시거리 m (화면·δ 표시용만, AURIX 실제 주시는 펌웨어 값)
WHEELBASE=0.44   # 축거 m (화면 조향 ref δ 계산용만, AURIX 실제 축거는 펌웨어 VehicleManager.h 0.44)
CAM_HEIGHT=1.2   # 카메라 높이 m (지면→렌즈). 차선 계산(BEV)과 화면에 둘 다 적용
CAM_PITCH=2.4    # 카메라 피치 deg (아래로 숙인 각, +). 차선 계산과 화면에 둘 다 적용
