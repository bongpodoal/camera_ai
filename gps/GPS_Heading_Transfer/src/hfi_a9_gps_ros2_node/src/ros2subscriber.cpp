//
// Academic License - for use in teaching, academic research, and meeting
// course requirements at degree granting institutions only.  Not for
// government, commercial, or other organizational use.
// File: ros2subscriber.cpp
//
// MATLAB Coder version            : 26.2
// C/C++ source code generated on  : 2026-11-12 22:44:20
//

// Include Files
#include "ros2subscriber.h"
#include "hfi_a9_gps_ros2_node_data.h"
#include "hfi_a9_gps_ros2_node_types.h"
#include "hfi_a9_heading_msgs_GnssAuxStruct.h"
#include "ros2node.h"
#include "rt_nonfinite.h"
#include "sensor_msgs_NavSatFixStruct.h"
#include "setQOSProfile.h"
#include "coder_array.h"
#include "mlros2_node.h"
#include "mlros2_sub.h"
#include "rclcpp/rclcpp.hpp"
#include "rmw/qos_profiles.h"
#include <algorithm>

// Function Definitions
//
// Arguments    : void
// Return Type  : void
//
namespace coder {
void b_ros2subscriber::callback()
{
  MessageCount++;
}

//
// Arguments    : void
// Return Type  : void
//
void ros2subscriber::callback()
{
  MessageCount++;
}

//
// Arguments    : void
// Return Type  : void
//
void b_ros2subscriber::deadline_callback()
{
  if (IsInitialized) {
    MATLABROS2Subscriber_deadlineMissedWarning(SubscriberHelper, NodeHandle);
  }
}

//
// Arguments    : void
// Return Type  : void
//
void ros2subscriber::deadline_callback()
{
  if (IsInitialized) {
    MATLABROS2Subscriber_deadlineMissedWarning(SubscriberHelper, NodeHandle);
  }
}

//
// Arguments    : void
// Return Type  : void
//
void b_ros2subscriber::incompatible_qos_callback()
{
  if (IsInitialized) {
    MATLABROS2Subscriber_incompatibleQoSWarning(SubscriberHelper, NodeHandle);
  }
}

//
// Arguments    : void
// Return Type  : void
//
void ros2subscriber::incompatible_qos_callback()
{
  if (IsInitialized) {
    MATLABROS2Subscriber_incompatibleQoSWarning(SubscriberHelper, NodeHandle);
  }
}

//
// Arguments    : void
// Return Type  : void
//
void b_ros2subscriber::liveliness_callback()
{
  if (IsInitialized) {
    MATLABROS2Subscriber_livelinessChangedWarning(SubscriberHelper, NodeHandle);
  }
}

//
// Arguments    : void
// Return Type  : void
//
void ros2subscriber::liveliness_callback()
{
  if (IsInitialized) {
    MATLABROS2Subscriber_livelinessChangedWarning(SubscriberHelper, NodeHandle);
  }
}

//
// Arguments    : void
// Return Type  : void
//
void b_ros2subscriber::message_lost_callback()
{
  if (IsInitialized) {
    MATLABROS2Subscriber_messageLostWarning(SubscriberHelper, NodeHandle);
  }
}

//
// Arguments    : void
// Return Type  : void
//
void ros2subscriber::message_lost_callback()
{
  if (IsInitialized) {
    MATLABROS2Subscriber_messageLostWarning(SubscriberHelper, NodeHandle);
  }
}

//
// Arguments    : unsigned int &lastSubMsg_header_stamp_nanosec
//                bool &lastSubMsg_rtk_status_valid
//                unsigned char &lastSubMsg_rtk_status
//                bool &lastSubMsg_signed_speed_valid
//                double &lastSubMsg_signed_speed_mps
// Return Type  : int
//
int ros2subscriber::get_LatestMessage(
    unsigned int &lastSubMsg_header_stamp_nanosec,
    bool &lastSubMsg_rtk_status_valid, unsigned char &lastSubMsg_rtk_status,
    bool &lastSubMsg_signed_speed_valid, double &lastSubMsg_signed_speed_mps)
{
  int lastSubMsg_header_stamp_sec;
  MATLABROS2Subscriber_lock(SubscriberHelper);
  lastSubMsg_header_stamp_sec = MsgStruct.header.stamp.sec;
  lastSubMsg_header_stamp_nanosec = MsgStruct.header.stamp.nanosec;
  lastSubMsg_rtk_status_valid = MsgStruct.rtk_status_valid;
  lastSubMsg_rtk_status = MsgStruct.rtk_status;
  lastSubMsg_signed_speed_valid = MsgStruct.signed_speed_valid;
  lastSubMsg_signed_speed_mps = MsgStruct.signed_speed_mps;
  MATLABROS2Subscriber_unlock(SubscriberHelper);
  return lastSubMsg_header_stamp_sec;
}

//
// Arguments    : ros2node &node
// Return Type  : void
//
void b_ros2subscriber::init(ros2node &node)
{
  static const char resolvedTopic[9]{'/', 'g', 'p', 's', '1',
                                     '/', 'f', 'i', 'x'};
  static const char b_cv[8]{'k', 'e', 'e', 'p', 'l', 'a', 's', 't'};
  static const char b_cv1[8]{'v', 'o', 'l', 'a', 't', 'i', 'l', 'e'};
  rmw_qos_profile_t qos_profile;
  IsInitialized = false;
  for (int i{0}; i < 9; i++) {
    TopicName[i] = resolvedTopic[i];
  }
  for (int i{0}; i < 8; i++) {
    History[i] = b_cv[i];
  }
  Depth = 20.0;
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
  MessageCount = 0.0;
  sensor_msgs_NavSatFixStruct(MsgStruct);
  auto structPtr = (&MsgStruct);
  SubscriberHelper =
      std::unique_ptr<MATLABROS2Subscriber<sensor_msgs::msg::NavSatFix,
                                           sensor_msgs_NavSatFixStruct_T>>(
          new MATLABROS2Subscriber<sensor_msgs::msg::NavSatFix,
                                   sensor_msgs_NavSatFixStruct_T>(
              structPtr, [this] { this->callback(); },
              [this] { this->deadline_callback(); },
              [this] { this->liveliness_callback(); },
              [this] { this->message_lost_callback(); },
              [this] { this->incompatible_qos_callback(); })); //();
  NodeHandle = node.NodeHandle;
  MATLABROS2Subscriber_createSubscriber(SubscriberHelper, node.NodeHandle,
                                        &TopicName[0], 9.0, qos_profile);
  callback();
  deadline_callback();
  liveliness_callback();
  message_lost_callback();
  incompatible_qos_callback();
  IsInitialized = true;
}

//
// Arguments    : ros2node &node
// Return Type  : void
//
void ros2subscriber::init(ros2node &node)
{
  static const char resolvedTopic[9]{'/', 'g', 'p', 's', '1',
                                     '/', 'a', 'u', 'x'};
  static const char b_cv[8]{'k', 'e', 'e', 'p', 'l', 'a', 's', 't'};
  static const char b_cv1[8]{'v', 'o', 'l', 'a', 't', 'i', 'l', 'e'};
  rmw_qos_profile_t qos_profile;
  IsInitialized = false;
  for (int i{0}; i < 9; i++) {
    TopicName[i] = resolvedTopic[i];
  }
  for (int i{0}; i < 8; i++) {
    History[i] = b_cv[i];
  }
  Depth = 10.0;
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
  MessageCount = 0.0;
  hfi_a9_heading_msgs_GnssAuxStruct(MsgStruct);
  auto structPtr = (&MsgStruct);
  SubscriberHelper = std::unique_ptr<MATLABROS2Subscriber<
      hfi_a9_heading_msgs::msg::GnssAux, hfi_a9_heading_msgs_GnssAuxStruct_T>>(
      new MATLABROS2Subscriber<hfi_a9_heading_msgs::msg::GnssAux,
                               hfi_a9_heading_msgs_GnssAuxStruct_T>(
          structPtr, [this] { this->callback(); },
          [this] { this->deadline_callback(); },
          [this] { this->liveliness_callback(); },
          [this] { this->message_lost_callback(); },
          [this] { this->incompatible_qos_callback(); })); //();
  NodeHandle = node.NodeHandle;
  MATLABROS2Subscriber_createSubscriber(SubscriberHelper, node.NodeHandle,
                                        &TopicName[0], 9.0, qos_profile);
  callback();
  deadline_callback();
  liveliness_callback();
  message_lost_callback();
  incompatible_qos_callback();
  IsInitialized = true;
}

//
// Arguments    : char receivedMsg_header_MessageType[15]
//                char receivedMsg_header_stamp_MessageType[23]
//                array<char, 2U> &receivedMsg_header_frame_id
//                double receivedMsg_position_covariance[9]
//                char statusText[7]
//                unsigned int &receivedMsg_header_stamp_nanosec
//                signed char &receivedMsg_status_status
//                double &receivedMsg_latitude
//                double &receivedMsg_longitude
//                unsigned char &receivedMsg_position_covariance_type
//                bool &status
// Return Type  : int
//
int b_ros2subscriber::receive(
    char receivedMsg_header_MessageType[15],
    char receivedMsg_header_stamp_MessageType[23],
    array<char, 2U> &receivedMsg_header_frame_id,
    double receivedMsg_position_covariance[9], char statusText[7],
    unsigned int &receivedMsg_header_stamp_nanosec,
    signed char &receivedMsg_status_status, double &receivedMsg_latitude,
    double &receivedMsg_longitude,
    unsigned char &receivedMsg_position_covariance_type, bool &status)
{
  rcl_duration_value_t tTimeoutNsec;
  ::rclcpp::Clock::SharedPtr tClock;
  ::rclcpp::Time tStop;
  double nMessages;
  unsigned int b_receivedMsg_header_stamp_nanosec;
  int loop_ub;
  int receivedMsg_header_stamp_sec;
  bool b_status;
  bool exitg1;
  nMessages = MessageCount;
  tTimeoutNsec = RCL_S_TO_NS(0.5);
  tClock = std::make_shared<rclcpp::Clock>(RCL_ROS_TIME); //();
  tStop = tClock->now() + rclcpp::Duration::from_nanoseconds(tTimeoutNsec);
  b_status = true;
  exitg1 = false;
  while (!exitg1 && (MessageCount == nMessages)) {
    ::rclcpp::Time currentTime;
    currentTime = tClock->now(); //(tClock);
    if (currentTime >= tStop) {
      b_status = false;
      exitg1 = true;
    }
  }
  getStatusText(b_status, &statusText[0]);
  MATLABROS2Subscriber_lock(SubscriberHelper);
  for (int i{0}; i < 15; i++) {
    receivedMsg_header_MessageType[i] = MsgStruct.header.MessageType[i];
  }
  for (int i{0}; i < 23; i++) {
    receivedMsg_header_stamp_MessageType[i] =
        MsgStruct.header.stamp.MessageType[i];
  }
  receivedMsg_header_stamp_sec = MsgStruct.header.stamp.sec;
  b_receivedMsg_header_stamp_nanosec = MsgStruct.header.stamp.nanosec;
  receivedMsg_header_frame_id.set_size(1, MsgStruct.header.frame_id.size(1));
  loop_ub = MsgStruct.header.frame_id.size(1);
  for (int i{0}; i < loop_ub; i++) {
    receivedMsg_header_frame_id[i] = MsgStruct.header.frame_id[i];
  }
  double b_receivedMsg_longitude;
  unsigned char b_receivedMsg_position_covariance_type;
  signed char b_receivedMsg_status_status;
  b_receivedMsg_status_status = MsgStruct.status.status;
  nMessages = MsgStruct.latitude;
  b_receivedMsg_longitude = MsgStruct.longitude;
  std::copy(&MsgStruct.position_covariance[0],
            &MsgStruct.position_covariance[9],
            &receivedMsg_position_covariance[0]);
  b_receivedMsg_position_covariance_type = MsgStruct.position_covariance_type;
  MATLABROS2Subscriber_unlock(SubscriberHelper);
  receivedMsg_header_stamp_nanosec = b_receivedMsg_header_stamp_nanosec;
  receivedMsg_status_status = b_receivedMsg_status_status;
  receivedMsg_latitude = nMessages;
  receivedMsg_longitude = b_receivedMsg_longitude;
  receivedMsg_position_covariance_type = b_receivedMsg_position_covariance_type;
  status = b_status;
  return receivedMsg_header_stamp_sec;
}

} // namespace coder

//
// File trailer for ros2subscriber.cpp
//
// [EOF]
//
