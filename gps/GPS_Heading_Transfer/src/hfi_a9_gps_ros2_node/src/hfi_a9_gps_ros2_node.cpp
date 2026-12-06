//
// Academic License - for use in teaching, academic research, and meeting
// course requirements at degree granting institutions only.  Not for
// government, commercial, or other organizational use.
// File: hfi_a9_gps_ros2_node.cpp
//
// MATLAB Coder version            : 26.2
// C/C++ source code generated on  : 2026-11-12 22:44:20
//

// Include Files
#include "hfi_a9_gps_ros2_node.h"
#include "geometry_msgs_PoseStampedStruct.h"
#include "halla_waypoint_msgs_ExternalHeadingStruct.h"
#include "hfi_a9_gps_ros2_node_internal_types.h"
#include "hfi_a9_gps_ros2_node_types.h"
#include "hfi_a9_heading_msgs_GnssCourseStruct.h"
#include "hfi_a9_heading_msgs_HeadingStatusStruct.h"
#include "hfi_a9_heading_msgs_HeadingStruct.h"
#include "hfi_gps_step.h"
#include "mod.h"
#include "ros2node.h"
#include "ros2publisher.h"
#include "ros2subscriber.h"
#include "rt_nonfinite.h"
#include "coder_array.h"
#include "mlros2_node.h"
#include "mlros2_pub.h"
#include <algorithm>
#include <cmath>
#include <cstring>

