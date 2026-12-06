"""Protocol helpers for the final AURIX TC275 AckermannCommand frame.

Matches the compiled AURIX sources:
- Can_SpeedTx.h / Can_SpeedTx.c
- CCU6_PWM_Generation.h

CAN 0x300, standard ID, DLC 8, little-endian:
  byte 0..1: target speed [0.01 km/h], unsigned, 0..400
  byte 2..3: target steering [0.1 deg], signed, +LEFT / -RIGHT
  byte 4..5: redundant steering pulse [us]
  byte 6:    rolling command sequence
  byte 7:    0xA0 signature | bit0 enable
"""

import struct

CAN_FRAME_FORMAT = '=IB3x8s'
CAN_FRAME_SIZE = struct.calcsize(CAN_FRAME_FORMAT)

PC_COMMAND_SIGNATURE = 0xA0
PC_COMMAND_ENABLE_MASK = 0x01
MAX_SPEED_KPH = 4.0
MAX_STEERING_DEG = 27.0
STEERING_LEFT_US = 1110
STEERING_CENTER_US = 1660
STEERING_RIGHT_US = 1900


def clamp(value: float, minimum: float, maximum: float) -> float:
    return max(minimum, min(maximum, value))


def steering_x10_to_pulse_us(steering_x10: int) -> int:
    """Replicate CanSpeedTx_PcCommandExpectedPulseUs() exactly."""
    steering_x10 = int(clamp(steering_x10, -270, 270))

    if steering_x10 >= 0:
        magnitude = steering_x10
        span = STEERING_CENTER_US - STEERING_LEFT_US
        offset = (magnitude * span + 135) // 270
        return STEERING_CENTER_US - offset

    magnitude = -steering_x10
    span = STEERING_RIGHT_US - STEERING_CENTER_US
    offset = (magnitude * span + 135) // 270
    return STEERING_CENTER_US + offset


def steering_deg_to_pulse_us(steering_deg: float) -> int:
    steering_x10 = round(clamp(steering_deg, -MAX_STEERING_DEG, MAX_STEERING_DEG) * 10.0)
    return steering_x10_to_pulse_us(steering_x10)


def build_pc_command_payload(
    steering_deg: float,
    speed_kph: float,
    enable: bool,
    sequence: int,
) -> bytes:
    """Build one payload accepted by the final AURIX validation logic."""
    if enable:
        speed_x100 = round(clamp(speed_kph, 0.0, MAX_SPEED_KPH) * 100.0)
        steering_x10 = round(
            clamp(steering_deg, -MAX_STEERING_DEG, MAX_STEERING_DEG) * 10.0
        )
        pulse_us = steering_x10_to_pulse_us(steering_x10)
        flags = PC_COMMAND_SIGNATURE | PC_COMMAND_ENABLE_MASK
    else:
        # Disabled packets are valid only when speed=0, angle=0 and pulse=center.
        speed_x100 = 0
        steering_x10 = 0
        pulse_us = STEERING_CENTER_US
        flags = PC_COMMAND_SIGNATURE

    return struct.pack(
        '<HhHBB',
        int(speed_x100),
        int(steering_x10),
        int(pulse_us),
        int(sequence) & 0xFF,
        flags,
    )


def build_socketcan_frame(can_id: int, payload: bytes) -> bytes:
    if len(payload) != 8:
        raise ValueError(f'Classic CAN payload must be 8 bytes, got {len(payload)}')

    standard_can_id = int(can_id) & 0x7FF
    return struct.pack(CAN_FRAME_FORMAT, standard_can_id, 8, payload)
