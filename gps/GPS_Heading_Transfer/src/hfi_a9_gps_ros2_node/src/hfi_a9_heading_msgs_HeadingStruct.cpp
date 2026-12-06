//
// Academic License - for use in teaching, academic research, and meeting
// course requirements at degree granting institutions only.  Not for
// government, commercial, or other organizational use.
// File: hfi_a9_heading_msgs_HeadingStruct.cpp
//
// MATLAB Coder version            : 26.2
// C/C++ source code generated on  : 2026-11-12 22:44:20
//

// Include Files
#include "hfi_a9_heading_msgs_HeadingStruct.h"
#include "hfi_a9_gps_ros2_node_types.h"
#include "rt_nonfinite.h"
#include "std_msgs_HeaderStruct.h"

// Function Definitions
//
// Message struct definition for hfi_a9_heading_msgs/Heading
//
// Arguments    : hfi_a9_heading_msgs_HeadingStruct_T &msg
// Return Type  : void
//
void hfi_a9_heading_msgs_HeadingStruct(hfi_a9_heading_msgs_HeadingStruct_T &msg)
{
  static const char b_cv[27]{'h', 'f', 'i', '_', 'a', '9', '_', 'h', 'e',
                             'a', 'd', 'i', 'n', 'g', '_', 'm', 's', 'g',
                             's', '/', 'H', 'e', 'a', 'd', 'i', 'n', 'g'};
  for (int i{0}; i < 27; i++) {
    msg.MessageType[i] = b_cv[i];
  }
  msg.SOURCE_IMU_ONLY = 1U;
  msg.SOURCE_GPS_ONLY = 2U;
  msg.SOURCE_IMU_GPS = 3U;
  std_msgs_HeaderStruct(msg.header);
  msg.heading_rad = 0.0;
  msg.display_heading_deg = 0.0;
  msg.variance_rad2 = 0.0;
  msg.bias_z_rad_s = 0.0;
  msg.bias_updating = false;
  msg.valid = false;
  msg.source = 0U;
  msg.status_code = 0U;
  //(&msg);
}

//
// File trailer for hfi_a9_heading_msgs_HeadingStruct.cpp
//
// [EOF]
//
