# camera_lane_selection — 차선 선택 (lane_cam_node · lane_cand_node · lane_state_node)

2026-12-06 이 PC 의 최신본을 모음 (실차 작업공간 `~/ros2_ws` 기준).

| 폴더 | 내용 | 원본 위치 |
|---|---|---|
| `ros2_ws_src/lane_chip_nodes` | `lane_cam_node.py` (카메라/칩 → 확률맵), `lane_cam_direct_node.py`, 기록·뷰어 스크립트 | `~/ros2_ws/src/lane_chip_nodes` |
| `ros2_ws_src/lane_nodes` | `lane_cand_node.cpp`, `lane_state_node.cpp` + MATLAB Coder 생성 C++ (`gen/cand`, `gen/std`, `gen/common`) | `~/ros2_ws/src/lane_nodes` |
| `ros2_ws_src/lane_msgs` | 메시지 (LaneProb · LaneCandidates · LaneState) | `~/ros2_ws/src/lane_msgs` |
| `matlab/` | 3노드(추론 · BEV 후보 · state)의 m파일(`1_m파일/`: `lane_perception.m`, `lane_cand.m`, `lane_std_core.m` + `std/`)과 Simulink(`2_시뮬링크/`: `lane_infer_sl` · `lane_cand_sl` · `lane_std_sl`), 사용법 설명서(`3_설명서/README.md`). 2026-12-06 에 이전 m파일 8개를 이 묶음으로 교체 | 맥 `~/Desktop/차선_ROS2_3노드_m파일_시뮬링크` (원본 `~/Desktop/MATLAB/시뮬링크/`) |
| `simulation/` | 차선 시뮬레이터 v1~v6 (state_node 출력까지 검증, `실행.sh` → v6) | `~/Desktop/lane_selection_simulation` |

빠진 것: 빌드 결과(build/install/log), `.so`, 후보 캐시 `core/cand_*.npz`, 결과 `out/` — `simulation/core/build.sh`, `core_v6/build_v6.sh` 로 다시 만듦.
시뮬레이터 입력(칩 확률맵 `ayolom_result/.../lane_mask`)은 저장소에 없음.
`lane_cand.m` · `lane_std_core.m` 원본(MATLAB Coder 입력)은 `matlab/1_m파일/` 에 있음 (gen/ 의 생성 C++ 은 이 m파일에서 만든 것).

## 2026-12-06 라인 셀렉션 수정 (실차 적용)

`lane_cand.m` · `lane_std_core.m` 수정 → `gen/cand` · `gen/std` 재생성 (`ros2_ws_src/lane_nodes`, `../real_car_workspaces/ros2_ws/src/lane_nodes` 같이 갱신).

| 파일 | 바뀐 것 |
|---|---|
| `lane_cand.m` | 같은 행 가까운 점(0.35 m 안) 합침 · 3차 실패 시 직선 재시도 · `H` 0.98 → 1.2 (코드 생성용 상한, 실제 높이는 `lane_cand_set_camera`) |
| `lane_std_core.m` | 약한 후보 버림(신뢰도 < 0.15 또는 길이 < 2 m) · 가상선에서 이어진 선은 강한 후보(≥ 0.25, ≥ 3 m) 바로 받음 · 두 선 모두 실측 아님 최대 1 s · 실측 뒤 1 s 안 놓친 쪽은 자기 선 유지 · 가상선 프레임당 0.1 m · 차로 폭 = 믿을 만한 실측 20개 중앙값 · 폭이 0.6 m 넘게 다른 짝 안 씀 · 유지 선도 반대쪽 실측과 평행 · 옛 실측 선은 1 s 안만(가상선이 차 중심 1.2 m 안쪽이면 예외) |

- `gen/cand/lane_cand.cpp` 의 `lane_cand_set_camera` 는 생성 뒤 손으로 넣는 부분 (`patch_cand_camera.py` 로 다시 넣음).
- `matlab/1_m파일/3_state/std/std_*.m`(Simulink `lane_std_sl` 용 쪼갠 판)도 같은 수정 반영 (`std_wupd.m` 추가, 선정 상태 벡터 49 → 75 · 예측 벡터 28 → 30). `lane_std_sl.slx` 는 블록 데이터 크기와 `Mem_Sc` 초깃값만 바꿈(R2026a 로 저장). 실차 후보 4,506프레임으로 Simulink 실행 결과 = `lane_std_core.m` 생성 C++ 결과 (최대 차 6e-13).

