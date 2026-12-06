# 2026-12-01: corrected 363 WP route update

Current route: `WP363_보정_1-45_355-363.csv` copied byte-for-byte into both runtime waypoint CSVs. WP 1–45 follows the synthetic corrected route, WP 46–354 is unchanged, WP 355–363 follows the recorded route to its final coordinate. Zone numbers remain provisional and must be reviewed on site, especially 34–49. Physical CAN active launch remains blocked (`field_verified=false`). Road edges and GPS control logic are unchanged. Historical maps and documentation below may describe older routes.

---

# 한라대학교 ROS2 GPS·RTK·FUSED Waypoint·RViz·CAN FD 공유본

**기준: 2026-11-29 / Ubuntu 22.04 + ROS2 Humble**

이 폴더에는 **ROS2에서 GPS 수신부터 주행명령 CAN FD 송신까지 필요한 코드 5개 패키지**가 포함되어 있습니다. **AURIX TC275 펌웨어는 포함되지 않습니다.** 수신측 TC275에는 별도로 준비한 Segment 9 지원 / Normal·GPS Only 8km/h 속도상한 펌웨어가 적용되어 있어야 합니다.

## 1. 폴더 구성

```text
Halla_ROS2_GPS_RTK_FUSED_RVIZ_CANFD_공유본_20261129/
├── src/
│   ├── f9p_bringup/                 # ZED-F9P, NTRIP/RTCM, 위성지도, Zone, RViz 목적지
│   │   └── config/
│   │       ├── zone_plan.json       # 확정 구간 (WP 1~359)
│   │       ├── road_edges.json      # 기존 GPS 시뮬 GRP 전체 도로망 59개 선분(시각화 전용)
│   │       └── fused_satellite.rviz
│   ├── gps_waypoint_tracker_ros2/   # 원본 GPS 추종 알고리즘, FUSED CSV, RViz
│   ├── fma_adas_msgs/               # CAN용 TrajectoryCommand 메시지
│   ├── fma_adas_producers/          # Waypoint Trajectory Adapter
│   └── fma_aurix_bridge/            # CAN FD BRS 0x321/0x310 등 송신
├── install_rviz_satellite.sh       # 위성지도 RViz 플러그인 설치
├── setup_can0_500k_2m.sh           # SocketCAN FD: 500kbps/2Mbps
├── validate_zone_plan.py           # WP Zone 번호 검증
├── reference_maps/                 # HTML/KML/CSV 사전 검토 자료
└── README.md                       # 이 파일
```

**시뮬레이션 가상 GPS 노드는 포함하지 않았습니다.** `road_edges.json`만 예전 GPS 목적지 시뮬레이션 `src(1).zip`에서 가져와 **실제 RViz에 시각화만** 합니다.

## 2. 현재 확정 설정

| WP 번호(1-based) | 구분 | `0x321` Byte 3 |
|---|---|---:|
| 1~29 | Normal | 0 |
| 30~45 | GPS Only | 8 |
| 46~119 | Normal | 0 |
| 120~160 | Normal 저속 | 9 |
| 161~184 | Normal | 0 |
| 185~203 | GPS Only | 8 |
| 204~224 | Normal | 0 |
| 225~287 | GPS Only | 8 |
| 288~359 | Normal | 0 |

합계 **Normal 220개 / GPS Only 98개 / Normal 저속 41개 = 359개**. Hill(1)은 경로 구간에 배정하지 않았습니다. **GPS Only(8)는 Hill(1)이 아니므로 Hill Drive Boost와 분리**되어 있습니다.

ROS2 GPS 노드의 기본 주행 요청속도는 **2km/h**이며, AURIX 속도 프로파일과는 별개입니다. 연동할 AURIX 펌웨어의 설정: Normal(0)·GPS Only(8)는 곡률 작을 때 8km/h, 클 때 4km/h; Normal 저속(9)은 곡률 작을 때 1km/h, 클 때 0.5km/h로 제한됩니다. **이 펌웨어 코드는 이 배포본에 포함되지 않습니다.**

## 3. 설치 (새 Ubuntu 또는 기존 ~/halla_ws)

기존 `~/halla_ws/src`에 같은 이름의 패키지가 있다면 **백업 후 교체**하세요. 폴더를 중복으로 중첩하지 마세요. 터미널 예:

