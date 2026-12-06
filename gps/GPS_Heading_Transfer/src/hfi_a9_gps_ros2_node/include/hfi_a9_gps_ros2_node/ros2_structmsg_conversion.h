#ifndef _ROS2_STRUCTMSG_CONVERSION_H_
#define _ROS2_STRUCTMSG_CONVERSION_H_

#include <builtin_interfaces/msg/time.hpp>
#include <geometry_msgs/msg/point.hpp>
#include <geometry_msgs/msg/pose.hpp>
#include <geometry_msgs/msg/pose_stamped.hpp>
#include <geometry_msgs/msg/quaternion.hpp>
#include <halla_waypoint_msgs/msg/external_heading.hpp>
#include <hfi_a9_heading_msgs/msg/gnss_aux.hpp>
#include <hfi_a9_heading_msgs/msg/gnss_course.hpp>
#include <hfi_a9_heading_msgs/msg/heading.hpp>
#include <hfi_a9_heading_msgs/msg/heading_status.hpp>
#include <sensor_msgs/msg/nav_sat_fix.hpp>
#include <sensor_msgs/msg/nav_sat_status.hpp>
#include <std_msgs/msg/header.hpp>
#include "hfi_a9_gps_ros2_node_types.h"
#include "mlros2_msgconvert_utils.h"


void struct2msg(builtin_interfaces::msg::Time& msgPtr, builtin_interfaces_TimeStruct_T const* structPtr);
void msg2struct(builtin_interfaces_TimeStruct_T* structPtr, const builtin_interfaces::msg::Time& msgPtr);

void struct2msg(geometry_msgs::msg::Point& msgPtr, geometry_msgs_PointStruct_T const* structPtr);
void msg2struct(geometry_msgs_PointStruct_T* structPtr, const geometry_msgs::msg::Point& msgPtr);

void struct2msg(geometry_msgs::msg::Pose& msgPtr, geometry_msgs_PoseStruct_T const* structPtr);
void msg2struct(geometry_msgs_PoseStruct_T* structPtr, const geometry_msgs::msg::Pose& msgPtr);

void struct2msg(geometry_msgs::msg::PoseStamped& msgPtr, geometry_msgs_PoseStampedStruct_T const* structPtr);
void msg2struct(geometry_msgs_PoseStampedStruct_T* structPtr, const geometry_msgs::msg::PoseStamped& msgPtr);

void struct2msg(geometry_msgs::msg::Quaternion& msgPtr, geometry_msgs_QuaternionStruct_T const* structPtr);
void msg2struct(geometry_msgs_QuaternionStruct_T* structPtr, const geometry_msgs::msg::Quaternion& msgPtr);

void struct2msg(halla_waypoint_msgs::msg::ExternalHeading& msgPtr, halla_waypoint_msgs_ExternalHeadingStruct_T const* structPtr);
void msg2struct(halla_waypoint_msgs_ExternalHeadingStruct_T* structPtr, const halla_waypoint_msgs::msg::ExternalHeading& msgPtr);

void struct2msg(hfi_a9_heading_msgs::msg::GnssAux& msgPtr, hfi_a9_heading_msgs_GnssAuxStruct_T const* structPtr);
void msg2struct(hfi_a9_heading_msgs_GnssAuxStruct_T* structPtr, const hfi_a9_heading_msgs::msg::GnssAux& msgPtr);

void struct2msg(hfi_a9_heading_msgs::msg::GnssCourse& msgPtr, hfi_a9_heading_msgs_GnssCourseStruct_T const* structPtr);
void msg2struct(hfi_a9_heading_msgs_GnssCourseStruct_T* structPtr, const hfi_a9_heading_msgs::msg::GnssCourse& msgPtr);

void struct2msg(hfi_a9_heading_msgs::msg::Heading& msgPtr, hfi_a9_heading_msgs_HeadingStruct_T const* structPtr);
void msg2struct(hfi_a9_heading_msgs_HeadingStruct_T* structPtr, const hfi_a9_heading_msgs::msg::Heading& msgPtr);

void struct2msg(hfi_a9_heading_msgs::msg::HeadingStatus& msgPtr, hfi_a9_heading_msgs_HeadingStatusStruct_T const* structPtr);
void msg2struct(hfi_a9_heading_msgs_HeadingStatusStruct_T* structPtr, const hfi_a9_heading_msgs::msg::HeadingStatus& msgPtr);

void struct2msg(sensor_msgs::msg::NavSatFix& msgPtr, sensor_msgs_NavSatFixStruct_T const* structPtr);
void msg2struct(sensor_msgs_NavSatFixStruct_T* structPtr, const sensor_msgs::msg::NavSatFix& msgPtr);

void struct2msg(sensor_msgs::msg::NavSatStatus& msgPtr, sensor_msgs_NavSatStatusStruct_T const* structPtr);
void msg2struct(sensor_msgs_NavSatStatusStruct_T* structPtr, const sensor_msgs::msg::NavSatStatus& msgPtr);

void struct2msg(std_msgs::msg::Header& msgPtr, std_msgs_HeaderStruct_T const* structPtr);
void msg2struct(std_msgs_HeaderStruct_T* structPtr, const std_msgs::msg::Header& msgPtr);


#endif
