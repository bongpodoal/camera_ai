# lane_ros2_can — 차선 후처리 ROS2 노드 · 0x320 CAN 송신 · 실차 실행 스크립트

카메라 PC(산업용 PC, Ubuntu 22.04 + ROS2 Humble)에서 실차 시험에 쓰는 코드의 **사본**이다 (2026-11-29).
실제로 실행하는 원본 위치는 아래이며, 스크립트 안의 경로도 그 위치 기준이다.

| 이 폴더 | 카메라 PC 원본 위치 |
|---|---|
| `ros2_ws/src`, `ros2_ws/pkg_scripts`, `ros2_ws/run_*.sh` | `~/Desktop/matlab_result/ayolom_postprocess/9_ROS2_Humble_post_node_20261126/ros2_ws/` |
| `car_setup/*.sh` | `~/car_setup/` |
| `bench/dummy_gps_activegood_can0.py` | `~/Desktop/matlab_result/ayolom_postprocess/9_ROS2_Humble_post_node_20261126/bench/` |
| `ayolom_python/chip_replay.py` | `~/Desktop/ayolom_result/python/` |
| `halla_ws/` (고친 파일만 + patch) | `~/halla_ws/` (한라 GPS 공유본) |

빠진 것: 기록(`out/`, 12 GB), `build/`·`install/`·`log/`, 기준 결과(`ref_*`), 모델 블롭(.blob, 비공개).

## 흐름

```
OAK 카메라(5 fps) → 호스트 → 칩 A-YOLOM 차선 확률맵 (lane_cam_node)
  → lane_cand_node (BEV·RANSAC 후보) → lane_state_node (좌우 차선) → lane_post_node (status·경로)
  → lane_can_tx_node (0x320, can0, 20 Hz, GPS 헤딩 지연 보정 선택)  · 실시간 화면 lane_live_viewer
GPS_MODE=halla: ~/halla_ws 한라 GPS·RTK FUSED 경로 추종 → aurix_bridge tx_channels=waypoint 로 0x321 만 + RViz(목적지 클릭·목적지까지 경로)
```

## 실행 (카메라 PC)

```
sudo bash ~/car_setup/can0_up.sh            # 재부팅마다 (Kvaser Leaf v3)
GO=시작 bash ~/car_setup/drive_start.sh      # 점검 → 질문 2개 → 실행
```

- 질문 ① `디버깅 모드로 실행하시겠습니까? [y/n]`: y = 화면 영상·카메라 jpg·chip.csv·candump·cand/state/post/can_tx/rx_320 전부 기록, n = 기록 안 함.
- 질문 ② `실행하시겠습니까? [y/N]`: y 면 0x320 송신 시작 (차가 움직일 수 있음).
- 실행 중 터미널 명령: `stop` (카메라는 켠 채 발행·기록 멈춤 → 0x320 Request 0) · `start` (파라미터 다시 읽고 이어감) · `quit`.

## 파라미터 — `car_setup/live_params.sh`

`stop` → 파일 저장 → `start` 로 빌드·카메라 재시작 없이 바뀐다.

| 값 | 기본 | 뜻 |
|---|---|---|
| `COEF_SCALE` | 1.0 | 조향 배율 (C0~C3 에 곱함) |
| `MAX_SPEED` | 200 | 최대속도 km/h×100 |
| `LOOKAHEAD` | 3.5 | 화면 주시거리 m (표시용) |
| `WHEELBASE` | 0.44 | 화면 δ 계산용 축거 m |
| `CAM_HEIGHT` | 1.1 | 카메라 높이 m (차선 BEV 계산·화면) |
| `CAM_PITCH` | 2.4 | 카메라 피치 deg |
| `HEADING_COMP` | 1 | GPS 헤딩 지연 보정 (구간 시작 때 `/gps1/fix` 유효 확인 후 켬, `gps_fix_check.py`) |
| `GPS_MODE` | halla | halla = 한라 GPS(0x321 만 송신, RViz 같이 뜸) · dummy = 예전 GPS 더미 · off |

차량 실제 제원(AURIX 축거 0.44 m, 조향 ±27°, 곡률 한계 1.2 1/m 등)은 AURIX 펌웨어 `VehicleManager.h` 값이라 여기서 바뀌지 않는다.

## 주의

- NTRIP 계정은 카메라 PC `~/car_setup/ntrip.env`(권한 600, 저장소 제외)에서 읽는다. 비어 있으면 시작 때 묻는다.
- 화면(lane_live_viewer) 왼쪽 위: AURIX 0x131 로 지금 제어권을 쥔 기능(카메라/GPS/회피/주차)·VM 상태·소유자 표시.
- `GPS_MODE=halla` 는 `~/halla_ws`(한라 GPS 공유본을 이 PC에서 수정·빌드: aurix_bridge `tx_channels`, RViz 목적지 경로 표시)가 있어야 한다. 위성지도는 `~/FMA_ws` 의 rviz_satellite 를 쓴다.

- `ros2_ws/src/lane_nodes/gen/cand/lane_cand.cpp` 는 MATLAB Coder 생성 코드에 카메라 높이·피치 파라미터(`lane_cand_set_camera`)를 손으로 추가했다. 높이 1.2 m 는 MATLAB 원본(0.98 m)과 달라서 MIL 기준과 비트 일치하지 않는다.
- 카메라 내부 파라미터(fx 516.95 등)는 이전 카메라 본체 값이다. 지금 본체(194430107143387E00)는 fx 512.17.
- 아직 실카메라로 확인하지 않은 것: stop/start 멈춤, stop 중 녹화 멈춤, 카메라 프레임 즉시 투입(`trigger=camera`) 방식의 지연.
