# camera_lane_selection — 차선 선택 (lane_cam_node · lane_cand_node · lane_state_node)
> 최신화: 2026-12-10 18:51 — 최신화 표시 규칙 추가 (이전: 2026-12-09 00:21 시뮬레이터 v7 실행 방법)

2026-12-06 이 PC 의 최신본을 모음 (실차 작업공간 `~/ros2_ws` 기준).

**최신화 표시 (2026-12-10~):** 주요 파일 맨 위 `최신화: 날짜 시:분 — 내용` 한 줄 = 마지막으로 내용을 바꾼 시각. 고칠 때마다 `python3 최신화.py <파일> -m "내용"` 으로 갱신.
한눈에 보기: `grep -rn "최신화: " --include=*.m --include=*.md --include=*.py --include=*.sh .` · m파일의 이 줄은 캐시 키에서 빠져 날짜만 바꿔도 캐시가 유지됨.

| 폴더 | 내용 | 원본 위치 |
|---|---|---|
| `ros2_ws_src/lane_chip_nodes` | `lane_cam_node.py` (카메라/칩 → 확률맵), `lane_cam_direct_node.py`, 기록·뷰어 스크립트 | `~/ros2_ws/src/lane_chip_nodes` |
| `ros2_ws_src/lane_nodes` | `lane_cand_node.cpp`, `lane_state_node.cpp` + MATLAB Coder 생성 C++ (`gen/cand`, `gen/std`, `gen/common`) | `~/ros2_ws/src/lane_nodes` |
| `ros2_ws_src/lane_msgs` | 메시지 (LaneProb · LaneCandidates · LaneState) | `~/ros2_ws/src/lane_msgs` |
| `matlab/` | 3노드(추론 · BEV 후보 · state)의 m파일(`1_m파일/`: `lane_perception.m`, `lane_cand.m`, `lane_std_core.m` + `std/`)과 Simulink(`2_시뮬링크/`: `lane_infer_sl` · `lane_cand_sl` · `lane_std_sl`), 사용법 설명서(`3_설명서/README.md`). 2026-12-06 에 이전 m파일 8개를 이 묶음으로 교체 | 맥 `~/Desktop/차선_ROS2_3노드_m파일_시뮬링크` (원본 `~/Desktop/MATLAB/시뮬링크/`) |
| `simulation/` | 차선 시뮬레이터 v1~v7 (`실행.sh` → v7: 위에서 내려오는 state_node 도로 위를 실차와 같은 설정(폐루프·post→0x320)으로 주행 · v6 = `lane_sim_v6.py`). 2026-12-08: cand·std·post = `real_car_workspaces/ros2_ws/src` 생성 코드(실차 노드와 같음), 맥북(애플 실리콘) 실행 가능 | `~/Desktop/lane_selection_simulation` |

빠진 것: 빌드 결과(build/install/log), `.so`, 후보 캐시 `core/cand_*.npz`, 결과 `out/` — `simulation/core/build.sh`, `core_v6/build_v6.sh` 로 다시 만듦.
시뮬레이터 입력(칩 확률맵 `ayolom_result/.../lane_mask`)은 저장소에 없음.

**시뮬레이터 실행 (맥북·리눅스 공통, 2026-12-08):**

| 항목 | 내용 |
|---|---|
| 실행 | `bash simulation/실행.sh` (화면) · `bash simulation/실행.sh --headless --start 3000 --end 3500` (CSV 만 `out/`) |
| 처음 한 번 자동 | `.so` 3+1개 빌드 (`core/build.sh`, `core_v6/build_v6.sh`) · 파이썬 환경 `~/venvs/lane_sim` (Python 3.12, numpy·pandas·opencv-python-headless·pygame) |
| 데이터 경로 | 확률맵 `~/Desktop/ayolom_result/전체_2502-7007_672x384/lane_mask` → 없으면 `~/Desktop/LAB/전체프레임_2502-7007/lane_mask` · 영상 `~/Desktop/표준데이터_rgb_5fps.mp4` → 없으면 `~/Desktop/LAB/` · `LANE_DATA=<폴더>` 로 LAB 대신 지정 |
| 생성 코드 위치 | 기본 `real_car_workspaces/ros2_ws/src` · 다른 곳은 `GEN_ROOT=<.../ros2_ws/src>` |
| 애플 실리콘 | post 생성 코드의 SSE2 함수 7개 → `core/sse_shim/emmintrin.h` (x86 에서 SSE 판과 비트 동일 확인) |
| 차선 번호 바뀜 검사 (J 키) | 12-03 취소된 시험. 12-08 코드엔 없음 → `core_v6/idcheck_off.cpp` 자리만 (켜도 고친 프레임 0) |
| 후보 캐시 | `core/cand_<구간>_h<높이>_p<피치>_<libcand 해시>.npz` — 생성 코드가 바뀌면 새로 만듦 |
| v7 화면 | 왼쪽 = 위에서 내려오는 도로 (state_node L1·R1 을 프레임마다 이어 붙임, 흐린 부분 = 아직 안 찍힘) · V = 실차 시점(v6) |
| v7 실차 설정 (기본) | 폐루프 · 조향 post → 0x320 · state ego 입력 없음(`EGO_GPS=0`) · 후보정 켬(`POSTCORR=1`) · 0x320 즉시 송신(`SEND_ON_NEW=1`) · GPS 헤딩 지연 보정(`HEADING_COMP=1`, lane_can_tx_node 계산 그대로) · 10 ms 단위 · 2 km/h · 지연 350 ms |
| v7 안전 요원 개입 | 폐루프에서 차선 이탈 또는 녹화 경로 2 m·헤딩 30° 초과 → 1회로 세고 녹화 차 자리로 되돌림 (타임라인 보라 눈금, `--no-takeover` 로 끔) |
| v7 비교용 키 | P 조향 state_node 중앙선 · O 개루프 · K 후보정 · U ego 입력 · C 헤딩 보정(gps/off/ideal) · I Request 0 때 동작 |
| 가정 (확인 못 함) | AURIX 주시거리 3.5 m·Pure Pursuit · Request 0 때 직전 조향 유지 · 조향 구동 지연 없음 · 속도 ±0.2 km/h·조향 ±1° 오차 |
| v7 도로 모양 | 녹화 차 헤딩을 차선 기울기로 복원해 곡선을 살림 (v6 까지는 녹화 차가 곧게 갔다고 가정) · 프레임당 헤딩 변화 ±0.03 rad 로 제한 |
| 카메라 기본값 | 이 녹화(2502~7007)는 `--cam-height 0.98 --cam-pitch 2.4` 그대로 (실차 기본 1.1 m / 0.6° 는 20261204 표준영상 기준) |
`lane_cand.m` · `lane_std_core.m` 원본(MATLAB Coder 입력)은 `matlab/1_m파일/` 에 있음 (gen/ 의 생성 C++ 은 이 m파일에서 만든 것).

