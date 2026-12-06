# 나의 후처리 m파일 → ROS2 Humble C++ 노드 (2026-11-26)

`post/lane_post_entry.m`(좌·우 차선 C0~C3 후처리 → 중앙선 → 진행 경로)을 MATLAB Coder 로 C++ 로 바꾸고, ROS2 **Humble** 노드 `lane_post_node` 로 감쌌다.
형식은 `~/Desktop/ROS2_Jazzy_C++_변환형식_전달문서.md`(Jazzy) 를 따르고 Humble 에 맞게 바꿨다. 검증은 `~/Desktop/MIL검증_형식_전달문서 1.md` 형식(MIL 검증 = m파일 ↔ ROS2 노드 출력 비교).

## 구조

```
(T7, 칩/별도)  /lane/prob -> lane_cand_node -> /lane/candidates -> lane_state_node -> /lane/state (LaneState)
                                                                                         |
                                                    /ego/speed, /ego/yaw (Float64) --> lane_post_node  -->  /lane/post (LanePost)  -> 후속 노드
```

| 패키지 (`ros2_ws/src/`) | 내용 |
|---|---|
| `lane_msgs` | T7 메시지 (LaneProb, LaneCandidates, LaneState) — `~/Desktop/후처리완료_MinRun1/ROS2/src` 에서 **그대로 복사** (수정 없음) |
| `lane_nodes` | T7 노드 2개 (lane_cand_node, lane_state_node) — 그대로 복사 (수정 없음). Humble 빌드 확인 |
| `lane_post_msgs` | **새로 만듦** `LanePost.msg` (좌·우 차선, 상태, 점수, 중앙선, 진행 경로, proc_ms). 필드 의미·단위는 msg 파일 주석 |
| `lane_post_nodes` | **새로 만듦** `lane_post_node` + `gen/post`(생성 코드) + `gen/common/tmwtypes.h` + `launch/` + `tools/replay_and_record_post.py` |

- `lane_post_node`: 구독 `/lane/state`, `/ego/speed`, `/ego/yaw` → 발행 `/lane/post`. 파라미터 `ego_timeout_s`(1.0), `dt_from_stamp`(false).
  - `LaneState.valid = false` 프레임은 후처리를 부르지 않고 `valid = false` 로만 발행 (MATLAB `run_t7_post_all` 이 `~out.valid` 면 건너뛰는 것과 같음).
  - `dt_from_stamp = false` 면 dt = NaN → 후처리 안에서 프레임 번호 차이 × 0.2 s. true 면 직전 처리 프레임과의 `header.stamp` 차이.
  - 속도·헤딩은 구독만 해 둠. 현재 설정(`lane_path_params_cg` 의 `EgoComp = false`)에서는 결과에 쓰이지 않는다.
- launch: `lane_post.launch.py`(후처리 노드만), `lane_all.launch.py`(T7 두 노드 + 후처리 노드).

### 출력 `status` (2026-11-26 추가)
`LanePost.status` (string) = 종합 상태. `post/lane_post_entry.m` 에서 숫자 코드(1 Good · 2 Normal · 3 Bad)로 계산하고(생성 코드에 문자열을 쓰지 않으려고), 노드가 글자로 바꿔 발행한다.

> **2026-11-27 15:3x 원래 규칙으로 되돌림** (사용자 결정: `실전_RGB_좌우차선_C차선_조향ref.avi` 버전). 아래 표에서 줄 그은 두 줄('L/L → Bad', 'Bad 에서 나오기')은 시험했던 규칙이며 **지금은 쓰지 않음** (그 버전은 `_백업_status새규칙_LL복귀3_20261127/` 에 보관).

| status | 조건 (statusL/R: 0 X · 1 H · 2 L · 3 V_H · 4 V_L), 위에서부터 먼저 맞는 것 |
|---|---|
| ~~`Bad`~~ | ~~왼쪽·오른쪽이 모두 L~~ — 2026-11-27 시험, **지금 안 씀** |
| `Good` | 왼쪽·오른쪽 상태가 모두 H 또는 L |
| `Normal` | 한쪽이라도 가상 차선(V_H·V_L) |
| `Bad` | 왼쪽·오른쪽이 모두 X 인 프레임이 **3프레임 이상 연속** (연속 = 후처리를 부른 프레임 순서. 3번째 프레임부터 Bad) |
| `Normal` | 그 밖 (한쪽만 X, 양쪽 X 가 아직 1~2프레임째) |
| ~~Bad 에서 나오기~~ (2026-11-27 시험, **지금 안 씀**) | 위 표로 정한 '이번 프레임 판정'이 Good·Normal 이어도 **직전 출력이 Bad 면 판정 Good·Normal 이 3프레임 연속될 때 3번째 프레임부터** 그 판정으로 바꿈 (그 전 1~2프레임은 Bad 유지, Good·Normal 섞여도 연속, 판정 Bad 면 0 부터) |
| `""` (빈 문자열) | 입력 `LaneState.valid = false` 라 후처리를 부르지 않은 프레임 (`valid = false` 와 함께) |

