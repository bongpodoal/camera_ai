//
// Academic License - for use in teaching, academic research, and meeting
// course requirements at degree granting institutions only.  Not for
// government, commercial, or other organizational use.
// File: halla_waypoint_msgs_ExternalHeadingStruct.cpp
//
// MATLAB Coder version            : 26.2
// C/C++ source code generated on  : 2026-11-12 22:44:20
//

// Include Files
#include "halla_waypoint_msgs_ExternalHeadingStruct.h"
#include "hfi_a9_gps_ros2_node_types.h"
#include "rt_nonfinite.h"
#include "std_msgs_HeaderStruct.h"

// Function Definitions
//
// Message struct definition for halla_waypoint_msgs/ExternalHeading
//
// Arguments    : halla_waypoint_msgs_ExternalHeadingStruct_T &msg
// Return Type  : void
//
void halla_waypoint_msgs_ExternalHeadingStruct(
    halla_waypoint_msgs_ExternalHeadingStruct_T &msg)
{
  static const char b_cv[35]{'h', 'a', 'l', 'l', 'a', '_', 'w', 'a', 'y',
                             'p', 'o', 'i', 'n', 't', '_', 'm', 's', 'g',
                             's', '/', 'E', 'x', 't', 'e', 'r', 'n', 'a',
                             'l', 'H', 'e', 'a', 'd', 'i', 'n', 'g'};
  for (int i{0}; i < 35; i++) {
    msg.MessageType[i] = b_cv[i];
  }
  std_msgs_HeaderStruct(msg.header);
  msg.yaw_rad = 0.0;
  msg.valid = false;
  //(&msg);
}

//
// File trailer for halla_waypoint_msgs_ExternalHeadingStruct.cpp
//
// [EOF]
//
