//
// Academic License - for use in teaching, academic research, and meeting
// course requirements at degree granting institutions only.  Not for
// government, commercial, or other organizational use.
// File: sensor_msgs_NavSatStatusStruct.cpp
//
// MATLAB Coder version            : 26.2
// C/C++ source code generated on  : 2026-11-12 22:44:20
//

// Include Files
#include "sensor_msgs_NavSatStatusStruct.h"
#include "hfi_a9_gps_ros2_node_types.h"
#include "rt_nonfinite.h"

// Function Definitions
//
// Message struct definition for sensor_msgs/NavSatStatus
//
// Arguments    : void
// Return Type  : sensor_msgs_NavSatStatusStruct_T
//
sensor_msgs_NavSatStatusStruct_T sensor_msgs_NavSatStatusStruct()
{
  static const sensor_msgs_NavSatStatusStruct_T b_msg{
      {'s', 'e', 'n', 's', 'o', 'r', '_', 'm', 's', 'g', 's', '/', 'N',
       'a', 'v', 'S', 'a', 't', 'S', 't', 'a', 't', 'u', 's'}, // MessageType
      -2,                                                      // STATUS_UNKNOWN
      -1,                                                      // STATUS_NO_FIX
      0,                                                       // STATUS_FIX
      1,  // STATUS_SBAS_FIX
      2,  // STATUS_GBAS_FIX
      0,  // status
      0U, // SERVICE_UNKNOWN
      1U, // SERVICE_GPS
      2U, // SERVICE_GLONASS
      4U, // SERVICE_COMPASS
      8U, // SERVICE_GALILEO
      0U  // service
  };
  sensor_msgs_NavSatStatusStruct_T msg;
  msg = b_msg;
  //(&b_msg);
  return msg;
}

//
// File trailer for sensor_msgs_NavSatStatusStruct.cpp
//
// [EOF]
//
