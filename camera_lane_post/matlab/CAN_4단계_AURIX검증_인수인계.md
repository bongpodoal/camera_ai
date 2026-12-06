# CAN FD 0x320 — 4단계(AURIX 수신 확인) 인수인계 문서

작성: 2026-11-27 · 원래 작업 PC(ASUS, Ubuntu 22.04, ROS2 Humble)의 Claude 세션 · 사용자는 한국어 사용 → **답·주석·문서는 한국어로**.
이 문서를 읽는 사람(또는 Claude)은 **다른 PC에서 4단계를 이어서** 한다. 1~3단계는 끝났다.
과정 기록은 같은 폴더의 `CAN_실장비검증_로그_20261127.md`(시각별 원문 기록)가 정본이다. 이어서 할 때도 **그 로그 끝에 계속 덧붙인다**.

---

## 1. 무엇을 만들었나 (한 줄)
차선 후처리 m파일 → MATLAB Coder C++ → ROS2 Humble 노드 `lane_post_node`(`/lane/state` → `/lane/post`) → CAN 송신 노드 `lane_can_tx_node`(`/lane/post` → **CAN FD 0x320, 32 Byte, 20 Hz**).

## 2. 지금까지 결과
| 단계 | 내용 | 결과 |
|---|---|---|
| 1 | CAN 송신 노드 작성 (`ros2_ws/src/lane_can_nodes`) | 완료 |
| 2 | 가상 CAN(vcan0) 검증: 4506프레임 재생 → 0x320 18073프레임 | MATLAB 기대 바이트와 전부 일치 |
| 3 | 실장비: 이 PC Kvaser Leaf v3(can0) → canpc Vector VN1630A | 18129프레임 보낸 그대로 도착 (SHA-256 일치, 빠짐 0) |
| **4** | **AURIX 수신 확인** | **진행 중 — AURIX 가 ACK 하지 않음 (아래 5절)** |

## 3. 확정된 바이트 규칙 (CAN ID 0x320, CAN FD Standard ID, 32 Byte, BRS, Little-endian)
| Byte | 데이터 | 형식 | 값 / 규칙 |
|---|---|---|---|
| 0 | 제어 헤더 | uint8 | Request 2 → 0xD9, 0 → 0x00 |
| 1 | Sequence | uint8 | 송신마다 +1 (0~255 반복) |
| 2 | Request Status | uint8 | `/lane/post` status 가 Good·Normal 이고 center_score > 0 → 2, 그 밖 0 |
| 3 | Application Context | uint8 | 0x00 |
| 4~19 | C0·C1·C2·C3 | float32 LE | 진행 경로 path → 없으면 중앙선 center (Request 2 일 때) → 그 밖 0 |
| 20~21 · 22~23 · 24~25 | Min Speed · Max Speed · Valid Length | uint16 LE | 0 · 3 · 7 (상수, 1 km/h·1 m 단위로 **가정**) |
| 26 | Confidence | uint8 | Request 2 면 center_score × 10, 아니면 0 |
| 27 · 28~30 | Trajectory Context · Reserved | — | 0 |
| 31 | CRC8 | uint8 | CRC-8/SAE-J1850 (다항식 0x1D, 초기 0xFF, 최종 xor 0xFF) over **[CAN ID LE `20 03`] + Byte 0~30** (우리가 정한 방식) |
- 송신 주기 50 ms(20 Hz). 후처리는 5 fps 라 같은 값을 4번씩 보내고 Sequence 만 오른다. `/lane/post` 가 0.5 s 넘게 안 오면 비활성 프레임.
- 예 (프레임 3028, Seq 0): `D9 00 02 00 E8 61 CB BD 5F 4A BB BC 2C 90 1E 3C A8 D6 C8 BA 00 00 03 00 07 00 64 00 00 00 00 5B` · 비활성(Seq 2): `00 02 00 00 … 00 00 03 00 07 00 00 00 00 00 00 06`
- MATLAB 기대값 함수: `can_0x320_pack.m`.