```bash
# 내려받은 ZIP을 원하는 폴더에 압축 해제하고, 압축 해제된 공유본 폴더로 이동
cd ~/다운로드/Halla_ROS2_GPS_RTK_FUSED_RVIZ_CANFD_공유본_20261129

# 기존 동일 패키지 백업/정리 후 복사
mkdir -p ~/halla_ws/src
cp -a src/. ~/halla_ws/src/
cp -a install_rviz_satellite.sh setup_can0_500k_2m.sh validate_zone_plan.py ~/halla_ws/

source /opt/ros/humble/setup.bash
cd ~/halla_ws
bash install_rviz_satellite.sh
python3 validate_zone_plan.py

# 필요 시 먼저 누락된 시스템 의존성 설치
# rosdep install --from-paths src --ignore-src -r -y

colcon build --symlink-install --packages-select \
  fma_adas_msgs f9p_bringup gps_waypoint_tracker_ros2 \
  fma_adas_producers fma_aurix_bridge
source install/setup.bash
```

**필수 환경:** ROS2 Humble, `ublox_gps` 및 `ublox_msgs`, python3-serial, CAN 도구(can-utils, iproute2), RViz2 및 `rviz_satellite` 플러그인. `install_rviz_satellite.sh`는 설치 명령을 담고 있으며 **스크립트를 공유했다고 플러그인이 자동 설치되는 것은 아닙니다.** 설치 실패 시 해당 컴퓨터의 패키지 저장소/플러그인 빌드를 확인해야 합니다.

기존 `~/ros2_ws` 등에서 동일 패키지를 이미 source한 경우 colcon underlay override 경고가 발생할 수 있습니다. 가능하면 **새 터미널에서** `/opt/ros/humble/setup.bash` → `~/halla_ws/install/setup.bash`만 순서대로 source하고 다음을 확인하세요.

```bash
ros2 pkg prefix f9p_bringup
ros2 pkg prefix fma_aurix_bridge
```

모두 `~/halla_ws/install/...`을 가리켜야 합니다.

## 4. GPS 없이 RViz 위성지도 및 도로망 확인 (CAN 송신 없음)

```bash
source /opt/ros/humble/setup.bash
source ~/halla_ws/install/setup.bash
ros2 launch f9p_bringup fused_gps_waypoints.launch.py \
  enable_gps_driver:=false enable_ntrip:=false \
  enable_rviz:=true enable_plot:=false
```

**표시 내용:** 위성지도 + 예전 시뮬에서 추출한 **GRP 전체 도로망 59개 회색이 아닌 파란색 1.50m 선**. FUSED **전체 경로선·Waypoint 번호는 숨김**. 빨간 현재 GPS 위치와 지나온 궤적은 **실제 GPS 수신 후** 나타납니다. RViz는 저장된 화면 구성으로 자동 실행되도록 설정했습니다. 플러그인 및 타일 서버 인터넷 연결이 필요합니다.

## 5. 실 GPS·RTK + RViz (CAN 송신 없음)

**NTRIP 계정/비밀번호는 ZIP에 포함되어 있지 않습니다.** NGII 서버/Mountpoint 기본값은 있지만, 정확한 장비 포트와 계정정보를 실제 컴퓨터에 맞추어 설정해야 합니다. 터미널에서:

```bash
read -rp 'NTRIP ID: ' NTRIP_USERNAME
read -rsp 'NTRIP Password: ' NTRIP_PASSWORD; echo
export NTRIP_USERNAME NTRIP_PASSWORD

source /opt/ros/humble/setup.bash
source ~/halla_ws/install/setup.bash
ros2 launch f9p_bringup fused_gps_waypoints.launch.py \
  enable_gps_driver:=true enable_ntrip:=true \
  enable_rviz:=true enable_plot:=false
```

```bash
ros2 topic echo /gps1/fix --once
ros2 topic echo /navpvt --once
ros2 topic echo /current_waypoint_index1 --once
```

`/gps1/fix`는 실 F9P GPS, `/navpvt`는 RTK 상태·Heading용입니다. **`/jigu/satellite/anchor_fix`는 지도 기준 좌표를 유지하기 위한 고정 지리기준 메시지**이며, 실 GPS 수신 토픽이 아닙니다.

GPS USB 포트 및 UART1 RTCM 포트 기본값은 과거 사용 환경을 기준으로 지정되어 있습니다. 실제 장치 경로는 다음에서 확인하세요: `ls -l /dev/serial/by-id/`.

## 6. RViz 목적지 선택과 남은 주행 경로

RViz 상단 **Publish Point** 도구로 도로를 클릭하면 클릭 지점에서 가장 가까운 **FUSED 359개 WP 중 하나**를 목적지로 지정합니다. 그 점이 FUSED WP에서 **6m 이상 떨어지면 거부**합니다. 현재 추종 WP보다 뒤쪽 목적지도 거부합니다.

