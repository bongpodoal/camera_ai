# camera_lane_selection — 차선 선택 (lane_cam_node · lane_cand_node · lane_state_node)

2026-12-06 이 PC 의 최신본을 모음 (실차 작업공간 `~/ros2_ws` 기준).

| 폴더 | 내용 | 원본 위치 |
|---|---|---|
| `ros2_ws_src/lane_chip_nodes` | `lane_cam_node.py` (카메라/칩 → 확률맵), `lane_cam_direct_node.py`, 기록·뷰어 스크립트 | `~/ros2_ws/src/lane_chip_nodes` |
| `ros2_ws_src/lane_nodes` | `lane_cand_node.cpp`, `lane_state_node.cpp` + MATLAB Coder 생성 C++ (`gen/cand`, `gen/std`, `gen/common`) | `~/ros2_ws/src/lane_nodes` |
| `ros2_ws_src/lane_msgs` | 메시지 (LaneProb · LaneCandidates · LaneState) | `~/ros2_ws/src/lane_msgs` |
| `matlab/` | `lane_std_beta2.m` (스테이트머신 MATLAB, 11-15), 후보정 단계 m (`lane_road_mode_step.m`, `lane_c0_hold_step.m`), 시뮬레이터 그림 m | 바탕화면 · `lane_selection_simulation` |
| `simulation/` | 차선 시뮬레이터 v1~v6 (state_node 출력까지 검증, `실행.sh` → v6) | `~/Desktop/lane_selection_simulation` |

빠진 것: 빌드 결과(build/install/log), `.so`, 후보 캐시 `core/cand_*.npz`, 결과 `out/` — `simulation/core/build.sh`, `core_v6/build_v6.sh` 로 다시 만듦.
시뮬레이터 입력(칩 확률맵 `ayolom_result/.../lane_mask`)은 저장소에 없음.
`lane_cand.m` · `lane_std_core.m` 원본(MATLAB Coder 입력)은 이 PC 에 없음 (gen/ 의 생성 C++ 만 있음).
