# GPS 단독 헤딩 전달 패키지

Ubuntu 22.04 / ROS 2 Humble 기준. 기존 MATLAB Coder C++ 노드를 유지하고 헤딩 계산 조건만 변경했습니다. MATLAB 설치는 빌드에 필요하지 않습니다. 원본 소스의 Academic License 고지를 유지했으며 교육·학술 연구 범위 외 사용 및 재배포 권한은 전달 전에 확인하세요.

## 1. 설치할 것
- Ubuntu 22.04, ROS 2 Humble (ROS Base 이상), 인터넷 연결
- ROS 공식 설치 안내: https://docs.ros.org/en/humble/Installation/Ubuntu-Install-Debs.html (공식 안내에 따라 apt 저장소를 먼저 설정하고 ros-humble-ros-base 설치)
- C++ 컴파일러, colcon, rosdep, pyserial, ROS 메시지 빌드 도구: 아래 스크립트로 설치
- USB GNSS 수신기 (NMEA GGA 출력 활성화, 기본 115200 baud), RTK 사용 시 별도 NTRIP 계정/서버 정보

압축 해제 후 터미널에서:
```bash
cd GPS_Heading_Transfer
bash install_build.sh
```
기존 ROS 작업공간과 분리된 독립 워크스페이스로 빌드합니다. 이미 동일 패키지를 빌드한 다른 워크스페이스를 source한 터미널은 피하세요.

## 2. GPS 연결 및 실행
USB 연결 후 `ls -l /dev/ttyACM* /dev/ttyUSB*`로 포트를 확인합니다. 권한 오류 발생 시 `sudo usermod -aG dialout "$USER"` 실행 후 로그아웃/로그인합니다. 실제 장치의 baudrate와 GGA 출력 주기를 확인하세요(10Hz 권장).

터미널 1 (이 폴더에서):
```bash
bash run_gps.sh /dev/ttyACM0 115200
```
터미널 2 (이 폴더에서):
```bash
bash run_heading.sh
```
터미널 3 (이 폴더에서):
```bash
source /opt/ros/humble/setup.bash
source install/setup.bash
ros2 topic echo /heading/gps_only
```
`valid: true`, `source: 2`, `status_code: 0`일 때만 헤딩 사용. GPS를 고정된 직선 방향으로 충분히 이동시키세요. 종료는 각 터미널 Ctrl+C.

기존 GPS 드라이버가 /gps1/fix를 발행한다면 터미널 1은 생략합니다. GPS 입력 이름이 다르면 예: `bash run_heading.sh --ros-args -r /gps1/fix:=/fix`. 동일 USB 포트를 두 노드가 열지 않도록 하세요. 두 PC 간 ROS 통신 시 동일 ROS_DOMAIN_ID, 네트워크 및 DDS discovery 설정을 확인하세요.

## 3. RTK/NTRIP (선택)
기본 GPS 수신 대신 아래 명령 사용. 실제 caster 정보 및 계정을 본인 환경에 맞춰 입력합니다. 계정은 파일에 포함하지 않았습니다.
```bash
source /opt/ros/humble/setup.bash
source install/setup.bash
read -rp 'NTRIP username: ' HALLA_NTRIP_USER
read -rsp 'NTRIP password: ' HALLA_NTRIP_PASSWORD; echo
export HALLA_NTRIP_USER HALLA_NTRIP_PASSWORD
ros2 launch halla_gps_ntrip gps_ntrip.launch.py port:=/dev/ttyACM0 baudrate:=115200 caster_host:=YOUR_CASTER_HOST caster_port:=2101 mountpoint:=FKP-RTCM31
```
서버에 따라 mountpoint와 TLS 설정 변경. RTK 상태 확인: `ros2 topic echo /gps1/quality --qos-reliability best_effort` (GGA fix_quality 4=RTK fixed, 5=float). 기존 수신기는 /gps1/aux를 발행하지 않으므로 /heading/gnss_course의 rtk_confirmed는 실제 RTK 상태와 별개로 false일 수 있습니다.

