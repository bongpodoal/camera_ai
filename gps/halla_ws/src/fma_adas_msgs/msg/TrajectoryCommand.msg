# Transport-neutral input for one 32-byte AURIX TRAJ_FD channel.
# Distances are metres, speeds are km/h, and polynomial coefficients describe
# y(x) = c0 + c1*x + c2*x^2 + c3*x^3.

std_msgs/Header header

uint8 FUNCTION_CAMERA=1
uint8 FUNCTION_AVOIDANCE=3
uint8 FUNCTION_PARKING=4
uint8 FUNCTION_WAYPOINT=6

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
uint8 course_segment

float32 c0_m
float32 c1
float32 c2_inv_m
float32 c3_inv_m2

float32 min_speed_kph
float32 max_speed_kph
float32 valid_length_m
uint8 confidence_pct
uint8 context