## 2026-12-08 실차 코드 최신화 (12-07 시험판 + 12-08 판)

`matlab/1_m파일/lane_cand.m` · `lane_std_core.m` (12-08 최종판) → `gen/cand` · `gen/std` 재생성 (`ros2_ws_src/lane_nodes`, `../real_car_workspaces/ros2_ws/src/lane_nodes` 같은 내용).

| 항목 | 내용 |
|---|---|
| 반영된 로직 | 12-07: 차로 폭 초기화(WReset 100, Wnom 3.0 m) · 후보 재탐색(⑤ retry) · 좌우 평행 검사 등 / 12-08: 추적 게이트 · 각도 12° 제한 · 차 밑 후보 제외 · 가상선 하한 0.9 m · WeakConf 0.2 |
| 생성 | `lane_nodes/tools/gen_cpp.m` (새로 작성, 분실된 `cg_cpp.m` 대신) → `tools/patch_cand_camera.py` 가 `lane_cand_set_camera` 를 넣음 |
| 함수 시그니처 | 바뀌지 않음 (노드 래퍼 그대로) |
| 파일 | `gen/std` 의 `sort.*` · `sortIdx.*` 4개 없어짐 (새 코드가 안 씀) |
| 카메라 기본값 | 1.2 m · 2.4° → **1.1 m · 0.6°**: `lane_cand_node.cpp` 파라미터 기본, `run_live.sh` 기본, `car_setup/live_params.sh`(`CAM_PITCH=0.6`), `lane_live_viewer.py`, `car_setup/segment_view.py` |

| 검증 (맥 clang++ `-ffp-contract=off`) | 결과 |
|---|---|
| 생성 `lane_std_core` vs m파일 (표준영상 후보 7301프레임, `적용영상/20261208_1821` CSV) | src 전부 일치, 계수 차이 최대 8.8e-13 |
| 생성 `lane_cand` (`set_camera(1.1, 0.6)`) vs m파일 (원본 RGB 100~149 확률맵 50장) | 후보 수 전부 일치, 차이 최대 5.5e-13 |

- 실차 PC 에서 `colcon build --packages-select lane_nodes lane_chip_nodes` 후 사용. ROS2 빌드·실차 실행은 아직 안 함.
- 피치 0.6° 는 표준영상 분석으로 정한 값 (`분석_20261208/`). 실차에서 다른 값을 쓰려면 `live_params.sh` 의 `CAM_PITCH` 만 바꾸면 됨.

## 2026-12-06 라인 셀렉션 수정 (실차 적용)

`lane_cand.m` · `lane_std_core.m` 수정 → `gen/cand` · `gen/std` 재생성 (`ros2_ws_src/lane_nodes`, `../real_car_workspaces/ros2_ws/src/lane_nodes` 같이 갱신).

| 파일 | 바뀐 것 |
|---|---|
| `lane_cand.m` | 같은 행 가까운 점(0.35 m 안) 합침 · 3차 실패 시 직선 재시도 · `H` 0.98 → 1.2 (코드 생성용 상한, 실제 높이는 `lane_cand_set_camera`) |
| `lane_std_core.m` | 약한 후보 버림(신뢰도 < 0.15 또는 길이 < 2 m) · 가상선에서 이어진 선은 강한 후보(≥ 0.25, ≥ 3 m) 바로 받음 · 두 선 모두 실측 아님 최대 1 s · 실측 뒤 1 s 안 놓친 쪽은 자기 선 유지 · 가상선 프레임당 0.1 m · 차로 폭 = 믿을 만한 실측 20개 중앙값 · 폭이 0.6 m 넘게 다른 짝 안 씀 · 유지 선도 반대쪽 실측과 평행 · 옛 실측 선은 1 s 안만(가상선이 차 중심 1.2 m 안쪽이면 예외) |

- `gen/cand/lane_cand.cpp` 의 `lane_cand_set_camera` 는 생성 뒤 손으로 넣는 부분 (`patch_cand_camera.py` 로 다시 넣음).
- `matlab/1_m파일/3_state/std/std_*.m`(Simulink `lane_std_sl` 용 쪼갠 판)도 같은 수정 반영 (`std_wupd.m` 추가, 선정 상태 벡터 49 → 75 · 예측 벡터 28 → 30). `lane_std_sl.slx` 는 블록 데이터 크기와 `Mem_Sc` 초깃값만 바꿈(R2026a 로 저장). 실차 후보 4,506프레임으로 Simulink 실행 결과 = `lane_std_core.m` 생성 C++ 결과 (최대 차 6e-13).

