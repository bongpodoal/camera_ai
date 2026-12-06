# fma_adas_msgs

ROS 2 interfaces used between perception/planning producers and
`fma_aurix_bridge`.  Producers publish physical units and never build CAN
payloads or rolling counters themselves.

| Message | Purpose |
|---|---|
| `TrajectoryCommand` | Camera `0x320`, WayPoint `0x321`, Parking `0x312`, Avoidance `0x322` |
| `LongitudinalConstraint` | MRM `0x310`, Traffic `0x313` |
| `AurixVehicleFeedback` | decoded AURIX `0x130` |
| `AurixAvoidanceDiagnostic` | decoded AURIX `0x136` |

The source of truth for wire encoding is the active TC275 project's C/H
implementation, not older DBC files.  The retired classic collision channel is
not part of this interface set.