- 확정 `_cg.m` 10개는 그대로이고 `lane_post_entry.m` 만 바뀜(양쪽 X 연속 수 `nBothX` persistent 추가). 다른 출력값은 추가 전과 비트 단위로 같다.
- 표준 데이터 4506프레임: Good 2484 · Normal 1617 · Bad 405. 양쪽 X 구간 12개 중 11개가 3프레임 이상(각 구간 앞 2프레임은 Normal), 1개는 2프레임(Normal).

## 파일 (MATLAB 쪽, 이 폴더)

| 파일 | 하는 일 |
|---|---|
| `post/` | 변환 원본 m파일. 8_ 폴더 post 와 같고, `_cg.m` 10개는 확정 Coder 코드(`~/Desktop/ayolom_result/코드_입력명통일_20261115/coder_후처리`)와 같음 |
| `codegen_post_ros2.m` | `lane_post_entry` → C++ 생성 (`ros2_ws/src/lane_post_nodes/gen/post`). 이전 생성물 지우고 다시 만듦, 불필요 파일 정리, `tmwtypes.h` 복사 |
| `make_ref_post.m` | MIL 4-2 기준: 노드가 받은 입력(`inputs.csv`) 그대로 m파일에 넣어 `ref_post.csv` (%.17g) |
| `compare_post_m_vs_ros2.m` | MIL 5절 그림 5장 + 판정 한 줄 (기록된 CSV 만 읽음) |
| `make_can_nopath_video.m` | CAN 0x320 규칙(Request = Good·Normal 이고 center_score>0 이면 2 · Confidence = center_score×10 · C0~C3 = 경로, 없으면 0)으로 'Request 2 인데 경로 없음' 67프레임(12구간, 앞 2초·뒤 1초 포함)을 영상으로 → `영상/CAN_경로없음_67프레임_12구간.avi` (Linux MATLAB 은 MP4 저장 불가라 Motion JPEG AVI) |

## 코드 생성 (문서 4절과 다른 점 1개)

```matlab
cd ~/Desktop/matlab_result/ayolom_postprocess/9_ROS2_Humble_post_node_20261126
codegen_post_ros2
```
- 설정: `coder.config('lib')`, C++, `GenCodeOnly`, 리포트·OpenMP·예제 main 끔, 소스 주석 끔. 입력 `{0,0,0,0,zeros(1,4),zeros(1,4),0,0,0,false}`.
- **다른 점**: 문서는 `EnableVariableSizing = false` 이지만, 확정 코드의 `median(Wh(1:nW))`(최대 크기가 정해진 가변 길이) 때문에 생성이 안 된다.
  확정 m파일을 바꾸지 않으려고 **가변 크기 켜고 `EnableDynamicMemoryAllocation = false`** 로 했다. 모든 배열이 최대 크기로 정적 할당되어(동적 할당·emxArray 없음) 고정 크기 의도는 같다.
- 생성 함수: `void lane_post_entry(double frame, double dtIn, double srcL, double srcR, const double tl[4], const double tr[4], double W, double speed, double yaw, boolean_T reset, struct0_T *out);`
  출력 `struct0_T` 의 필드는 모두 double (상태 코드·플래그 포함) → 래퍼에서 uint8 / bool 로 바꿔 발행. 1×4 배열만 있어서 행/열 우선 변환은 필요 없다.
- 생성 코드에 **MATLAB Coder 학술 라이선스 표시**(`Academic License - for use in teaching, academic research ...`)가 붙는다. 배포·상용이면 라이선스 확인 필요.
- m파일을 고치면 생성 코드를 손으로 고치지 말고 `codegen_post_ros2` → 빌드 → MIL 검증을 다시 한다.

## 빌드·실행 (Humble)

