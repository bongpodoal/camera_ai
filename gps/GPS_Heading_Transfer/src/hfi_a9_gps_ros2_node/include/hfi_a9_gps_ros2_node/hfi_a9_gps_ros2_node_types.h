//
// Academic License - for use in teaching, academic research, and meeting
// course requirements at degree granting institutions only.  Not for
// government, commercial, or other organizational use.
// File: hfi_a9_gps_ros2_node_types.h
//
// MATLAB Coder version            : 26.2
// C/C++ source code generated on  : 2026-11-12 22:44:20
//

#ifndef HFI_A9_GPS_ROS2_NODE_TYPES_H
#define HFI_A9_GPS_ROS2_NODE_TYPES_H

// Include Files
#include "rtwtypes.h"
#include "coder_array.h"

// Type Definitions
struct struct_T {
  double sec;
  double nsec;
};

struct builtin_interfaces_TimeStruct_T {
  char MessageType[23];
  int sec;
  unsigned int nanosec;
};

struct sensor_msgs_NavSatStatusStruct_T {
  char MessageType[24];
  signed char STATUS_UNKNOWN;
  signed char STATUS_NO_FIX;
  signed char STATUS_FIX;
  signed char STATUS_SBAS_FIX;
  signed char STATUS_GBAS_FIX;
  signed char status;
  unsigned short SERVICE_UNKNOWN;
  unsigned short SERVICE_GPS;
  unsigned short SERVICE_GLONASS;
  unsigned short SERVICE_COMPASS;
  unsigned short SERVICE_GALILEO;
  unsigned short service;
};

struct geometry_msgs_PointStruct_T {
  char MessageType[19];
  double x;
  double y;
  double z;
};

struct geometry_msgs_QuaternionStruct_T {
  char MessageType[24];
  double x;
  double y;
  double z;
  double w;
};

struct geometry_msgs_PoseStruct_T {
  char MessageType[18];
  geometry_msgs_PointStruct_T position;
  geometry_msgs_QuaternionStruct_T orientation;
};

struct std_msgs_HeaderStruct_T {
  char MessageType[15];
  builtin_interfaces_TimeStruct_T stamp;
  coder::array<char, 2U> frame_id;
};

struct hfi_a9_heading_msgs_GnssAuxStruct_T {
  char MessageType[27];
  std_msgs_HeaderStruct_T header;
  bool rtk_status_valid;
  unsigned char rtk_status;
  bool signed_speed_valid;
  double signed_speed_mps;
};

struct sensor_msgs_NavSatFixStruct_T {
  char MessageType[21];
  std_msgs_HeaderStruct_T header;
  sensor_msgs_NavSatStatusStruct_T status;
  double latitude;
  double longitude;
  double altitude;
  double position_covariance[9];
  unsigned char COVARIANCE_TYPE_UNKNOWN;
  unsigned char COVARIANCE_TYPE_APPROXIMATED;
  unsigned char COVARIANCE_TYPE_DIAGONAL_KNOWN;
  unsigned char COVARIANCE_TYPE_KNOWN;
  unsigned char position_covariance_type;
};

struct hfi_a9_heading_msgs_GnssCourseStruct_T {
  char MessageType[30];
  std_msgs_HeaderStruct_T header;
  builtin_interfaces_TimeStruct_T measurement_stamp;
  unsigned int sequence;
  double heading_rad;
  double variance_rad2;
  double ground_speed_mps;
  double baseline_m;
  signed char fix_status;
  bool valid;
  bool rtk_confirmed;
  unsigned short status_code;
};

struct hfi_a9_heading_msgs_HeadingStruct_T {
  char MessageType[27];
  unsigned char SOURCE_IMU_ONLY;
  unsigned char SOURCE_GPS_ONLY;
  unsigned char SOURCE_IMU_GPS;
  std_msgs_HeaderStruct_T header;
  double heading_rad;
  double display_heading_deg;
  double variance_rad2;
  double bias_z_rad_s;
  bool bias_updating;
  bool valid;
  unsigned char source;
  unsigned short status_code;
};

struct halla_waypoint_msgs_ExternalHeadingStruct_T {
  char MessageType[35];
  std_msgs_HeaderStruct_T header;
  double yaw_rad;
  bool valid;
};

struct geometry_msgs_PoseStampedStruct_T {
  char MessageType[25];
  std_msgs_HeaderStruct_T header;
  geometry_msgs_PoseStruct_T pose;
};

struct hfi_a9_heading_msgs_HeadingStatusStruct_T {
  char MessageType[33];
  unsigned char NODE_IMU;
  unsigned char NODE_GPS;
  unsigned char NODE_IMU_GPS;
  unsigned char LEVEL_OK;
  unsigned char LEVEL_WARN;
  unsigned char LEVEL_ERROR;
  unsigned char LEVEL_STALE;
  std_msgs_HeaderStruct_T header;
  unsigned char node_id;
  unsigned char level;
  unsigned short status_code;
  bool calibrated;
  bool imu_available;
  bool gnss_available;
  double heading_std_rad;
  unsigned int sample_count;
  unsigned int accepted_count;
  unsigned int rejected_count;
};

#endif
//
// File trailer for hfi_a9_gps_ros2_node_types.h
//
// [EOF]
//