## 4. 장비·설정
| | 송신 (Linux PC) | 모니터 (canpc) | 대상 |
|---|---|---|---|
| 장치 | Kvaser Leaf v3 (USB 0bfd:0117, Linux 기본 드라이버 kvaser_usb → can0) | Vector VN1630A 채널 1 (Windows 11, MATLAB **R2024b** Vehicle Network Toolbox) | AURIX (모델 미확인) |
| CAN FD | 500 kbit/s / 2 Mbit/s, BRS, 샘플 80%/80% | 같게 | 같게 맞춰야 함 |
- can0 켜기 (sudo — 사용자가 직접): `sudo ip link set can0 down; sudo ip link set can0 type can bitrate 500000 sample-point 0.8 dbitrate 2000000 dsample-point 0.8 fd on restart-ms 100 && sudo ip link set can0 txqueuelen 1000 && sudo ip link set up can0`
  → Kvaser 결과: 80 tq (prop 31 phase1 32 phase2 16 sjw 8) / 40 tq (dprop 15 dphase1 16 dphase2 8 dsjw 4), 클럭 80 MHz.
- VN1630A (R2024b): `configBusSpeed(ch, 500000, 2000000)` 는 **안 됨** → 9인자 `configBusSpeed(ch, 500000, 16, 63, 16, 2000000, 8, 31, 8)` 로 성공. 수신 스크립트 `canpc/receive_can_0x320_vector.m` (canpc 의 `C:\can_test\` 에도 저장돼 있음).
- canpc 는 Claude Remote Control 세션 이름 **`canpc`** 로 메시지를 주고받았다 (수신 시작·RESULT 줄 회신). 새 PC 세션에서 `ListAgents` 로 보이면 같은 방식으로 이어갈 수 있다.
- 배선: D-SUB9 (CiA 303-1) 7번 CAN_H · 2번 CAN_L · 3번 GND. 버스 양 끝에만 120 Ω (전원 끈 상태에서 CAN_H–CAN_L ≈ 60 Ω).

## 5. 4단계 현재 상태 (2026-11-27 02:15 기준)
1. AURIX 를 버스에 붙인 뒤 듣기만 함: 그 전 어느 시점에 다른 장치(AURIX 추정)가 짧은 프레임 565,343개를 보냈고 버스 오류 2,408회 → 지금은 조용함.
2. 비활성 프레임만 5초 송신, canpc 수신 **꺼짐** → **전송 완료 0** (아무도 ACK 안 함), 버스 오류 +16, ERROR-PASSIVE.
3. 비활성 프레임 8초 송신, canpc 수신 **켜짐** → 162프레임 전부 전송·오류 0, canpc 가 162프레임 그대로 받음 (SHA-256 일치).
- **판단: 배선·종단 정상. AURIX 가 버스에 능동 노드로 참여하지 않음** (오류 프레임도 없으니 다른 비트레이트로 방해하는 것도 아님).
- **AURIX 쪽 확인 대기**: ① 전원·펌웨어 실행 ② MCMCAN = CAN FD + BRS, 500k/2M, 샘플 80%/80%, 2 Mbit/s 에서 TDC(트랜시버 지연 보상) 켜기 권장 ③ Normal 모드 (모니터·루프백 아님) ④ CAN TX/RX 핀·트랜시버 STB/EN 핀 ⑤ bus-off 여부 ⑥ 수신 필터 0x320 Standard, 32 Byte ⑦ CRC 계산을 3절 방식과 같게.

## 6. 이어서 할 순서
1. 새 PC 준비 (Ubuntu 22.04 + ROS2 Humble + can-utils + Kvaser 연결) → 7절대로 빌드.
2. can0 켜기 (4절 명령, 사용자 sudo).
3. **AURIX 단독 ACK 확인** (canpc 수신은 꺼 둔 채): `cd ros2_ws && SECS=5 IFACE=can0 OUT=out/aurix_inactive_<날짜> bash run_can_inactive.sh`
   → 전송 완료 ≈ 100 · 오류 증가 0 이면 AURIX 가 ACK 함. 0 이면 5절 체크리스트를 AURIX 담당과 다시 확인.
4. ACK 확인 뒤, **차량 구동 안전 확인(바퀴 띄움·구동 끔)을 사용자에게 묻고** 실제 경로 값 시험:
   canpc 수신 켜기 (`R = receive_can_0x320_vector('Channel', 1)`) → `IFACE=can0 START=2502 END=2801 OUT=out/aurix_300_<날짜> bash run_can_test.sh`
   → 이 PC 판정 `verify_can_tx('ros2_ws/out/aurix_300_<날짜>')` · canpc RESULT 비교 `compare_can_rx('ros2_ws/out/aurix_300_<날짜>', '<RESULT 줄>', 'CAN_실장비검증_로그_20261127.md')`
   → AURIX 쪽: 받은 수 · CRC 통과/실패 · Sequence 끊김 · C0~C3 값 (같은 Sequence 의 바이트를 candump.log 와 대조).
5. 예외: 송신 중간에 노드 멈춤 → AURIX 가 150 ms 뒤 무효 처리하는지 / `crc_id_order:=be` 로 일부러 CRC 를 바꿔 보내 AURIX 가 **거부**하는지 (CRC 를 실제로 검사한다는 증거) / Request 0·헤더 0x00 을 비활성으로 처리하는지.
6. 결과는 매번 `CAN_실장비검증_로그_20261127.md` 끝에 시각과 함께 덧붙인다.

## 7. 빌드·파일
```bash
source /opt/ros/humble/setup.bash
cd <압축 푼 곳>/ayolom_postprocess/9_ROS2_Humble_post_node_20261126/ros2_ws
colcon build --cmake-args -DCMAKE_BUILD_TYPE=Release        # 패키지 5개: lane_msgs lane_nodes(T7) lane_post_msgs lane_post_nodes lane_can_nodes
```
- **작업공간 경로에 한글이 있으면 Humble 메시지 생성(rosidl)이 실패**한다 → 압축을 영문 경로에 풀 것 (8_ 폴더 이름의 한글은 입력 CSV 경로일 뿐이라 괜찮음).
- `run_can_test.sh` 는 입력 `../../8_T7후처리완료_MinRun1_20261126/결과/t7_post_all.csv` 를 쓴다 (압축에 같은 상대 위치로 들어 있음).
- 시험 격리: `ROS_DOMAIN_ID=81`, `ROS_LOCALHOST_ONLY=1` (스크립트에 들어 있음).
| 파일 | 용도 |
|---|---|
| `ros2_ws/src/lane_can_nodes/src/lane_can_tx_node.cpp` | CAN 송신 노드 (파라미터: can_interface, crc_id_order 등) |
| `ros2_ws/run_can_inactive.sh` | 비활성 프레임만 보내는 ACK 확인 |
| `ros2_ws/run_can_test.sh` + `src/lane_can_nodes/tools/can_tx_test.py` | 5 Hz 재생 + CAN 기록 (candump.log, can.csv …) |
| `can_0x320_pack.m` · `verify_can_tx.m` · `compare_can_rx.m` | MATLAB 기대값 · 송신 판정 · canpc 수신 비교 |
| `canpc/receive_can_0x320_vector.m` | canpc(R2024b) 수신·판정·SHA-256 |
| `README.md` | 전체 설명 (ROS2 노드, MIL 검증, CAN 송신, 결과) |
- 한계: 저장 입력 재생 시험이다 (실시간 카메라 입력 아님). Byte 20~25 단위·배율, CRC 방식은 AURIX 와 아직 대조하지 않았다.