```bash
source /opt/ros/humble/setup.bash
cd ~/Desktop/matlab_result/ayolom_postprocess/9_ROS2_Humble_post_node_20261126/ros2_ws
colcon build --cmake-args -DCMAKE_BUILD_TYPE=Release
source install/setup.bash
ros2 launch lane_post_nodes lane_post.launch.py        # 후처리 노드만
ros2 launch lane_post_nodes lane_all.launch.py         # T7 두 노드 + 후처리 노드
```

### Jazzy 문서 → Humble 에서 바꾼 것 / 겪은 것
| 항목 | Jazzy 문서 | 여기 (Humble) |
|---|---|---|
| OS·설치 | Docker `ros:jazzy` (Ubuntu 24.04) | 이 PC 네이티브 Humble (Ubuntu 22.04.5, x86_64, gcc 11.4) |
| 환경 | `source /opt/ros/jazzy/setup.bash` | `source /opt/ros/humble/setup.bash` |
| 작업공간 경로 | `/ws` | **영문 경로만 가능**: Humble `rosidl_generate_interfaces` 가 한글이 든 경로를 잘라 메시지 생성 실패 (`Target dependency '.../9_ROS2_Humble_' does not exist`). 그래서 이 폴더 이름을 영문으로 둠 |
| 시험 격리 | `ROS_DOMAIN_ID` 78·79 | `ROS_DOMAIN_ID=81` + `ROS_LOCALHOST_ONLY=1` (Humble 에서 쓰는 방식. Jazzy 는 `ROS_AUTOMATIC_DISCOVERY_RANGE`) |
| CMake·package.xml·노드 코드 | `ament_target_dependencies`, `-ffp-contract=off`, format 3 | 그대로 (Humble 에서 바꿀 것 없음) |
| T7 노드 | Jazzy 빌드 | 수정 없이 Humble 빌드 성공 |

## MIL 검증 (m파일 ↔ ROS2 Humble 노드)

```bash
cd ros2_ws
OUT=out/post_full_20261126 bash run_post_test.sh                       # ① 노드 띄우고 저장된 T7 출력 재생·기록 (4506프레임 약 1~2초)
```
```matlab
make_ref_post('ros2_ws/out/post_full_20261126')                         % ② 기준 m파일 (ref_full_post_full_20261126/ref_post.csv)
compare_post_m_vs_ros2                                                   % ④ 그림 5장 + 판정 (기본 = 위 전체 시험)
```
```bash
python3 pkg_scripts/verify_post.py out/post_full_20261126 ref_full_post_full_20261126   # ③ 판정
```
- 입력 데이터: `8_T7후처리완료_MinRun1_20261126/결과/t7_post_all.csv` 의 T7 열(frame srcL srcR tl tr W), 프레임 2502~7007 연속.
- 재생 도구는 한 프레임 보내고 그 프레임의 `/lane/post` 를 받은 뒤 다음을 보낸다(lock-step) → 누락 0. header.stamp 는 0.2 s 간격으로 만들어 넣음.
- 예외 시험: `START=2502 END=2801 OUT=out/post_ego_20261126 EXTRA="--speed 2.0 --yaw0 0 --yaw-step 0.01 --ego-until 150" bash run_post_test.sh`
  / `START=2502 END=2801 OUT=out/post_dtstamp_invalid_20261126 DT_STAMP=true EXTRA="--dt-stamp --jitter 0.03 --invalid-at 50,51,120" bash run_post_test.sh`

### 결과 (2026-11-26, 이 PC Humble x86_64)

