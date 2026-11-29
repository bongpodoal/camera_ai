# halla_ws — 한라 GPS 공유본에서 고친 파일만

원본: 한라 공유본 `Halla_ROS2_GPS_RTK_FUSED_RVIZ_CANFD_공유본_20261129` (전체는 여기 없음).
카메라 PC 에서는 `~/halla_ws` 에 공유본 전체를 복사·빌드하고 아래 파일만 고쳤다. 같은 경로에 덮어쓰면 된다.
원본과의 차이 전체: `changes_vs_shared_20261129.patch` (`patch -p1` 로 적용, 공유본 루트에서).

| 파일 | 바꾼 것 |
|---|---|
| `src/fma_aurix_bridge/fma_aurix_bridge/bridge_node.py`, `scheduler.py`, `launch/aurix_bridge.launch.py` | `tx_channels` 파라미터: 송신할 채널만 고름 (기본 6개 그대로) |
| `src/f9p_bringup/launch/fused_gps_canfd_active_lift_test.launch.py` | `tx_channels` 기본 `waypoint` = 0x321 만 송신 (0x320 은 차선 노드) |
| `src/f9p_bringup/f9p_bringup/rviz_destination_gate.py` | 목적지까지 경로(노란 선): 시작점 = 현재 WP → GPS 최근접 WP → WP1, 라벨에 구간·길이 |
| `src/f9p_bringup/config/fused_satellite.rviz` | 지나온 경로(Driven GPS Trail) 끔 |
| `rviz_view.sh` (새 파일) | CAN 송신 없이 RViz 목적지·경로 보기만 띄움 |

빌드: `colcon build --symlink-install` (f9p_bringup 은 apt `ros-humble-ublox`·`ros-humble-nmea-msgs`·`python3-pandas` 필요). 위성지도 플러그인은 `~/FMA_ws` 의 rviz_satellite.
실행은 `../ros2_ws/run_live.sh` (`GPS_MODE=halla`) 가 띄운다.
