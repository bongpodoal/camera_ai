# gps — GPS 관련 스크립트 · ROS2 노드

2026-12-06 모음.

| 폴더 | 내용 | 원본 위치 |
|---|---|---|
| `GPS_Heading_Transfer/` | 한라 GPS 수신 · NTRIP · HFI-A9 헤딩 노드 (`hfi_a9_gps_ros2_node` → `/heading/gps_only_pose`), `run_heading.sh`, `run_gps.sh` | `~/Desktop/실차_GPS노드_통합_20261203.zip` |
| `halla_ws/` | 한라 F9P 작업공간 (`f9p_bringup`, `fma_adas_*`, `fma_aurix_bridge`, `gps_waypoint_tracker_ros2`), 패치 노트, 참조 지도 | `~/halla_ws` |
| `ros2_nodes/lane_ego_nodes` | `/navpvt`·`/heading/gps_only_pose`·휠 속도 → `/ego/yaw`·`/ego/speed` (lane_state_node 입력) | `~/ros2_ws/src/lane_ego_nodes` |
| `ros2_nodes/gps_waypoint_tracker_ros2`, `gps_waypoint_ngii_stanley` | GPS 웨이포인트 추종 (NGII NTRIP · Stanley) | `~/ros2_ws/src` |
| `scripts/` | `gps_only_start.sh`, `gps_fix_check.py` | `~/car_setup` |

NTRIP 계정은 코드에 없음 — 환경변수(`NTRIP_USERNAME`/`NTRIP_PASSWORD`, `NGII_ID`/`NGII_PW`, `HALLA_NTRIP_*`) 또는 `~/car_setup/ntrip.env`(권한 600, 저장소 제외)로 넣음.
`halla_ws` · GPS 패키지는 `real_car_workspaces/` 에도 같은 것이 있음 (작업공간 통째 보관용).
