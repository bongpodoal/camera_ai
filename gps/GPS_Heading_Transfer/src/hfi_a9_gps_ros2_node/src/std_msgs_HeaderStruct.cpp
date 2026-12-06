//
// Academic License - for use in teaching, academic research, and meeting
// course requirements at degree granting institutions only.  Not for
// government, commercial, or other organizational use.
// File: std_msgs_HeaderStruct.cpp
//
// MATLAB Coder version            : 26.2
// C/C++ source code generated on  : 2026-11-12 22:44:20
//

// Include Files
#include "std_msgs_HeaderStruct.h"
#include "builtin_interfaces_TimeStruct.h"
#include "hfi_a9_gps_ros2_node_types.h"
#include "rt_nonfinite.h"
#include "coder_array.h"

// Function Definitions
//
// Message struct definition for std_msgs/Header
//
// Arguments    : std_msgs_HeaderStruct_T &msg
// Return Type  : void
//
void std_msgs_HeaderStruct(std_msgs_HeaderStruct_T &msg)
{
  static const char b_cv[15]{'s', 't', 'd', '_', 'm', 's', 'g', 's',
                             '/', 'H', 'e', 'a', 'd', 'e', 'r'};
  msg.stamp = builtin_interfaces_TimeStruct();
  for (int i{0}; i < 15; i++) {
    msg.MessageType[i] = b_cv[i];
  }
  msg.frame_id.set_size(1, 0);
  //(&msg);
}

//
// File trailer for std_msgs_HeaderStruct.cpp
//
// [EOF]
//