## 4. 토픽과 헤딩 좌표계
| 토픽 | 타입 | 용도 |
|---|---|---|
| /gps1/fix | sensor_msgs/msg/NavSatFix | 필수 GPS 입력, 유효하고 증가하는 header.stamp 필요 |
| /gps1/aux | hfi_a9_heading_msgs/msg/GnssAux | 선택 입력, 없이도 동작 |
| /heading/gps_only | hfi_a9_heading_msgs/msg/Heading | 주 출력, heading_rad, display_heading_deg, valid |
| /heading/gnss_course | hfi_a9_heading_msgs/msg/GnssCourse | baseline_m, ground_speed_mps, valid |
| /vehicle/local_heading_rad | halla_waypoint_msgs/msg/ExternalHeading | yaw_rad 및 valid (best effort 구독 권장) |
| /heading/gps_only_pose | geometry_msgs/msg/PoseStamped | 유효 헤딩 시각화 |
| /heading/status | hfi_a9_heading_msgs/msg/HeadingStatus | 상태 |

heading_rad: ENU 기준 동=0, 북=+π/2, 서=±π, 남=-π/2, 반시계 양수. display_heading_deg는 -heading_rad*180/π (동=0, 시계 양수), 일반 북=0 방위각이 아님. 북 기준 시계 방향 방위각이 필요하면 `(90 - heading_rad*180/pi) % 360` 사용. 값은 차량 자세가 아니라 이동 방향이며 후진 시 차량 전방과 다를 수 있습니다. 유효 여부와 메시지 최신성을 수신 측에서 확인하세요. GPS가 끊기면 새 헤딩도 오지 않을 수 있습니다. 같은 출력 토픽을 발행하는 다른 헤딩 노드와 동시에 실행하지 마세요.

## 5. 변경 조건 및 제한
수정 파일: src/hfi_a9_gps_ros2_node/src/hfi_gps_step.cpp
- 위치 비교 기준 4.0 → 2.0초. 기존 허용 오차 0.75초 유지. 이전 샘플 선택 방식상 실제 비교 간격은 2.0~2.75초.
- 최소 이동거리 3.0 → 0.25m.
- 최소 속도 0.5m/s → 0.5km/h = 0.1388888889m/s.
- 세 조건은 AND. 정확히 2초에서 0.5km/h로 이동하면 약 0.278m이므로 거리 및 속도 조건을 충족합니다. 속도는 GPS 직선 변위/시간으로 계산하므로 위치 오차나 곡선 주행에서는 달라질 수 있습니다.
- 2초는 비교 기준이지 출력 주기가 아님. GPS 수신 시마다 계산 가능.
- 정지, GPS 오차, 저속, 곡선 구간에서 방향 신뢰도 저하. RTK fixed 권장. 실제 장비에서 검증 전 제어 입력으로 사용하지 말 것.
- 기존 GPS jump, 비정상 timestamp, 최대 속도, 선택적 후진 거부 조건 유지.

## 6. 문제 확인
```bash
ros2 topic hz /gps1/fix
ros2 topic echo /gps1/fix --qos-reliability best_effort
ros2 topic echo /heading/gnss_course
ros2 topic info /heading/gps_only -v
```
status_code: 0 정상, 1 이력 부족, 2 GPS fix 무효, 4 후진 보조정보 감지, 5 좌표 NaN/Inf, 6 범위 오류, 7 타임스탬프 역전/중복, 8 위치 점프, 9 비교 간격 초과, 10 이동거리 부족, 11 속도 부족, 12 최대속도 초과.

## 7. 검증 범위
`bash tests/run_core_test.sh`로 ROS 없이 C++ 계산 함수 검증 가능. 제공본에서 테스트 통과(2초 비교, 0.25m 미만 거부, 거리 충족 후 0.5km/h 미만 속도 거부, 0.5km/h 부근 통과, 간격 초과 거부, 정지 거부). ROS 전체 빌드와 실제 GNSS 연결은 제작 환경에 ROS가 없어 미검증입니다. 전달받은 PC에서 install_build.sh 및 실외 직선 주행 시험을 수행하세요.
