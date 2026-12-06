//
// Academic License - for use in teaching, academic research, and meeting
// course requirements at degree granting institutions only.  Not for
// government, commercial, or other organizational use.
// File: hfi_a9_heading_msgs_GnssCourseStruct.cpp
//
// MATLAB Coder version            : 26.2
// C/C++ source code generated on  : 2026-11-12 22:44:20
//

// Include Files
#include "hfi_a9_heading_msgs_GnssCourseStruct.h"
#include "builtin_interfaces_TimeStruct.h"
#include "hfi_a9_gps_ros2_node_types.h"
#include "rt_nonfinite.h"
#include "std_msgs_HeaderStruct.h"

// Function Definitions
//
// Message struct definition for hfi_a9_heading_msgs/GnssCourse
//
// Arguments    : hfi_a9_heading_msgs_GnssCourseStruct_T &msg
// Return Type  : void
//
void hfi_a9_heading_msgs_GnssCourseStruct(
    hfi_a9_heading_msgs_GnssCourseStruct_T &msg)
{
  static const char b_cv[30]{'h', 'f', 'i', '_', 'a', '9', '_', 'h', 'e', 'a',
                             'd', 'i', 'n', 'g', '_', 'm', 's', 'g', 's', '/',
                             'G', 'n', 's', 's', 'C', 'o', 'u', 'r', 's', 'e'};
  for (int i{0}; i < 30; i++) {
    msg.MessageType[i] = b_cv[i];
  }
  std_msgs_HeaderStruct(msg.header);
  msg.measurement_stamp = builtin_interfaces_TimeStruct();
  msg.sequence = 0U;
  msg.heading_rad = 0.0;
  msg.variance_rad2 = 0.0;
  msg.ground_speed_mps = 0.0;
  msg.baseline_m = 0.0;
  msg.fix_status = 0;
  msg.valid = false;
  msg.rtk_confirmed = false;
  msg.status_code = 0U;
  //(&msg);
}

//
// File trailer for hfi_a9_heading_msgs_GnssCourseStruct.cpp
//
// [EOF]
//
