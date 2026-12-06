# FUSED 3m Waypoint ROS2 적용 안내

## 변경 범위: 알고리즘 수정 없음

- **새 기본 입력 경로**: `config/waypoints/fused_waypoints_3m.csv` (359개, `latitude,longitude`)
- **변경된 기존 파일**: `launch/gps_waypoint_tracker.launch.py`의 `csv_path` 기본값과 설명 문구만 변경
- **추가 참고 원본**: `route_reference/Halla_FullRoute_3m_Waypoints.csv` (전체 13개 컬럼, 원본 그대로)
- `gps_waypoint_tracker_ros2/gps_waypoint_tracker.py`를 포함한 **모든 주행/제어 알고리즘 코드 무수정**
- Pure Pursuit, C0~C3, 조향 계산, 속도, RTK gate, 최종정지, waypoint 자동시작, 세그먼트 설정 모두 기존과 같음
- 기존 `competition_waypoints_20260826.csv` 및 `waypoints.csv`는 삭제/변경하지 않음
- 이번 FUSED 좌표는 원본의 `Latitude_deg`, `Longitude_deg` 컬럼을 그대로 사용. 좌표 순서 및 갯수 변경 없음
- MATLAB의 359개 3m FUSED 데이터를 기반으로 하며, ROS 노드 내부의 기존 2.8m 최소 거리 정리 로직은 변경하지 않음

## 사용법 (Ubuntu 22.04 / ROS2 Humble)

현재 워크스페이스의 `src/gps_waypoint_tracker_ros2` 기존 폴더를 먼저 백업한 뒤 이 폴더로 교체하세요. 같은 패키지가 2개 있으면 `colcon`에서 중복 패키지 오류가 발생합니다.

```bash
# 예시: ~/halla_ws를 사용 중인 경우
cd ~/halla_ws
source /opt/ros/humble/setup.bash
colcon build --symlink-install --packages-select gps_waypoint_tracker_ros2
source install/setup.bash

# 실제 GNSS 드라이버를 별도로 실행하고 다음 토픽이 들어오는지 확인
ros2 topic echo /gps1/fix --once
ros2 topic echo /navpvt --once

# FUSED 경로로 실행 (launch 기본값 변경됨)
ros2 launch gps_waypoint_tracker_ros2 gps_waypoint_tracker.launch.py enable_plot:=false
```

위 명령은 기존 ROS 노드의 경로 추종 알고리즘을 FUSED 3m 좌표에 적용합니다. `/gps1/fix`(실시간 GPS)와 `/navpvt`(RTK 품질 및 heading) 입력이 기존 알고리즘 조건에 맞아야 활성 경로가 나옵니다. 기본 `enable_rviz:=true`로 RViz에서도 경로/현재 GPS가 보입니다.

기존 다른 경로로 임시 복귀하려면 launch 인자를 재지정하세요.

```bash
ros2 launch gps_waypoint_tracker_ros2 gps_waypoint_tracker.launch.py \
  csv_path:=$(ros2 pkg prefix gps_waypoint_tracker_ros2)/share/gps_waypoint_tracker_ros2/config/waypoints/competition_waypoints_20260826.csv \
  enable_plot:=false
```

**출력/전송 구분**: 이 패키지는 기존대로 `/fma/source/waypoint`에 `fma_adas_msgs/TrajectoryCommand`를 발행합니다. CAN FD `0x321` 실제 송신은 별도 `fma_adas_producers`, `fma_aurix_bridge` 등 기존 외부 시스템의 역할입니다. 이 ZIP만으로 CAN 송신이 자동으로 활성화되지는 않습니다.

**안전 및 시험**: 먼저 구동계 분리 상태에서 `/current_waypoint_index1`, `/waypoint_final_reached`, `/fma/source/waypoint` 및 RViz를 확인하세요. 경로는 출발점과 종료점이 공간적으로 가깝고 기존 코드가 RTK 준비 후 현재 위치에 가장 가까운 지점으로 한 번 스냅하므로, 실차 시작 전에 현재 선택한 Waypoint 인덱스가 의도한 지점인지 확인해야 합니다. 초기 속도는 기존 코드 기본 2 km/h이며 변경하지 않았습니다.

## 데이터 검증 결과

- 원본 359개 좌표, 새 입력 359개 좌표 일치
- 원본 WaypointIndex는 0~358 오름차순
- 위경도 값은 원본 문자열 그대로 유지 (반올림·재보간 없음)
- 원본 CSV 기록상 누적 거리 최종값 약 1,073.689m
- 위경도로 다시 계산한 인접점 거리: 최소 2.690m / 최대 3.010m / 평균 3.003m

## 변경 확인

프로그램 내 조향·제어 코드 `.py`는 원래 ZIP과 바이트 단위로 동일합니다. Launch 기본 CSV 파일명만 교체했습니다.
