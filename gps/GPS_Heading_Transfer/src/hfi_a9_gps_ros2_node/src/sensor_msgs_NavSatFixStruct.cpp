//
// Academic License - for use in teaching, academic research, and meeting
// course requirements at degree granting institutions only.  Not for
// government, commercial, or other organizational use.
// File: sensor_msgs_NavSatFixStruct.cpp
//
// MATLAB Coder version            : 26.2
// C/C++ source code generated on  : 2026-11-12 22:44:20
//

// Include Files
#include "sensor_msgs_NavSatFixStruct.h"
#include "hfi_a9_gps_ros2_node_types.h"
#include "rt_nonfinite.h"
#include "sensor_msgs_NavSatStatusStruct.h"
#include "std_msgs_HeaderStruct.h"
#include <cstring>

// Function Definitions
//
// Message struct definition for sensor_msgs/NavSatFix
//
// Arguments    : sensor_msgs_NavSatFixStruct_T &msg
// Return Type  : void
//
void sensor_msgs_NavSatFixStruct(sensor_msgs_NavSatFixStruct_T &msg)
{
  static const char b_cv[21]{'s', 'e', 'n', 's', 'o', 'r', '_',
                             'm', 's', 'g', 's', '/', 'N', 'a',
                             'v', 'S', 'a', 't', 'F', 'i', 'x'};
  for (int i{0}; i < 21; i++) {
    msg.MessageType[i] = b_cv[i];
  }
  std_msgs_HeaderStruct(msg.header);
  msg.status = sensor_msgs_NavSatStatusStruct();
  msg.latitude = 0.0;
  msg.longitude = 0.0;
  msg.altitude = 0.0;
  std::memset(&msg.position_covariance[0], 0, 9U * sizeof(double));
  msg.COVARIANCE_TYPE_UNKNOWN = 0U;
  msg.COVARIANCE_TYPE_APPROXIMATED = 1U;
  msg.COVARIANCE_TYPE_DIAGONAL_KNOWN = 2U;
  msg.COVARIANCE_TYPE_KNOWN = 3U;
  msg.position_covariance_type = 0U;
  //(&msg);
}

//
// File trailer for sensor_msgs_NavSatFixStruct.cpp
//
// [EOF]
//
