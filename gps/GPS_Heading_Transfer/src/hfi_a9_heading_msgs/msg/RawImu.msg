# Published by the separate HFI-A9 receiver/CRC driver.
std_msgs/Header header
uint32 sensor_tick_us
float64[3] gyro_rad_s
# Native HFI-A9 acceleration units, matching the validated MATLAB data.
float64[3] accel_native
bool timing_valid
