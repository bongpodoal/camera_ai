//
// Academic License - for use in teaching, academic research, and meeting
// course requirements at degree granting institutions only.  Not for
// government, commercial, or other organizational use.
// File: hfi_a9_heading_msgs_HeadingStatusStruct.cpp
//
// MATLAB Coder version            : 26.2
// C/C++ source code generated on  : 2026-11-12 22:44:20
//

// Include Files
#include "hfi_a9_heading_msgs_HeadingStatusStruct.h"
#include "hfi_a9_gps_ros2_node_types.h"
#include "rt_nonfinite.h"
#include "std_msgs_HeaderStruct.h"

// Function Definitions
//
// Message struct definition for hfi_a9_heading_msgs/HeadingStatus
//
// Arguments    : hfi_a9_heading_msgs_HeadingStatusStruct_T &msg
// Return Type  : void
//
void hfi_a9_heading_msgs_HeadingStatusStruct(
    hfi_a9_heading_msgs_HeadingStatusStruct_T &msg)
{
  static const char b_cv[33]{'h', 'f', 'i', '_', 'a', '9', '_', 'h', 'e',
                             'a', 'd', 'i', 'n', 'g', '_', 'm', 's', 'g',
                             's', '/', 'H', 'e', 'a', 'd', 'i', 'n', 'g',
                             'S', 't', 'a', 't', 'u', 's'};
  for (int i{0}; i < 33; i++) {
    msg.MessageType[i] = b_cv[i];
  }
  msg.NODE_IMU = 1U;
  msg.NODE_GPS = 2U;
  msg.NODE_IMU_GPS = 3U;
  msg.LEVEL_OK = 0U;
  msg.LEVEL_WARN = 1U;
  msg.LEVEL_ERROR = 2U;
  msg.LEVEL_STALE = 3U;
  std_msgs_HeaderStruct(msg.header);
  msg.node_id = 0U;
  msg.level = 0U;
  msg.status_code = 0U;
  msg.calibrated = false;
  msg.imu_available = false;
  msg.gnss_available = false;
  msg.heading_std_rad = 0.0;
  msg.sample_count = 0U;
  msg.accepted_count = 0U;
  msg.rejected_count = 0U;
  //(&msg);
}

//
// File trailer for hfi_a9_heading_msgs_HeadingStatusStruct.cpp
//
// [EOF]
//
