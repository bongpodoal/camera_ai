# fma_aurix_bridge

This package replaces the Windows-app CAN path with one ROS 2 owner for the
GPS-driving subset of the active TC275 eight-input project.
The current AURIX C/H source is authoritative; older DBC files and the retired
classic collision frame are not.

## Safety behaviour

- Startup is `dry_run: true` and `start_armed: false`.
- Disarmed, missing, or stale sources produce a continuing disabled heartbeat.
- Arming first sends the configured number of disabled prime frames on **each**
  CAN ID.  A sequence advances only after a successful send.
- Any transport exception disarms the scheduler.
- The retired classic collision identifier is rejected by both codec and transport.
- Active Traffic inputs, including GREEN during a producer-controlled release
  ramp, stay active until the producer explicitly publishes Completed or
  Inactive. Active MRM always encodes zero speed as raw `0x0A,0x0A`.

Hardware transmit therefore requires both explicit choices:

```bash
ros2 launch fma_aurix_bridge aurix_bridge.launch.py \
  dry_run:=false start_armed:=false can_interface:=can0
ros2 service call /fma/aurix_bridge/arm std_srvs/srv/SetBool "{data: true}"
```

The bridge does not configure bit timing.  Configure the host interface for
standard-ID CAN-FD, 500 kbit/s nominal, 2 Mbit/s data, then verify the physical
bus before setting `dry_run:=false`.

## ROS input contract

| Topic | Message | CAN | Transport | AURIX function |
|---|---|---:|---|---:|
| `/fma/adas/camera` | `TrajectoryCommand` | `0x320` | FD 32 B + BRS | 1 |
| `/fma/adas/waypoint` | `TrajectoryCommand` | `0x321` | FD 32 B + BRS | 6 |
| `/fma/adas/parking` | `TrajectoryCommand` | `0x312` | FD 32 B + BRS | 4 |
| `/fma/adas/avoidance` | `TrajectoryCommand` | `0x322` | FD 32 B + BRS | 3 |
| `/fma/adas/mrm` | `LongitudinalConstraint` | `0x310` | classic 8 B | 5 |
| `/fma/adas/traffic` | `LongitudinalConstraint` | `0x313` | classic 8 B | 2 |

Parking `0x312` is CAN-FD/DLC 32 in this project.  Classic DLC 8 is stale and
will be rejected by AURIX.  WayPoint `course_segment` must carry the actual
course segment because segments 2 (Traffic), 3 (Avoidance), 4 (T Parking),
5 (MRM), 6 (Parallel Parking), and 7 (Lane Selection) participate in AURIX
entry gating; the ROS bridge itself does not perform segment
arbitration. WayPoint lateral coordinates use positive-right; the other
trajectory channels use positive-left.
(2026-11-30 카메라PC: gps_waypoint_tracker 가 0x321 C0~C3 부호를 뒤집어 보냄 →
0x321 도 카메라 0x320 과 같게 왼쪽 +. 실차에서 GPS 추종이 반대로 꺾여서 바꿈.)

## Wire layout

All frames use 11-bit identifiers and CRC-8 SAE-J1850 (poly `0x1D`, init and
xorout `0xFF`, non-reflected) over CAN-ID high byte, CAN-ID low byte, then the
payload excluding its final CRC byte.

FD bytes are: header, 8-bit sequence, status, course segment, four little-endian
float32 coefficients, signed little-endian min/max speed in km/h x100, unsigned
valid length in cm, confidence, context, three zero reserved bytes, CRC.  Header
bit 7 is version 1; Parking/Avoidance set Atomic.  Enabled requests require both
valid bits, status 2 or 3, length 0.5..12 m (Avoidance max 10 m), confidence
1..100, and a valid speed envelope.  Avoidance maximum is 6 km/h.

Classic bytes are: header, compact min/max speed (`raw*0.1-1.0` km/h), two zero
curvature bytes, context, status in bits 7..5 plus 5-bit sequence, CRC.

Request status values are `0 Inactive`, `1 Ready`, `2 ActiveGood`,
`3 ActiveDegraded`, and `4 Completed`.  Enabled frames accept only 2/3;
disabled frames accept only 0/1/4.  Status 5..7 is never emitted.  Every CAN ID
has its own rolling sequence (8-bit on FD, 5-bit on classic CAN).

Traffic context byte 5 is signal in bits 2..0, selected lane in bits 4..3,
intersection phase in bits 6..5, and StopRequired in bit 7.  The host signal
values are 0 Unknown, 1 Red, 2 Green, 3 Yellow. GREEN is valid while active;
release occurs only when the producer sends a disabled Completed/Inactive
request. Active MRM context may carry producer reason metadata, while every
disabled MRM/Traffic frame is canonicalized to context zero. FD byte 27 is the
producer's channel-specific trajectory context; bytes 28..30 are always zero.

## Feedback and diagnostics

The same socket receives and publishes:

| CAN | ROS output |
|---:|---|
| `0x130` | `/aurix/feedback/vehicle` plus scalar speed, steering, ADC and JSON status topics |
| `0x136` | `/aurix/diagnostics/avoidance` |

Bridge state is published once per second on `/fma/aurix_bridge/status`.

## Build and test

```bash
cd 02_ROS2_WS
colcon build --symlink-install --packages-select fma_adas_msgs fma_aurix_bridge
source install/setup.bash
colcon test --packages-select fma_aurix_bridge
colcon test-result --verbose
```

The pure codec tests also run without ROS:

```bash
PYTHONPATH=src/fma_aurix_bridge python3 -m pytest -q src/fma_aurix_bridge/test
```