| 시험 | 프레임 | 정수 신호 (valid·frame·status·state·cat·flag) | 연속 값 최대 차이 (left·right·center·path·path_raw·score·dt·age·xmax) | NaN 불일치 | 판정 |
|---|---|---|---|---|---|
| 전체 `post_full_20261126` | 4506 보냄 / 4506 받음 | 100% | **0** (비트 단위 같음) | 0 | 기준과 일치 |
| 속도·헤딩 `post_ego_20261126` | 300 / 300 | 100% | 0 | 0 | 기준과 일치 (EgoComp 꺼짐이라 기본 결과와도 같음) |
| dt 시간표 + valid=false 3개 `post_dtstamp_invalid_20261126` | 300 / 300 (valid 297) | 100% | 0 | 0 | 기준과 일치 (기본 결과와는 298프레임 다름 = dt 입력이 반영됨) |
| **status 추가 후** 전체 `post_full_status_20261126` | 4506 / 4506 | 100% (status 포함) | 0 | 0 | 기준과 일치. status 외 출력은 추가 전 결과와 같음 |
| status 추가 후 속도·헤딩 `post_ego_status_20261126` | 300 / 300 | 100% | 0 | 0 | 기준과 일치 |
| status 추가 후 dt + valid=false `post_dtstamp_invalid_status_20261126` | 300 / 300 (valid 297) | 100% | 0 | 0 | 기준과 일치 (valid=false 3프레임은 status "") |
| **L/L → Bad 추가 후 (2026-11-27)** 전체 `post_full_statusLL_20261127` | 4506 / 4506 | 100% | 0 | 0 | 기준과 일치. 이전(status_20261126)과 비교: status 외 다른 값 0, status 바뀜 = Good→Bad 496 (모두 L/L). Good 2484→1988 · Normal 1617 · Bad 405→901 |
| L/L 추가 후 속도·헤딩 `post_ego_statusLL_20261127` | 300 / 300 | 100% | 0 | 0 | 기준과 일치 (이전 대비 Good→Bad 29) |
| L/L 추가 후 dt + valid=false `post_dtstamp_invalid_statusLL_20261127` | 300 / 300 (valid 297) | 100% | 0 | 0 | 기준과 일치 (이전 대비 Good→Bad 29) |
| **Bad 복귀 3프레임 추가 후 (2026-11-27)** 전체 `post_full_statusRec3_20261127` | 4506 / 4506 | 100% | 0 | 0 | 기준과 일치. L/L 결과 대비 status 외 차이 0, Good→Bad 92 · Normal→Bad 238. Good·Normal·Bad 1896·1379·1231 |
| 복귀 3프레임 속도·헤딩 `post_ego_statusRec3_20261127` | 300 / 300 | 100% | 0 | 0 | 기준과 일치 (Good→Bad 12 · Normal→Bad 21) |
| 복귀 3프레임 dt + valid=false `post_dtstamp_invalid_statusRec3_20261127` | 300 / 300 (valid 297) | 100% | 0 | 0 | 기준과 일치 (Good→Bad 12 · Normal→Bad 21) |
| **원래 규칙으로 되돌린 뒤 (2026-11-27 15:3x, 지금 버전)** 전체 `post_full_statusOrig_20261127` | 4506 / 4506 | 100% | 0 | 0 | 기준과 일치. **원래 버전 결과(post_full_status_20261126)와 status 포함 전 열 같음** · Good·Normal·Bad 2484·1617·405 |
| 되돌린 뒤 속도·헤딩 · dt + valid=false (`post_ego_statusOrig_…`, `post_dtstamp_invalid_statusOrig_…`) | 300 / 297 | 100% | 0 | 0 | 기준과 일치, 원래 버전 결과와 전 열 같음 |
- status 규칙 독립 검사 `python3 ros2_ws/pkg_scripts/check_status_rule.py <post.csv> [--rule orig|ll|ll+rec]` (기본 orig = 지금 규칙): status_l·status_r 순서만으로 status 를 따로 계산해 비교 → 위 L/L(--no-recover)·복귀 3프레임 6개 결과와 실전 다시 계산 결과 모두 '출력과 다름 0'.

- 처리 시간(노드3 `proc_ms`): 중앙값 0.0006 ms, 최대 0.021 ms.
- `run_mil_post` 는 2026-11-27 고침: timeout 을 `%g`(→ `1`, 정수)로 넘겨 노드가 `ego_timeout_s` 형식 오류로 바로 죽고 재생이 멈췄음 → `%.3f`(→ `1.000`).
- 기준(m파일 `lane_post_entry`)은 MATLAB 본 실행(8_ `결과/t7_post_all.csv` 의 후처리 열)과도 같다: 상태 100%, 최대 차이 2.6e-14 (8_ CSV 가 15자리로 저장된 반올림).
- 한계: 저장 입력 재생 시험이다. 실시간 T7 입력, 종단 지연, 실제 속도·헤딩 연결, 다른 ROS2 시스템과의 공존은 확인되지 않는다. 정답 대비 정확도 검증이 아니다.
  T7 노드(lane_nodes)는 빌드만 확인했다(확률맵 저장본이 없어 재생 시험은 T7 쪽 결과를 따름).

## CAN FD 송신 (0x320, 2026-11-27)

