# real_car_workspaces — 실차 시험 작업공간 2개 + 관련 파일

2026-12-06 모음. 빌드 결과(build/install/log)·기록(gps_logs, runtime_logs)·백업은 뺌 → `colcon build` 로 다시 빌드.

| 폴더 | 내용 | 원본 위치 |
|---|---|---|
| `ros2_ws/` | 차선 작업공간: `run_live.sh`(실차 주행) · `run_realtest*.sh` · `run_can_*.sh` · `aurix_start/stop.sh` · `pkg_scripts/` · `tools/` · `maps/`, `src/` = lane_* 패키지(cam·cand·state·post·can_tx·ego·msgs) + gps_waypoint_* + aurix_ros2_nav | `~/ros2_ws` |
| `halla_ws/` | 한라 GPS 작업공간 (`run_live.sh` 의 GPS_MODE=halla 가 사용) | `~/halla_ws` |
| `car_setup/` | 실차 실행 스크립트: `live_params.sh`(설정값) · `drive_start.sh` → `~/ros2_ws/run_live.sh` · `std_start.sh` · `gps_only_start.sh` · `can0_up.sh` · 실전 테스트 로그 | `~/car_setup` |

`ros2_ws/src` 에서 뺀 것: `Camera/`(depthai-core 등 외부 SDK 685 MB), `depthai_ros_*`(Camera 안 링크), `rplidar_ros`, 라이다 주차 패키지 — 차선 실차 시험과 무관하거나 외부 코드.
실차 PC 경로 가정: `~/ros2_ws`, `~/halla_ws`, `~/car_setup`, `~/Desktop/GPS_Heading_Transfer` (→ 저장소 `gps/GPS_Heading_Transfer`).