// Function Definitions
//
// HFI_A9_GPS_ROS2_NODE GNSS course standalone ROS 2 entry point.
//  This is the only MATLAB Coder entry point for the GPS package.
//
// Arguments    : void
// Return Type  : void
//
void hfi_a9_gps_ros2_node()
{
  coder::b_ros2publisher headingPub;
  coder::b_ros2subscriber fixSub;
  coder::c_ros2publisher waypointHeadingPub;
  coder::d_ros2publisher posePub;
  coder::e_ros2publisher statusPub;
  coder::ros2node node;
  coder::ros2publisher coursePub;
  coder::ros2subscriber auxSub;
  c_struct_T state;
  geometry_msgs_PoseStampedStruct_T poseMsg;
  halla_waypoint_msgs_ExternalHeadingStruct_T waypointHeadingMsg;
  hfi_a9_heading_msgs_GnssCourseStruct_T courseMsg;
  hfi_a9_heading_msgs_HeadingStatusStruct_T statusMsg;
  hfi_a9_heading_msgs_HeadingStruct_T headingMsg;
  double fix_position_covariance[9];
  double aux_signed_speed_mps;
  double nanoseconds;
  double whole;
  unsigned int aux_header_stamp_nanosec;
  unsigned int fix_header_stamp_nanosec;
  char statusText[7];
  unsigned char fix_position_covariance_type;
  signed char fix_status_status;
  bool aux_signed_speed_valid;
  bool received;
  node.NodeHandle = MATLAB::getGlobalNodeHandle();
  UNUSED_PARAM(node.NodeHandle);
  fixSub.init(node);
  auxSub.init(node);
  coursePub.init(node);
  headingPub.init(node);
  waypointHeadingPub.init(node);
  posePub.init(node);
  statusPub.init(node);
  hfi_a9_heading_msgs_GnssCourseStruct(courseMsg);
  hfi_a9_heading_msgs_HeadingStruct(headingMsg);
  halla_waypoint_msgs_ExternalHeadingStruct(waypointHeadingMsg);
  geometry_msgs_PoseStampedStruct(poseMsg);
  hfi_a9_heading_msgs_HeadingStatusStruct(statusMsg);
  std::memset(&state.time[0], 0, 128U * sizeof(double));
  std::memset(&state.latitudeDeg[0], 0, 128U * sizeof(double));
  std::memset(&state.longitudeDeg[0], 0, 128U * sizeof(double));
  std::memset(&state.sigmaM[0], 0, 128U * sizeof(double));
  state.count = 0U;
  state.hasReference = false;
  state.sequence = 0U;
  state.fixCount = 0U;
  state.validCount = 0U;
  state.rejectedCount = 0U;
  while (1) {
    int fix_header_stamp_sec;
    fix_header_stamp_sec = fixSub.receive(
        courseMsg.header.MessageType, courseMsg.header.stamp.MessageType,
        courseMsg.header.frame_id, fix_position_covariance, statusText,
        fix_header_stamp_nanosec, fix_status_status, whole, nanoseconds,
        fix_position_covariance_type, received);
    if (received) {
      b_struct_T expl_temp;
      double auxStamp;
      double sigma;
      double stampSec;
      int aux_header_stamp_sec;
      bool auxFresh;
      bool rtkValid;
      // HFI_STAMP_TO_SEC Convert builtin_interfaces/Time message struct.
      stampSec = static_cast<double>(fix_header_stamp_sec) +
                 static_cast<double>(fix_header_stamp_nanosec) * 1.0E-9;
      sigma = rtNaN;
      if ((fix_position_covariance_type != 0) &&
          (fix_position_covariance[0] >= 0.0) &&
          (fix_position_covariance[4] >= 0.0)) {
        sigma = std::sqrt(
            0.5 * (fix_position_covariance[0] + fix_position_covariance[4]));
      }
      aux_header_stamp_sec = auxSub.get_LatestMessage(
          aux_header_stamp_nanosec, received, fix_position_covariance_type,
          aux_signed_speed_valid, aux_signed_speed_mps);
      // HFI_STAMP_TO_SEC Convert builtin_interfaces/Time message struct.
      auxStamp = static_cast<double>(aux_header_stamp_sec) +
                 static_cast<double>(aux_header_stamp_nanosec) * 1.0E-9;
      if ((auxStamp > 0.0) && (std::abs(stampSec - auxStamp) <= 1.0)) {
        auxFresh = true;
      } else {
        auxFresh = false;
      }
      if (received && auxFresh) {
        rtkValid = true;
      } else {
        rtkValid = false;
      }
      if (aux_signed_speed_valid && auxFresh) {
        received = true;
      } else {
        received = false;
      }
      expl_temp =
          hfi_gps_step(state, stampSec, whole, nanoseconds, sigma,
                       fix_status_status >= 0, received, aux_signed_speed_mps);
      courseMsg.header.stamp.sec = fix_header_stamp_sec;
      courseMsg.header.stamp.nanosec = fix_header_stamp_nanosec;
      if (expl_temp.valid) {
        // HFI_SEC_TO_STAMP Fill an existing builtin_interfaces/Time message
        // struct.
        whole = std::floor(expl_temp.measurementStampSec);
        nanoseconds =
            std::round((expl_temp.measurementStampSec - whole) * 1.0E+9);
        if (nanoseconds >= 1.0E+9) {
          whole++;
          nanoseconds -= 1.0E+9;
        }
        if (whole < 2.147483648E+9) {
          if (whole >= -2.147483648E+9) {
            aux_header_stamp_sec = static_cast<int>(whole);
          } else {
            aux_header_stamp_sec = MIN_int32_T;
          }
        } else if (whole >= 2.147483648E+9) {
          aux_header_stamp_sec = MAX_int32_T;
        } else {
          aux_header_stamp_sec = 0;
        }
        courseMsg.measurement_stamp.sec = aux_header_stamp_sec;
        whole = std::fmax(0.0, nanoseconds);
        if (whole < 4.294967296E+9) {
          aux_header_stamp_nanosec = static_cast<unsigned int>(whole);
        } else {
          aux_header_stamp_nanosec = MAX_uint32_T;
        }
        courseMsg.measurement_stamp.nanosec = aux_header_stamp_nanosec;
      }
      courseMsg.sequence = expl_temp.sequence;
      courseMsg.heading_rad = expl_temp.headingRad;
      courseMsg.variance_rad2 = expl_temp.varianceRad2;
      courseMsg.ground_speed_mps = expl_temp.groundSpeedMps;
      courseMsg.baseline_m = expl_temp.baselineM;
      courseMsg.fix_status = fix_status_status;
      courseMsg.valid = expl_temp.valid;
      if (rtkValid && (fix_position_covariance_type == 2)) {
        courseMsg.rtk_confirmed = true;
      } else {
        courseMsg.rtk_confirmed = false;
      }
      courseMsg.status_code = expl_temp.statusCode;
      MATLABROS2Publisher_publish(coursePub.PublisherHelper, &courseMsg);
      for (int i{0}; i < 15; i++) {
        headingMsg.header.MessageType[i] = courseMsg.header.MessageType[i];
      }
      for (int i{0}; i < 23; i++) {
        headingMsg.header.stamp.MessageType[i] =
            courseMsg.header.stamp.MessageType[i];
      }
      headingMsg.header.stamp.sec = fix_header_stamp_sec;
      headingMsg.header.stamp.nanosec = fix_header_stamp_nanosec;
      aux_header_stamp_sec = courseMsg.header.frame_id.size(1);
      headingMsg.header.frame_id.set_size(1, courseMsg.header.frame_id.size(1));
      if (aux_header_stamp_sec - 1 >= 0) {
        std::copy(&courseMsg.header.frame_id[0],
                  &courseMsg.header.frame_id[aux_header_stamp_sec],
                  &headingMsg.header.frame_id[0]);
      }
      headingMsg.heading_rad = expl_temp.headingRad;
      headingMsg.display_heading_deg = expl_temp.displayHeadingDeg;
      headingMsg.variance_rad2 = expl_temp.varianceRad2;
      headingMsg.bias_z_rad_s = rtNaN;
      headingMsg.bias_updating = false;
      headingMsg.valid = expl_temp.valid;
      headingMsg.source = 2U;
      headingMsg.status_code = expl_temp.statusCode;
      MATLABROS2Publisher_publish(headingPub.PublisherHelper, &headingMsg);
      for (int i{0}; i < 15; i++) {
        waypointHeadingMsg.header.MessageType[i] =
            courseMsg.header.MessageType[i];
      }
      for (int i{0}; i < 23; i++) {
        waypointHeadingMsg.header.stamp.MessageType[i] =
            courseMsg.header.stamp.MessageType[i];
      }
      waypointHeadingMsg.header.stamp.sec = fix_header_stamp_sec;
      waypointHeadingMsg.header.stamp.nanosec = fix_header_stamp_nanosec;
      waypointHeadingMsg.header.frame_id.set_size(
          1, courseMsg.header.frame_id.size(1));
      if (aux_header_stamp_sec - 1 >= 0) {
        std::copy(&courseMsg.header.frame_id[0],
                  &courseMsg.header.frame_id[aux_header_stamp_sec],
                  &waypointHeadingMsg.header.frame_id[0]);
      }
      waypointHeadingMsg.yaw_rad =
          coder::b_mod(expl_temp.headingRad + 3.141592653589793) -
          3.141592653589793;
      waypointHeadingMsg.valid = expl_temp.valid;
      MATLABROS2Publisher_publish(waypointHeadingPub.PublisherHelper,
                                  &waypointHeadingMsg);
      if (expl_temp.valid) {
        whole = 0.5 * expl_temp.headingRad;
        for (int i{0}; i < 15; i++) {
          poseMsg.header.MessageType[i] = courseMsg.header.MessageType[i];
        }
        for (int i{0}; i < 23; i++) {
          poseMsg.header.stamp.MessageType[i] =
              courseMsg.header.stamp.MessageType[i];
        }
        poseMsg.header.stamp.sec = fix_header_stamp_sec;
        poseMsg.header.stamp.nanosec = fix_header_stamp_nanosec;
        poseMsg.header.frame_id.set_size(1, courseMsg.header.frame_id.size(1));
        if (aux_header_stamp_sec - 1 >= 0) {
          std::copy(&courseMsg.header.frame_id[0],
                    &courseMsg.header.frame_id[aux_header_stamp_sec],
                    &poseMsg.header.frame_id[0]);
        }
        poseMsg.pose.position.x = 0.0;
        poseMsg.pose.position.y = 0.0;
        poseMsg.pose.position.z = 0.0;
        poseMsg.pose.orientation.x = 0.0;
        poseMsg.pose.orientation.y = 0.0;
        poseMsg.pose.orientation.z = std::sin(whole);
        poseMsg.pose.orientation.w = std::cos(whole);
        MATLABROS2Publisher_publish(posePub.PublisherHelper, &poseMsg);
      }
      for (int i{0}; i < 15; i++) {
        statusMsg.header.MessageType[i] = courseMsg.header.MessageType[i];
      }
      for (int i{0}; i < 23; i++) {
        statusMsg.header.stamp.MessageType[i] =
            courseMsg.header.stamp.MessageType[i];
      }
      statusMsg.header.stamp.sec = fix_header_stamp_sec;
      statusMsg.header.stamp.nanosec = fix_header_stamp_nanosec;
      statusMsg.header.frame_id.set_size(1, courseMsg.header.frame_id.size(1));
      if (aux_header_stamp_sec - 1 >= 0) {
        std::copy(&courseMsg.header.frame_id[0],
                  &courseMsg.header.frame_id[aux_header_stamp_sec],
                  &statusMsg.header.frame_id[0]);
      }
      statusMsg.node_id = 2U;
      statusMsg.status_code = expl_temp.statusCode;
      statusMsg.level = static_cast<unsigned char>(!expl_temp.valid);
      statusMsg.calibrated = state.hasReference;
      statusMsg.imu_available = false;
      statusMsg.gnss_available = expl_temp.valid;
      if (expl_temp.valid) {
        statusMsg.heading_std_rad = std::sqrt(expl_temp.varianceRad2);
      } else {
        statusMsg.heading_std_rad = rtNaN;
      }
      statusMsg.sample_count = state.fixCount;
      statusMsg.accepted_count = state.validCount;
      statusMsg.rejected_count = state.rejectedCount;
      MATLABROS2Publisher_publish(statusPub.PublisherHelper, &statusMsg);
    }
  }
}

//
// File trailer for hfi_a9_gps_ros2_node.cpp
//
// [EOF]
//
