# Decoded TC275 avoidance diagnostic, standard CAN 0x136, DLC 8.

std_msgs/Header header

uint8 RAW_REJECT_NONE=0
uint8 RAW_REJECT_NOT_INITIALIZED=1
uint8 RAW_REJECT_DLC=2
uint8 RAW_REJECT_CRC=3
uint8 RAW_REJECT_VERSION=4
uint8 RAW_REJECT_DUPLICATE=5
uint8 RAW_REJECT_ID=6

uint8 PAYLOAD_REJECT_NONE=0
uint8 PAYLOAD_REJECT_NONFINITE=1
uint8 PAYLOAD_REJECT_COEFFICIENT=2
uint8 PAYLOAD_REJECT_SPEED=3
uint8 PAYLOAD_REJECT_LENGTH=4
uint8 PAYLOAD_REJECT_CONFIDENCE=5
uint8 PAYLOAD_REJECT_HEADER=6
uint8 PAYLOAD_REJECT_STATUS=7

uint8 course_segment
uint8 authority_state
uint8 longitudinal_mode
uint8 raw_reject_reason
uint8 payload_reject_reason
uint8 flags
bool receiver_initialized
bool has_packet
bool payload_valid
bool raw_fresh
bool avoidance_selected
bool mrm_active
uint8 accepted_count_lsb
uint8 rejected_count_lsb
