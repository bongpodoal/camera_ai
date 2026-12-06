//
// Academic License - for use in teaching, academic research, and meeting
// course requirements at degree granting institutions only.  Not for
// government, commercial, or other organizational use.
// File: ros2publisher.h
//
// MATLAB Coder version            : 26.2
// C/C++ source code generated on  : 2026-11-12 22:44:20
//

#ifndef ROS2PUBLISHER_H
#define ROS2PUBLISHER_H

// Include Files
#include "rtwtypes.h"
#include "mlros2_node.h"
#include "mlros2_pub.h"
#include <cstddef>
#include <cstdlib>

// Type Declarations
namespace coder {
class ros2node;

}

// Type Definitions
namespace coder {
class ros2publisher {
public:
  void init(ros2node &node);
  void deadline_callback();
  void liveliness_callback();
  void incompatible_qos_callback();
  char TopicName[20];
  char History[8];
  double Depth;
  char Reliability[8];
  char Durability[8];
  double Deadline;
  double Lifespan;
  char Liveliness[9];
  double LeaseDuration;
  bool AvoidROSNamespaceConventions;
  std::unique_ptr<MATLABROS2Publisher<hfi_a9_heading_msgs::msg::GnssCourse,
                                      hfi_a9_heading_msgs_GnssCourseStruct_T>>
      PublisherHelper;

private:
  rclcpp::Node::SharedPtr NodeHandle;
  bool IsInitialized;
};

class b_ros2publisher {
public:
  void init(ros2node &node);
  void deadline_callback();
  void liveliness_callback();
  void incompatible_qos_callback();
  char TopicName[17];
  char History[8];
  double Depth;
  char Reliability[8];
  char Durability[8];
  double Deadline;
  double Lifespan;
  char Liveliness[9];
  double LeaseDuration;
  bool AvoidROSNamespaceConventions;
  std::unique_ptr<MATLABROS2Publisher<hfi_a9_heading_msgs::msg::Heading,
                                      hfi_a9_heading_msgs_HeadingStruct_T>>
      PublisherHelper;

private:
  rclcpp::Node::SharedPtr NodeHandle;
  bool IsInitialized;
};

class c_ros2publisher {
public:
  void init(ros2node &node);
  void deadline_callback();
  void liveliness_callback();
  void incompatible_qos_callback();
  char TopicName[26];
  char History[8];
  double Depth;
  char Reliability[10];
  char Durability[8];
  double Deadline;
  double Lifespan;
  char Liveliness[9];
  double LeaseDuration;
  bool AvoidROSNamespaceConventions;
  std::unique_ptr<
      MATLABROS2Publisher<halla_waypoint_msgs::msg::ExternalHeading,
                          halla_waypoint_msgs_ExternalHeadingStruct_T>>
      PublisherHelper;

private:
  rclcpp::Node::SharedPtr NodeHandle;
  bool IsInitialized;
};

class d_ros2publisher {
public:
  void init(ros2node &node);
  void deadline_callback();
  void liveliness_callback();
  void incompatible_qos_callback();
  char TopicName[22];
  char History[8];
  double Depth;
  char Reliability[8];
  char Durability[8];
  double Deadline;
  double Lifespan;
  char Liveliness[9];
  double LeaseDuration;
  bool AvoidROSNamespaceConventions;
  std::unique_ptr<MATLABROS2Publisher<geometry_msgs::msg::PoseStamped,
                                      geometry_msgs_PoseStampedStruct_T>>
      PublisherHelper;

private:
  rclcpp::Node::SharedPtr NodeHandle;
  bool IsInitialized;
};

class e_ros2publisher {
public:
  void init(ros2node &node);
  void deadline_callback();
  void liveliness_callback();
  void incompatible_qos_callback();
  char TopicName[15];
  char History[8];
  double Depth;
  char Reliability[8];
  char Durability[8];
  double Deadline;
  double Lifespan;
  char Liveliness[9];
  double LeaseDuration;
  bool AvoidROSNamespaceConventions;
  std::unique_ptr<
      MATLABROS2Publisher<hfi_a9_heading_msgs::msg::HeadingStatus,
                          hfi_a9_heading_msgs_HeadingStatusStruct_T>>
      PublisherHelper;

private:
  rclcpp::Node::SharedPtr NodeHandle;
  bool IsInitialized;
};

} // namespace coder

#endif
//
// File trailer for ros2publisher.h
//
// [EOF]
//