선택한 목적지는 녹색 마커로, 현재 추종 인덱스부터 목적지까지의 **남은 FUSED 주행 구간만 노란색 1.50m 선**으로 표시합니다. 실제 GPS가 없거나 현재 WP 인덱스가 아직 없다면 남은 노란 경로가 보이지 않을 수 있습니다. **전체 GRP 도로망에서 자유 경로 탐색을 수행하는 기능은 아닙니다.** 기존 Pure Pursuit / C0~C3 계산 소스는 변경하지 않았습니다.

목적지 도착 **0.8m** 조건과 추종 인덱스 검사를 거쳐 `rviz_destination_gate`가 GPS 명령을 비활성화하고 MRM 정지를 요청합니다. AURIX의 실제 정지 반응은 별도로 시험해야 합니다.

상태 확인:

```bash
ros2 topic echo /jigu/destination/status --once
ros2 topic echo /jigu/destination/waypoint_number --once
ros2 topic echo /jigu/destination/reached --once
```

## 7. 실제 CAN FD `can0` 송신 (구동계 고정 시험)

**차량을 확실히 고정하고 물리적 E-STOP이 준비된 상태에서만 진행하세요.** 수신측 AURIX에 Segment 9를 지원하는 펌웨어가 적용되어 있어야 합니다. GPS·RTK·Heading의 기존 안전 검사는 유지됩니다.

```bash
source /opt/ros/humble/setup.bash
source ~/halla_ws/install/setup.bash
cd ~/halla_ws
sudo bash setup_can0_500k_2m.sh
```

NTRIP 환경변수가 설정된 **같은 터미널에서** 송신 노드를 실행합니다:

```bash
ros2 launch f9p_bringup fused_gps_canfd_active_lift_test.launch.py \
  can_interface:=can0 enable_ntrip:=true \
  enable_gps_driver:=true enable_rviz:=true enable_plot:=false
```

위 전용 launch에서만 `dry_run=false`, `start_armed=true`, Adapter `armed=true`로 오버라이드합니다. **목적지가 지정되지 않았거나 RTK·GPS/제어 데이터가 유효하지 않으면 ACTIVE를 허용하지 않고 정지 요청을 발행**하도록 별도 게이트가 연결되어 있습니다. 다만 실물 CAN 송신 및 AURIX 제어권 적용은 여기서 시험하지 못했습니다.

모니터링(새 터미널):

```bash
candump -L can0,321:7FF
ros2 topic echo /fma/aurix_bridge/status --once
```

유효 ACTIVE `0x321`에서 **Byte0=`0xDE`, Byte2=`0x02`, Byte3=Zone(0/8/9)**을 확인할 수 있습니다. 실제 CAN 인터페이스가 정상 인식되는지 `ip -details link show can0`로 먼저 확인하세요.

**정지/송신 해제:**

```bash
ros2 service call /fma/aurix_bridge/arm std_srvs/srv/SetBool '{data: false}'
```

그 후 노드를 `Ctrl+C`로 종료하세요. **소프트웨어 해제만을 비상정지 수단으로 사용하면 안 됩니다.**

## 8. 변경사항 및 검증 범위

- ROS 기존 `gps_waypoint_tracker.py`: **최초 사용자 ZIP과 SHA256 동일**. Pure Pursuit, C0~C3 계산은 수정하지 않았습니다.
- FUSED CSV 359개를 추종 입력으로 지정, Zone 범위 30~45, 120~160, 185~203, 225~287 설정.
- ROS용 GPS 드라이버/NTRIP 구성, CAN FD Bridge/Adapter, RViz AerialMap 프리셋과 목적지 선택 노드 포함.
- 예전 시뮬에서 **`road_edges.json`의 59개 실제 GRP 도로 연결선**만 복사하여 GPS FUSED 맵 좌표로 변환해 표시. 가상 GPS 실행 없음.
- RViz: FUSED 전체 경로선/점/목표 번호 숨김, 전체 도로망 파란색 1.50m, 남은 주행 구간 노란색 1.50m.
- Zone 0/8/9. Hill(1)은 Zone 설정 없음. 목적지 없는 상태에서 별도 MRM Segment 5는 가능합니다.

**정적 검증 범위:** CSV 359개, 도로 59개, Zone 경계, Python 구문검사 및 관련 Python 단위 테스트. **미검증:** 실제 Ubuntu에서 전체 ROS2 빌드·RViz 위성지도 타일 렌더링·F9P RTK·Kvaser CAN FD·AURIX 수신 및 물리 제어. 사용자 컴퓨터에서 기존 ROS2 5개 패키지 빌드가 성공한 적은 있으나, 이번 도로망 표시 변경을 포함한 공유본의 실제 장비 통합 시험은 별도로 필요합니다.
