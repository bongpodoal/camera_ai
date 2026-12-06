//
// Academic License - for use in teaching, academic research, and meeting
// course requirements at degree granting institutions only.  Not for
// government, commercial, or other organizational use.
// File: hfi_a9_heading_msgs_GnssAuxStruct.cpp
//
// MATLAB Coder version            : 26.2
// C/C++ source code generated on  : 2026-11-12 22:44:20
//

// Include Files
#include "hfi_a9_heading_msgs_GnssAuxStruct.h"
#include "hfi_a9_gps_ros2_node_types.h"
#include "rt_nonfinite.h"
#include "std_msgs_HeaderStruct.h"

// Function Definitions
//
// Message struct definition for hfi_a9_heading_msgs/GnssAux
//
// Arguments    : hfi_a9_heading_msgs_GnssAuxStruct_T &msg
// Return Type  : void
//
void hfi_a9_heading_msgs_GnssAuxStruct(hfi_a9_heading_msgs_GnssAuxStruct_T &msg)
{
  static const char b_cv[27]{'h', 'f', 'i', '_', 'a', '9', '_', 'h', 'e',
                             'a', 'd', 'i', 'n', 'g', '_', 'm', 's', 'g',
                             's', '/', 'G', 'n', 's', 's', 'A', 'u', 'x'};
  for (int i{0}; i < 27; i++) {
    msg.MessageType[i] = b_cv[i];
  }
  std_msgs_HeaderStruct(msg.header);
  msg.rtk_status_valid = false;
  msg.rtk_status = 0U;
  msg.signed_speed_valid = false;
  msg.signed_speed_mps = 0.0;
  //(&msg);
}

//
// File trailer for hfi_a9_heading_msgs_GnssAuxStruct.cpp
//
// [EOF]
//
