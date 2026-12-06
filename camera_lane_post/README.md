# camera_lane_post — 차선 후처리 (lane_post_node)

2026-12-06 이 PC 의 최신본을 모음.

| 폴더 | 내용 | 원본 위치 |
|---|---|---|
| `ros2_ws_src/lane_post_nodes` | `lane_post_node.cpp`, 후보정 `lane_postcorr.hpp` (직선/곡선 판정 · C0 처리), 생성 C++ `gen/`, 후보정 m (`matlab/`), `tools/replay_and_record_post.py` | `~/ros2_ws/src/lane_post_nodes` |
| `ros2_ws_src/lane_post_msgs` | `LanePost.msg` | `~/ros2_ws/src/lane_post_msgs` |
| `matlab/` | 후처리 MATLAB (`post/lane_post_entry.m` 등), Coder 스크립트 `codegen_post_ros2.m`, CAN 0x320 검증 m, 실차 시험 기록 md | `~/matlab_9_post` |
| `simulation/` | 차선 신뢰도 · 상태기(Good/Normal/Bad) 시뮬레이션 (lane_post_node 까지), 상태기 ver01 · ver02 코드 · MATLAB 뷰어 · 확정본 ver02_4 조건 CSV · 상태도 | `~/Desktop/lane_pose_simulation` |

`simulation/` 은 코드와 작은 결과만: 기록 pkl (`base*/`, `scen*/`, `sim*/`, `vcan/`), RGB 영상, 시나리오 이미지, 영상 avi, `.so` 는 빠짐 (용량).
상태기 확정본: `simulation/결과/상태기_ver02/20261203_2339_표준데이터전체_ver02_4/` (상태별_조건_ver02_4.csv · 상태도_ver02_4.png), 코드 `simulation/state_machine_ver02/lane_state_machine_ver02_4.py`.
C++ 공유 라이브러리는 `simulation/lib/*.cpp` 에서 다시 빌드 (`결과/상태기_ver01/python_ver01/lib_build.sh` 참고).