`lane_can_nodes` 패키지의 `lane_can_tx_node`: `/lane/post` 를 받아 CAN FD 0x320 (32 Byte, BRS) 을 **20 Hz(50 ms)** 로 SocketCAN 에 보낸다.

| Byte | 데이터 | 형식 | 값 / 규칙 |
|---|---|---|---|
| 0 | 제어 헤더 | uint8 | Request 2 → 0xD9, 0 → **0x81** (버전 1·enable 0·기능 ID 1 카메라; 2026-11-27 AURIX 가드에 맞춤, 그 전 0x00) |
| 1 | Sequence | uint8 | 송신마다 +1 (0~255 반복) |
| 2 | Request Status | uint8 | status Good·Normal 이고 center_score > 0 → 2, 그 밖 0 |
| 3 | Application Context | uint8 | 0x00 |
| 4~19 | C0·C1·C2·C3 | float32 LE | 진행 경로 → 없으면 중앙선(Request 2 일 때) → 그 밖 0 |
| 20~21 / 22~23 / 24~25 | Minimum Speed / Maximum Speed / Valid Length | 16비트 LE | **0 / 300 / 700** — AURIX 단위 km/h×100 · cm (= 0 / 3 km/h / 7 m). 비활성이면 속도 0 / 0. (2026-11-27 AURIX 1113_fix 가드에 맞춤, 그 전 0 / 3 / 7 은 '1 km/h·1 m' 가정이었고 AURIX 가 전부 거부) |
| 26 | Confidence | uint8 | Request 2 면 center_score × 10, 아니면 0 |
| 27 / 28~30 | Trajectory Context / Reserved | — | 0 |
| 31 | CRC8 | uint8 | CRC-8/SAE-J1850 (다항식 0x1D, 초기 0xFF, 최종 xor 0xFF) over [CAN ID 빅엔디안 `03 20`] + Byte 0~30 (2026-11-27 GPS 0x321 더미와 같게 LE→BE 변경, 그 전 시험은 `20 03`) |

- `/lane/post` 가 `stale_timeout_s`(0.5 s) 넘게 안 오면(시작 전 포함) 비활성 프레임(헤더 0x81, Request 0, 계수 0, 속도 0/0). 후처리는 5 fps 라 같은 값을 4번씩 보내고 Sequence 만 올라간다.
- 파라미터: `can_interface`(vcan0) · `can_id` · `period_ms`(50) · `brs` · `min_speed`·`max_speed`·`valid_length` · `stale_timeout_s` · `crc_init`·`crc_xorout`·`crc_id_order`(be 기본 / le / none). 송신 기록 토픽 `/lane/can_tx`.
- CAN FD 비트레이트(실제 장치): 기본 **500 kbit/s**, 데이터 **2 Mbit/s** → `sudo ip link set can0 type can bitrate 500000 dbitrate 2000000 fd on && sudo ip link set up can0`
- 실행: `ros2 launch lane_can_nodes lane_can_tx.launch.py can_interface:=can0`

### 가상 CAN 검증 (장치 없이)
```bash
sudo modprobe vcan && sudo ip link add dev vcan0 type vcan && sudo ip link set vcan0 mtu 72 && sudo ip link set up vcan0   # 한 번 (재부팅하면 다시)
cd ros2_ws && START=2502 END=2801 OUT=out/can_test bash run_can_test.sh       # 300프레임 약 1분 (전 프레임은 END 생략, 약 15분)
```
```matlab
verify_can_tx('ros2_ws/out/can_test')        % 판정 + 그림 (MATLAB 기대 바이트 can_0x320_pack.m 와 비교)
```
- `can_tx_test.py`: 저장된 T7 출력을 5 Hz 로 `/lane/state` 에 보내며, vcan0 에 실제로 나간 0x320 프레임(can.csv)·노드 송신 기록(can_tx.csv)·`/lane/post`(post.csv)를 기록.
- `verify_can_tx.m`: 형식(ID·길이·BRS) · Sequence 연속 · CRC(독립 구현) · Byte 0~31 전부(기대값 = `can_0x320_pack.m`) · 모든 `/lane/post` 프레임이 나갔는지 · 50 ms 간격 · 비활성 프레임 확인.

