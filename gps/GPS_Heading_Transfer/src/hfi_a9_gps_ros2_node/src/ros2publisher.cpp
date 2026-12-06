//
// Academic License - for use in teaching, academic research, and meeting
// course requirements at degree granting institutions only.  Not for
// government, commercial, or other organizational use.
// File: ros2publisher.cpp
//
// MATLAB Coder version            : 26.2
// C/C++ source code generated on  : 2026-11-12 22:44:20
//

// Include Files
#include "ros2publisher.h"
#include "geometry_msgs_PoseStampedStruct.h"
#include "halla_waypoint_msgs_ExternalHeadingStruct.h"
#include "hfi_a9_gps_ros2_node_data.h"
#include "hfi_a9_gps_ros2_node_types.h"
#include "hfi_a9_heading_msgs_GnssCourseStruct.h"
#include "hfi_a9_heading_msgs_HeadingStatusStruct.h"
#include "hfi_a9_heading_msgs_HeadingStruct.h"
#include "ros2node.h"
#include "rt_nonfinite.h"
#include "setQOSProfile.h"
#include "mlros2_node.h"
#include "mlros2_pub.h"
#include "rmw/qos_profiles.h"

// Function Definitions
//
// Arguments    : void
// Return Type  : void
//
namespace coder {
void ros2publisher::deadline_callback()
{
  if (IsInitialized) {
    MATLABROS2Publisher_deadlineMissedWarning(PublisherHelper, NodeHandle);
  }
}

//
// Arguments    : void
// Return Type  : void
//
void b_ros2publisher::deadline_callback()
{
  if (IsInitialized) {
    MATLABROS2Publisher_deadlineMissedWarning(PublisherHelper, NodeHandle);
  }
}

//
// Arguments    : void
// Return Type  : void
//
void c_ros2publisher::deadline_callback()
{
  if (IsInitialized) {
    MATLABROS2Publisher_deadlineMissedWarning(PublisherHelper, NodeHandle);
  }
}

//
// Arguments    : void
// Return Type  : void
//
void d_ros2publisher::deadline_callback()
{
  if (IsInitialized) {
    MATLABROS2Publisher_deadlineMissedWarning(PublisherHelper, NodeHandle);
  }
}

//
// Arguments    : void
// Return Type  : void
//
void e_ros2publisher::deadline_callback()
{
  if (IsInitialized) {
    MATLABROS2Publisher_deadlineMissedWarning(PublisherHelper, NodeHandle);
  }
}

//
// Arguments    : void
// Return Type  : void
//
void ros2publisher::incompatible_qos_callback()
{
  if (IsInitialized) {
    MATLABROS2Publisher_incompatibleQoSWarning(PublisherHelper, NodeHandle);
  }
}

//
// Arguments    : void
// Return Type  : void
//
void b_ros2publisher::incompatible_qos_callback()
{
  if (IsInitialized) {
    MATLABROS2Publisher_incompatibleQoSWarning(PublisherHelper, NodeHandle);
  }
}

//
// Arguments    : void
// Return Type  : void
//
void c_ros2publisher::incompatible_qos_callback()
{
  if (IsInitialized) {
    MATLABROS2Publisher_incompatibleQoSWarning(PublisherHelper, NodeHandle);
  }
}

//
// Arguments    : void
// Return Type  : void
//
void d_ros2publisher::incompatible_qos_callback()
{
  if (IsInitialized) {
    MATLABROS2Publisher_incompatibleQoSWarning(PublisherHelper, NodeHandle);
  }
}

//
// Arguments    : void
// Return Type  : void
//
void e_ros2publisher::incompatible_qos_callback()
{
  if (IsInitialized) {
    MATLABROS2Publisher_incompatibleQoSWarning(PublisherHelper, NodeHandle);
  }
}

//
// Arguments    : void
// Return Type  : void
//
void ros2publisher::liveliness_callback()
{
  if (IsInitialized) {
    MATLABROS2Publisher_livelinessLostWarning(PublisherHelper, NodeHandle);
  }
}

//
// Arguments    : void
// Return Type  : void
//
void b_ros2publisher::liveliness_callback()
{
  if (IsInitialized) {
    MATLABROS2Publisher_livelinessLostWarning(PublisherHelper, NodeHandle);
  }
}

//
// Arguments    : void
// Return Type  : void
//
void c_ros2publisher::liveliness_callback()
{
  if (IsInitialized) {
    MATLABROS2Publisher_livelinessLostWarning(PublisherHelper, NodeHandle);
  }
}

//
// Arguments    : void
// Return Type  : void
//
void d_ros2publisher::liveliness_callback()
{
  if (IsInitialized) {
    MATLABROS2Publisher_livelinessLostWarning(PublisherHelper, NodeHandle);
  }
}

//
// Arguments    : void
// Return Type  : void
//
void e_ros2publisher::liveliness_callback()
{
  if (IsInitialized) {
    MATLABROS2Publisher_livelinessLostWarning(PublisherHelper, NodeHandle);
  }
}

//
// Arguments    : ros2node &node
// Return Type  : void
//
void ros2publisher::init(ros2node &node)
{
  static const char resolvedTopic[20]{'/', 'h', 'e', 'a', 'd', 'i', 'n',
                                      'g', '/', 'g', 'n', 's', 's', '_',
                                      'c', 'o', 'u', 'r', 's', 'e'};
  static const char b_cv[8]{'k', 'e', 'e', 'p', 'l', 'a', 's', 't'};
  static const char b_cv1[8]{'r', 'e', 'l', 'i', 'a', 'b', 'l', 'e'};
  static const char cv2[8]{'v', 'o', 'l', 'a', 't', 'i', 'l', 'e'};
  rmw_qos_profile_t qos_profile;
  hfi_a9_heading_msgs_GnssCourseStruct_T r;
  IsInitialized = false;
  for (int i{0}; i < 20; i++) {
    TopicName[i] = resolvedTopic[i];
  }
  for (int i{0}; i < 8; i++) {
    History[i] = b_cv[i];
  }
  Depth = 1.0;
  for (int i{0}; i < 8; i++) {
    Reliability[i] = b_cv1[i];
  }
  for (int i{0}; i < 8; i++) {
    Durability[i] = cv2[i];
  }
  Deadline = 0.0;
  Lifespan = 0.0;
  for (int i{0}; i < 9; i++) {
    Liveliness[i] = cv1[i];
  }
  LeaseDuration = 0.0;
  AvoidROSNamespaceConventions = false;
  qos_profile = ros::ros2::internal::b_setQOSProfile(
      rmw_qos_profile_default, Depth, Reliability, Deadline, Lifespan,
      Liveliness, LeaseDuration, AvoidROSNamespaceConventions);
  hfi_a9_heading_msgs_GnssCourseStruct(r);
  PublisherHelper = std::unique_ptr<
      MATLABROS2Publisher<hfi_a9_heading_msgs::msg::GnssCourse,
                          hfi_a9_heading_msgs_GnssCourseStruct_T>>(
      new MATLABROS2Publisher<hfi_a9_heading_msgs::msg::GnssCourse,
                              hfi_a9_heading_msgs_GnssCourseStruct_T>(
          [this] { this->deadline_callback(); },
          [this] { this->liveliness_callback(); },
          [this] { this->incompatible_qos_callback(); })); //();
  MATLABROS2Publisher_createPublisher(PublisherHelper, node.NodeHandle,
                                      &TopicName[0], 20.0, qos_profile);
  NodeHandle = node.NodeHandle;
  deadline_callback();
  liveliness_callback();
  incompatible_qos_callback();
  IsInitialized = true;
}

//
// Arguments    : ros2node &node
// Return Type  : void
//
void b_ros2publisher::init(ros2node &node)
{
  static const char resolvedTopic[17]{'/', 'h', 'e', 'a', 'd', 'i',
                                      'n', 'g', '/', 'g', 'p', 's',
                                      '_', 'o', 'n', 'l', 'y'};
  static const char b_cv[8]{'k', 'e', 'e', 'p', 'l', 'a', 's', 't'};
  static const char b_cv1[8]{'r', 'e', 'l', 'i', 'a', 'b', 'l', 'e'};
  static const char cv2[8]{'v', 'o', 'l', 'a', 't', 'i', 'l', 'e'};
  rmw_qos_profile_t qos_profile;
  hfi_a9_heading_msgs_HeadingStruct_T r;
  IsInitialized = false;
  for (int i{0}; i < 17; i++) {
    TopicName[i] = resolvedTopic[i];
  }
  for (int i{0}; i < 8; i++) {
    History[i] = b_cv[i];
  }
  Depth = 1.0;
  for (int i{0}; i < 8; i++) {
    Reliability[i] = b_cv1[i];
  }
  for (int i{0}; i < 8; i++) {
    Durability[i] = cv2[i];
  }
  Deadline = 0.0;
  Lifespan = 0.0;
  for (int i{0}; i < 9; i++) {
    Liveliness[i] = cv1[i];
  }
  LeaseDuration = 0.0;
  AvoidROSNamespaceConventions = false;
  qos_profile = ros::ros2::internal::b_setQOSProfile(
      rmw_qos_profile_default, Depth, Reliability, Deadline, Lifespan,
      Liveliness, LeaseDuration, AvoidROSNamespaceConventions);
  hfi_a9_heading_msgs_HeadingStruct(r);
  PublisherHelper =
      std::unique_ptr<MATLABROS2Publisher<hfi_a9_heading_msgs::msg::Heading,
                                          hfi_a9_heading_msgs_HeadingStruct_T>>(
          new MATLABROS2Publisher<hfi_a9_heading_msgs::msg::Heading,
                                  hfi_a9_heading_msgs_HeadingStruct_T>(
              [this] { this->deadline_callback(); },
              [this] { this->liveliness_callback(); },
              [this] { this->incompatible_qos_callback(); })); //();
  MATLABROS2Publisher_createPublisher(PublisherHelper, node.NodeHandle,
                                      &TopicName[0], 17.0, qos_profile);
  NodeHandle = node.NodeHandle;
  deadline_callback();
  liveliness_callback();
  incompatible_qos_callback();
  IsInitialized = true;
}

//
// Arguments    : ros2node &node
// Return Type  : void
//
void c_ros2publisher::init(ros2node &node)
{
  static const char resolvedTopic[26]{
      '/', 'v', 'e', 'h', 'i', 'c', 'l', 'e', '/', 'l', 'o', 'c', 'a',
      'l', '_', 'h', 'e', 'a', 'd', 'i', 'n', 'g', '_', 'r', 'a', 'd'};
  static const char b_cv[8]{'k', 'e', 'e', 'p', 'l', 'a', 's', 't'};
  static const char b_cv1[8]{'v', 'o', 'l', 'a', 't', 'i', 'l', 'e'};
  rmw_qos_profile_t qos_profile;
  halla_waypoint_msgs_ExternalHeadingStruct_T r;
  IsInitialized = false;
  for (int i{0}; i < 26; i++) {
    TopicName[i] = resolvedTopic[i];
  }
  for (int i{0}; i < 8; i++) {
    History[i] = b_cv[i];
  }
  Depth = 1.0;
  for (int i{0}; i < 10; i++) {
    Reliability[i] = cv[i];
  }
  for (int i{0}; i < 8; i++) {
    Durability[i] = b_cv1[i];
  }
  Deadline = 0.0;
  Lifespan = 0.0;
  for (int i{0}; i < 9; i++) {
    Liveliness[i] = cv1[i];
  }
  LeaseDuration = 0.0;
  AvoidROSNamespaceConventions = false;
  qos_profile = ros::ros2::internal::setQOSProfile(
      rmw_qos_profile_default, Depth, Deadline, Lifespan, Liveliness,
      LeaseDuration, AvoidROSNamespaceConventions);
  halla_waypoint_msgs_ExternalHeadingStruct(r);
  PublisherHelper = std::unique_ptr<
      MATLABROS2Publisher<halla_waypoint_msgs::msg::ExternalHeading,
                          halla_waypoint_msgs_ExternalHeadingStruct_T>>(
      new MATLABROS2Publisher<halla_waypoint_msgs::msg::ExternalHeading,
                              halla_waypoint_msgs_ExternalHeadingStruct_T>(
          [this] { this->deadline_callback(); },
          [this] { this->liveliness_callback(); },
          [this] { this->incompatible_qos_callback(); })); //();
  MATLABROS2Publisher_createPublisher(PublisherHelper, node.NodeHandle,
                                      &TopicName[0], 26.0, qos_profile);
  NodeHandle = node.NodeHandle;
  deadline_callback();
  liveliness_callback();
  incompatible_qos_callback();
  IsInitialized = true;
}

//
// Arguments    : ros2node &node
// Return Type  : void
//
void d_ros2publisher::init(ros2node &node)
{
  static const char resolvedTopic[22]{'/', 'h', 'e', 'a', 'd', 'i', 'n', 'g',
                                      '/', 'g', 'p', 's', '_', 'o', 'n', 'l',
                                      'y', '_', 'p', 'o', 's', 'e'};
  static const char b_cv[8]{'k', 'e', 'e', 'p', 'l', 'a', 's', 't'};
  static const char b_cv1[8]{'r', 'e', 'l', 'i', 'a', 'b', 'l', 'e'};
  static const char cv2[8]{'v', 'o', 'l', 'a', 't', 'i', 'l', 'e'};
  rmw_qos_profile_t qos_profile;
  geometry_msgs_PoseStampedStruct_T r;
  IsInitialized = false;
  for (int i{0}; i < 22; i++) {
    TopicName[i] = resolvedTopic[i];
  }
  for (int i{0}; i < 8; i++) {
    History[i] = b_cv[i];
  }
  Depth = 1.0;
  for (int i{0}; i < 8; i++) {
    Reliability[i] = b_cv1[i];
  }
  for (int i{0}; i < 8; i++) {
    Durability[i] = cv2[i];
  }
  Deadline = 0.0;
  Lifespan = 0.0;
  for (int i{0}; i < 9; i++) {
    Liveliness[i] = cv1[i];
  }
  LeaseDuration = 0.0;
  AvoidROSNamespaceConventions = false;
  qos_profile = ros::ros2::internal::b_setQOSProfile(
      rmw_qos_profile_default, Depth, Reliability, Deadline, Lifespan,
      Liveliness, LeaseDuration, AvoidROSNamespaceConventions);
  geometry_msgs_PoseStampedStruct(r);
  PublisherHelper =
      std::unique_ptr<MATLABROS2Publisher<geometry_msgs::msg::PoseStamped,
                                          geometry_msgs_PoseStampedStruct_T>>(
          new MATLABROS2Publisher<geometry_msgs::msg::PoseStamped,
                                  geometry_msgs_PoseStampedStruct_T>(
              [this] { this->deadline_callback(); },
              [this] { this->liveliness_callback(); },
              [this] { this->incompatible_qos_callback(); })); //();
  MATLABROS2Publisher_createPublisher(PublisherHelper, node.NodeHandle,
                                      &TopicName[0], 22.0, qos_profile);
  NodeHandle = node.NodeHandle;
  deadline_callback();
  liveliness_callback();
  incompatible_qos_callback();
  IsInitialized = true;
}

//
// Arguments    : ros2node &node
// Return Type  : void
//
void e_ros2publisher::init(ros2node &node)
{
  static const char resolvedTopic[15]{'/', 'h', 'e', 'a', 'd', 'i', 'n', 'g',
                                      '/', 's', 't', 'a', 't', 'u', 's'};
  static const char b_cv[8]{'k', 'e', 'e', 'p', 'l', 'a', 's', 't'};
  static const char b_cv1[8]{'r', 'e', 'l', 'i', 'a', 'b', 'l', 'e'};
  static const char cv2[8]{'v', 'o', 'l', 'a', 't', 'i', 'l', 'e'};
  rmw_qos_profile_t qos_profile;
  hfi_a9_heading_msgs_HeadingStatusStruct_T r;
  IsInitialized = false;
  for (int i{0}; i < 15; i++) {
    TopicName[i] = resolvedTopic[i];
  }
  for (int i{0}; i < 8; i++) {
    History[i] = b_cv[i];
  }
  Depth = 1.0;
  for (int i{0}; i < 8; i++) {
    Reliability[i] = b_cv1[i];
  }
  for (int i{0}; i < 8; i++) {
    Durability[i] = cv2[i];
  }
  Deadline = 0.0;
  Lifespan = 0.0;
  for (int i{0}; i < 9; i++) {
    Liveliness[i] = cv1[i];
  }
  LeaseDuration = 0.0;
  AvoidROSNamespaceConventions = false;
  qos_profile = ros::ros2::internal::b_setQOSProfile(
      rmw_qos_profile_default, Depth, Reliability, Deadline, Lifespan,
      Liveliness, LeaseDuration, AvoidROSNamespaceConventions);
  hfi_a9_heading_msgs_HeadingStatusStruct(r);
  PublisherHelper = std::unique_ptr<
      MATLABROS2Publisher<hfi_a9_heading_msgs::msg::HeadingStatus,
                          hfi_a9_heading_msgs_HeadingStatusStruct_T>>(
      new MATLABROS2Publisher<hfi_a9_heading_msgs::msg::HeadingStatus,
                              hfi_a9_heading_msgs_HeadingStatusStruct_T>(
          [this] { this->deadline_callback(); },
          [this] { this->liveliness_callback(); },
          [this] { this->incompatible_qos_callback(); })); //();
  MATLABROS2Publisher_createPublisher(PublisherHelper, node.NodeHandle,
                                      &TopicName[0], 15.0, qos_profile);
  NodeHandle = node.NodeHandle;
  deadline_callback();
  liveliness_callback();
  incompatible_qos_callback();
  IsInitialized = true;
}

} // namespace coder

//
// File trailer for ros2publisher.cpp
//
// [EOF]
//
