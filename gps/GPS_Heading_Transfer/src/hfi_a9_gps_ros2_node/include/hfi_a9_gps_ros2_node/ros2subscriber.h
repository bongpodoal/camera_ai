//
// Academic License - for use in teaching, academic research, and meeting
// course requirements at degree granting institutions only.  Not for
// government, commercial, or other organizational use.
// File: ros2subscriber.h
//
// MATLAB Coder version            : 26.2
// C/C++ source code generated on  : 2026-11-12 22:44:20
//

#ifndef ROS2SUBSCRIBER_H
#define ROS2SUBSCRIBER_H

// Include Files
#include "hfi_a9_gps_ros2_node_types.h"
#include "rtwtypes.h"
#include "coder_array.h"
#include "mlros2_node.h"
#include "mlros2_sub.h"
#include <cstddef>
#include <cstdlib>

// Type Declarations
namespace coder {
class ros2node;

}

// Type Definitions
namespace coder {
class ros2subscriber {
public:
  void init(ros2node &node);
  void callback();
  void deadline_callback();
  void liveliness_callback();
  void message_lost_callback();
  void incompatible_qos_callback();
  int get_LatestMessage(unsigned int &lastSubMsg_header_stamp_nanosec,
                        bool &lastSubMsg_rtk_status_valid,
                        unsigned char &lastSubMsg_rtk_status,
                        bool &lastSubMsg_signed_speed_valid,
                        double &lastSubMsg_signed_speed_mps);
  char TopicName[9];
  char History[8];
  double Depth;
  char Reliability[10];
  char Durability[8];
  double Deadline;
  double Lifespan;
  char Liveliness[9];
  double LeaseDuration;
  bool AvoidROSNamespaceConventions;
  double MessageCount;

private:
  std::unique_ptr<MATLABROS2Subscriber<hfi_a9_heading_msgs::msg::GnssAux,
                                       hfi_a9_heading_msgs_GnssAuxStruct_T>>
      SubscriberHelper;
  rclcpp::Node::SharedPtr NodeHandle;
  hfi_a9_heading_msgs_GnssAuxStruct_T MsgStruct;
  bool IsInitialized;
};

class b_ros2subscriber {
public:
  void init(ros2node &node);
  void callback();
  void deadline_callback();
  void liveliness_callback();
  void message_lost_callback();
  void incompatible_qos_callback();
  int receive(char receivedMsg_header_MessageType[15],
              char receivedMsg_header_stamp_MessageType[23],
              array<char, 2U> &receivedMsg_header_frame_id,
              double receivedMsg_position_covariance[9], char statusText[7],
              unsigned int &receivedMsg_header_stamp_nanosec,
              signed char &receivedMsg_status_status,
              double &receivedMsg_latitude, double &receivedMsg_longitude,
              unsigned char &receivedMsg_position_covariance_type,
              bool &status);
  char TopicName[9];
  char History[8];
  double Depth;
  char Reliability[10];
  char Durability[8];
  double Deadline;
  double Lifespan;
  char Liveliness[9];
  double LeaseDuration;
  bool AvoidROSNamespaceConventions;
  double MessageCount;

private:
  std::unique_ptr<MATLABROS2Subscriber<sensor_msgs::msg::NavSatFix,
                                       sensor_msgs_NavSatFixStruct_T>>
      SubscriberHelper;
  rclcpp::Node::SharedPtr NodeHandle;
  sensor_msgs_NavSatFixStruct_T MsgStruct;
  bool IsInitialized;
};

} // namespace coder

#endif
//
// File trailer for ros2subscriber.h
//
// [EOF]
//