### 가상 CAN 검증 결과 (2026-11-27, vcan0, 이 PC Humble)
| 시험 | CAN 프레임 | 형식·Sequence·CRC·32바이트 틀림 | 안 나간 /lane/post | 간격 (ms) | 판정 |
|---|---|---|---|---|---|
| 300프레임 `out/can_test_300_20261127` | 1255 | 0 · 0 · 0 · 0 | 0 / 300 | 중앙값 50.00 (46.9~53.2) | 기대값과 일치 |
| 전 프레임 `out/can_test_full_20261127` | 18073 (903 s) | 0 · 0 · 0 · 0 | 0 / 4506 (프레임당 3~10번, 중앙값 4) | 중앙값 50.00 (47.5~52.7) | 기대값과 일치 |
- 한계: 가상 CAN 이라 비트레이트(500 k / 2 M)·전기적 전송·AURIX 수신(CRC 방식 일치 여부)은 확인되지 않음 → 실제 장치(can0)와 AURIX 로 확인할 것.

### 실장비 검증 결과 (2026-11-27, 이 PC Kvaser Leaf v3 can0 → canpc Vector VN1630A 채널 1, MATLAB R2024b VNT)
| 시험 | 후처리 출력 | 보낸 0x320 | 받은 0x320 | 판정 |
|---|---|---|---|---|
| 300프레임 `out/can0_300_20261127` | 300 | 1302 (MATLAB 기대값과 일치) | 1302 (형식·CRC·Sequence 틀림 0) | SHA-256 같음 → 보낸 그대로 도착 |
| 전 프레임 `out/can0_full_20261127` | 4506 | 18129 (MATLAB 기대값과 일치) | 18129 (형식·CRC·Sequence 틀림 0) | SHA-256 같음 → 보낸 그대로 도착 |
- 설정: CAN FD 500 kbit/s / 2 Mbit/s, BRS, 샘플 80%/80% (can0: `bitrate 500000 sample-point 0.8 dbitrate 2000000 dsample-point 0.8 fd on`, VN1630A: `configBusSpeed(ch, 500000, 16, 63, 16, 2000000, 8, 31, 8)` — R2024b Vector FD 는 2인자 형식 안 됨).
- 파일: `canpc/receive_can_0x320_vector.m` (canpc 수신·판정·SHA-256), `compare_can_rx.m` (canpc RESULT ↔ 이 PC candump.log 비교), 과정 기록 `CAN_실장비검증_로그_20261127.md`.
- 남은 확인: AURIX 수신 (CRC 방식·150 ms 유효시간).

