# Transport-neutral input for the classic-CAN MRM and Traffic channels.

std_msgs/Header header

uint8 FUNCTION_TRAFFIC=2
uint8 FUNCTION_MRM=5

uint8 REQUEST_INACTIVE=0
uint8 REQUEST_READY=1
uint8 REQUEST_ACTIVE_GOOD=2
uint8 REQUEST_ACTIVE_DEGRADED=3
uint8 REQUEST_COMPLETED=4
uint8 REQUEST_ABORTED=5
uint8 REQUEST_FAULT=6

uint8 function_id
bool enable
uint8 request_status
float32 min_speed_kph
float32 max_speed_kph
uint8 context
