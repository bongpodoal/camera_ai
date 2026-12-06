//
// Academic License - for use in teaching, academic research, and meeting
// course requirements at degree granting institutions only.  Not for
// government, commercial, or other organizational use.
// File: builtin_interfaces_TimeStruct.cpp
//
// MATLAB Coder version            : 26.2
// C/C++ source code generated on  : 2026-11-12 22:44:20
//

// Include Files
#include "builtin_interfaces_TimeStruct.h"
#include "hfi_a9_gps_ros2_node_types.h"
#include "rt_nonfinite.h"

// Function Definitions
//
// Message struct definition for builtin_interfaces/Time
//
// Arguments    : void
// Return Type  : builtin_interfaces_TimeStruct_T
//
builtin_interfaces_TimeStruct_T builtin_interfaces_TimeStruct()
{
  static const builtin_interfaces_TimeStruct_T b_msg{
      {'b', 'u', 'i', 'l', 't', 'i', 'n', '_', 'i', 'n', 't', 'e',
       'r', 'f', 'a', 'c', 'e', 's', '/', 'T', 'i', 'm', 'e'}, // MessageType
      0,                                                       // sec
      0U                                                       // nanosec
  };
  builtin_interfaces_TimeStruct_T msg;
  msg = b_msg;
  //(&b_msg);
  return msg;
}

//
// File trailer for builtin_interfaces_TimeStruct.cpp
//
// [EOF]
//
