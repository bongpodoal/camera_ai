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