## 실전 테스트 (2026-11-27): 저장 영상 → OAK 칩 추론 → 노드 3개 → CAN 0x320 → canpc(차)
| 파일 | 하는 일 |
|---|---|
| `ros2_ws/src/lane_chip_nodes/scripts/lane_chip_node.py` | 저장 RGB 를 5 Hz 로 OAK 칩에 '촬영하듯' 넣고 `/lane/prob` 발행 (chip_replay.py 수정 없이 사용, 동시 최대 4장·워밍업 2회, 지연 약 340 ms) |
| `ros2_ws/src/lane_chip_nodes/scripts/realtest_record.py` | `/lane/candidates`·`/lane/state`·`/lane/post`·`/lane/can_tx` CSV 기록 |
| `ros2_ws/run_rgb_live.sh` | **저장 RGB → 칩 5 fps (촬영하듯) + 실시간 화면** (지금 들어간 RGB 이름·진행률 · 좌우 차선 · status · CAN 송수신 · AURIX 가드) → 판정, 창은 q/ESC 까지 유지. `START=2502 END=2801` · `NOCAN=1` (송신 없이) |
| `ros2_ws/run_live.sh` | 실제 카메라(OAK CAM_A) 실시간 + 같은 화면 (시간 제한 없음, q/ESC) |
| `ros2_ws/run_realtest_all.sh` | **터미널 한 번 실행**: 점검(can0·OAK·칩 잡은 프로그램·빌드) → 구동 전원 분리 y 확인 → GPS 더미 → run_realtest.sh → 판정 (`START=2502 END=2801 bash run_realtest_all.sh` = 300프레임) |
| `ros2_ws/run_realtest.sh` | candump → 노드 4개(cand·state·post·can_tx) + 기록 → 칩 노드 (NOCAN=1: candump·송신 노드 없이 칩~후처리만 — 2026-11-27 고침, 그 전에는 NOCAN=1 이어도 송신 노드가 떴음) |
| `bench/dummy_gps_activegood_can0.py` | 사용자 제공 GPS 더미 0x321 (그대로, --confirm-drive-disabled 필요) |
| `canpc/car_0x320_steer.m` | canpc(차, R2024b VNT): 0x320 수신·CRC(03 20)·Pure Pursuit δ = atan(2L·y/(x²+y²)), 바이트·조향 SHA-256 RESULT |
| `realtest_can_frames.m` · `verify_realtest_tx.m` · `check_car_steer.m` | 보낸 0x320 ↔ 영상 프레임 짝짓기 · 보낸 바이트 판정 · canpc RESULT 대조 |
| `make_realtest_video.m` | 최종 영상 RGB + C차선(CAN C0~C3) + 조향 ref |
| `recompute_realtest_post.m` | 실전 기록 `/lane/state`(state.csv)를 지금 `post/lane_post_entry.m` 로 다시 계산 → `post_newrule.csv` + 기록된 post.csv 와 비교 (규칙 바꾼 뒤 칩·CAN 없이 보기) |
| `sim_can_0x320.m` | 후처리 표 → `can_0x320_pack` 기대 바이트 → 차와 같은 방식으로 Request·C0~C3·조향 ref (실제 CAN 기록 대신). 기록된 post.csv 로 계산한 값 = 실제 candump 4506프레임과 전부 같음 확인 |
| `make_realtest_video_lr.m` | 위 영상 + 후처리 최종 좌·우 차선(H 실측 = 실선, L 유지·V_H·V_L 가상 = 점선, X = 안 그림) + 왼쪽/오른쪽 차선 상태·점수 + 상태 띠 → `실전_RGB_좌우차선_C차선_조향ref.avi` |
- 2026-11-27 'Bad 복귀 = Good·Normal 3프레임 연속' 추가 뒤: 실전 기록 다시 계산(`post_newrule_rec3.csv`) → 예전 기록 대비 status 783프레임 바뀜 (Good→Bad 587 · Normal→Bad 196), Good·Normal·Bad 2446·1641·419 → 1859·1445·1202. 영상 1:00~1:30 = `영상/실전_좌우차선_새Bad규칙(LL+복귀3)_1분00-1분30.avi`, 전체 = `영상/실전_좌우차선_새Bad규칙(LL+복귀3)_전체.avi` (status 칸에 '복귀 대기 k/3' 표시).
- 2026-11-27 status 'L/L → Bad' 추가 뒤: 실전 기록 다시 계산 → status 외 값 차이 0, Good→Bad 514프레임 (모두 L/L), Good·Normal·Bad 2446·1641·419 → 1932·1641·933. 영상 1:00~1:30 (`make_realtest_video_lr(..., 'PostFile', 'post_newrule.csv', 'SimCAN', true, 'TimeRange', [60 90])`) = `영상/실전_좌우차선_새Bad규칙(LL)_1분00-1분30.avi`. **실전 CAN·canpc 시험은 아직 예전 규칙 기록뿐.**
- 결과(전체 4506): 칩 4506/4506 · 0x320 18,467프레임 canpc 와 바이트·조향 SHA-256 모두 일치. 0x320 CRC 의 CAN ID 는 GPS 스크립트에 맞춰 빅엔디안(03 20)으로 변경. 과정: `실전테스트_로그_20261127.md`.

## 새 PC 로 옮기기 (2026-11-27, T7 외장 SSD)
- 이전 패키지 = T7 외장 SSD `차선후처리_ROS2_CAN_이전패키지_20261127/` (이 폴더 전체 + 8_ T7 출력 + 저장 RGB 4506장 실제 파일 + chip_replay.py + 블롭 + 바탕화면 정리본 2개 + AURIX 1113_fix 코드 + pip wheel). 설명서 `0_설명서_먼저읽기.md`, 설치 `1_설치.sh --deps`, 장비 없이 확인 `2_장비없이_재현검증.sh`.
- `ros2_ws/pkg_scripts/compare_runs.py <기준 기록> <새 기록>`: 두 시험 기록의 state.csv·post.csv 를 프레임 번호로 맞춰 시각 열 빼고 전 열 비교 (반복 재생 기록은 chip.csv 의 rgb 열로 RGB 번호로 바꿔 첫 바퀴만). 확인: 오전 실전 ↔ 오후 실시간 RGB 4488/4488 같음, 새 규칙 다시 계산본과는 status 514프레임 다름을 잡아냄.
