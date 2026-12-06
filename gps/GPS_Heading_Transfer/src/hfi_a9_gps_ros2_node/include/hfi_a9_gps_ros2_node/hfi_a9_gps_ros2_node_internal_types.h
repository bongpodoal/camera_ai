//
// Academic License - for use in teaching, academic research, and meeting
// course requirements at degree granting institutions only.  Not for
// government, commercial, or other organizational use.
// File: hfi_a9_gps_ros2_node_internal_types.h
//
// MATLAB Coder version            : 26.2
// C/C++ source code generated on  : 2026-11-12 22:44:20
//

#ifndef HFI_A9_GPS_ROS2_NODE_INTERNAL_TYPES_H
#define HFI_A9_GPS_ROS2_NODE_INTERNAL_TYPES_H

// Include Files
#include "hfi_a9_gps_ros2_node_types.h"
#include "rtwtypes.h"

// Type Definitions
struct b_struct_T {
  bool valid;
  unsigned short statusCode;
  double headingRad;
  double displayHeadingDeg;
  double varianceRad2;
  double groundSpeedMps;
  double baselineM;
  double measurementStampSec;
  unsigned int sequence;
};

struct c_struct_T {
  double time[128];
  double latitudeDeg[128];
  double longitudeDeg[128];
  double sigmaM[128];
  unsigned int count;
  bool hasReference;
  unsigned int sequence;
  unsigned int fixCount;
  unsigned int validCount;
  unsigned int rejectedCount;
};

#endif
//
// File trailer for hfi_a9_gps_ros2_node_internal_types.h
//
// [EOF]
//
