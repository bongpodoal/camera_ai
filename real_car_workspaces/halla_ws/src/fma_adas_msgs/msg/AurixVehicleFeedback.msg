# Decoded TC275 SensorFeedback, standard CAN 0x130, DLC 8.

std_msgs/Header header
float32 speed_kph
float32 steering_angle_deg
uint16 steering_adc_raw
uint8 sequence
uint8 flags
bool speed_valid
bool steering_valid
bool pc_control_active
bool estop_active
