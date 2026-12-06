uint8 SOURCE_IMU_ONLY=1
uint8 SOURCE_GPS_ONLY=2
uint8 SOURCE_IMU_GPS=3
std_msgs/Header header
# Unwrapped REP-103 yaw, left/CCW positive, rad.
float64 heading_rad
# Unwrapped presentation heading, right positive and left negative, deg.
float64 display_heading_deg
float64 variance_rad2
float64 bias_z_rad_s
bool bias_updating
bool valid
uint8 source
uint16 status_code
