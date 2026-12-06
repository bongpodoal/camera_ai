#include "ros2_structmsg_conversion.h"


// Conversions between builtin_interfaces_TimeStruct_T and builtin_interfaces::msg::Time

void struct2msg(builtin_interfaces::msg::Time& msgPtr, builtin_interfaces_TimeStruct_T const* structPtr)
{
  const std::string rosMessageType("builtin_interfaces/Time");

  msgPtr.nanosec =  structPtr->nanosec;
  msgPtr.sec =  structPtr->sec;
}

void msg2struct(builtin_interfaces_TimeStruct_T* structPtr, const builtin_interfaces::msg::Time& msgPtr)
{
  const std::string rosMessageType("builtin_interfaces/Time");

  structPtr->nanosec =  msgPtr.nanosec;
  structPtr->sec =  msgPtr.sec;
}


// Conversions between geometry_msgs_PointStruct_T and geometry_msgs::msg::Point

void struct2msg(geometry_msgs::msg::Point& msgPtr, geometry_msgs_PointStruct_T const* structPtr)
{
  const std::string rosMessageType("geometry_msgs/Point");

  msgPtr.x =  structPtr->x;
  msgPtr.y =  structPtr->y;
  msgPtr.z =  structPtr->z;
}

void msg2struct(geometry_msgs_PointStruct_T* structPtr, const geometry_msgs::msg::Point& msgPtr)
{
  const std::string rosMessageType("geometry_msgs/Point");

  structPtr->x =  msgPtr.x;
  structPtr->y =  msgPtr.y;
  structPtr->z =  msgPtr.z;
}


// Conversions between geometry_msgs_PoseStruct_T and geometry_msgs::msg::Pose

void struct2msg(geometry_msgs::msg::Pose& msgPtr, geometry_msgs_PoseStruct_T const* structPtr)
{
  const std::string rosMessageType("geometry_msgs/Pose");

  struct2msg(msgPtr.orientation, &structPtr->orientation);
  struct2msg(msgPtr.position, &structPtr->position);
}

void msg2struct(geometry_msgs_PoseStruct_T* structPtr, const geometry_msgs::msg::Pose& msgPtr)
{
  const std::string rosMessageType("geometry_msgs/Pose");

  msg2struct(&structPtr->orientation, msgPtr.orientation);
  msg2struct(&structPtr->position, msgPtr.position);
}


// Conversions between geometry_msgs_PoseStampedStruct_T and geometry_msgs::msg::PoseStamped

void struct2msg(geometry_msgs::msg::PoseStamped& msgPtr, geometry_msgs_PoseStampedStruct_T const* structPtr)
{
  const std::string rosMessageType("geometry_msgs/PoseStamped");

  struct2msg(msgPtr.header, &structPtr->header);
  struct2msg(msgPtr.pose, &structPtr->pose);
}

void msg2struct(geometry_msgs_PoseStampedStruct_T* structPtr, const geometry_msgs::msg::PoseStamped& msgPtr)
{
  const std::string rosMessageType("geometry_msgs/PoseStamped");

  msg2struct(&structPtr->header, msgPtr.header);
  msg2struct(&structPtr->pose, msgPtr.pose);
}


// Conversions between geometry_msgs_QuaternionStruct_T and geometry_msgs::msg::Quaternion

void struct2msg(geometry_msgs::msg::Quaternion& msgPtr, geometry_msgs_QuaternionStruct_T const* structPtr)
{
  const std::string rosMessageType("geometry_msgs/Quaternion");

  msgPtr.w =  structPtr->w;
  msgPtr.x =  structPtr->x;
  msgPtr.y =  structPtr->y;
  msgPtr.z =  structPtr->z;
}

void msg2struct(geometry_msgs_QuaternionStruct_T* structPtr, const geometry_msgs::msg::Quaternion& msgPtr)
{
  const std::string rosMessageType("geometry_msgs/Quaternion");

  structPtr->w =  msgPtr.w;
  structPtr->x =  msgPtr.x;
  structPtr->y =  msgPtr.y;
  structPtr->z =  msgPtr.z;
}


// Conversions between halla_waypoint_msgs_ExternalHeadingStruct_T and halla_waypoint_msgs::msg::ExternalHeading

void struct2msg(halla_waypoint_msgs::msg::ExternalHeading& msgPtr, halla_waypoint_msgs_ExternalHeadingStruct_T const* structPtr)
{
  const std::string rosMessageType("halla_waypoint_msgs/ExternalHeading");

  struct2msg(msgPtr.header, &structPtr->header);
  msgPtr.valid =  structPtr->valid;
  msgPtr.yaw_rad =  structPtr->yaw_rad;
}

void msg2struct(halla_waypoint_msgs_ExternalHeadingStruct_T* structPtr, const halla_waypoint_msgs::msg::ExternalHeading& msgPtr)
{
  const std::string rosMessageType("halla_waypoint_msgs/ExternalHeading");

  msg2struct(&structPtr->header, msgPtr.header);
  structPtr->valid =  msgPtr.valid;
  structPtr->yaw_rad =  msgPtr.yaw_rad;
}


// Conversions between hfi_a9_heading_msgs_GnssAuxStruct_T and hfi_a9_heading_msgs::msg::GnssAux

void struct2msg(hfi_a9_heading_msgs::msg::GnssAux& msgPtr, hfi_a9_heading_msgs_GnssAuxStruct_T const* structPtr)
{
  const std::string rosMessageType("hfi_a9_heading_msgs/GnssAux");

  struct2msg(msgPtr.header, &structPtr->header);
  msgPtr.rtk_status =  structPtr->rtk_status;
  msgPtr.rtk_status_valid =  structPtr->rtk_status_valid;
  msgPtr.signed_speed_mps =  structPtr->signed_speed_mps;
  msgPtr.signed_speed_valid =  structPtr->signed_speed_valid;
}

void msg2struct(hfi_a9_heading_msgs_GnssAuxStruct_T* structPtr, const hfi_a9_heading_msgs::msg::GnssAux& msgPtr)
{
  const std::string rosMessageType("hfi_a9_heading_msgs/GnssAux");

  msg2struct(&structPtr->header, msgPtr.header);
  structPtr->rtk_status =  msgPtr.rtk_status;
  structPtr->rtk_status_valid =  msgPtr.rtk_status_valid;
  structPtr->signed_speed_mps =  msgPtr.signed_speed_mps;
  structPtr->signed_speed_valid =  msgPtr.signed_speed_valid;
}


// Conversions between hfi_a9_heading_msgs_GnssCourseStruct_T and hfi_a9_heading_msgs::msg::GnssCourse

void struct2msg(hfi_a9_heading_msgs::msg::GnssCourse& msgPtr, hfi_a9_heading_msgs_GnssCourseStruct_T const* structPtr)
{
  const std::string rosMessageType("hfi_a9_heading_msgs/GnssCourse");

  msgPtr.baseline_m =  structPtr->baseline_m;
  msgPtr.fix_status =  structPtr->fix_status;
  msgPtr.ground_speed_mps =  structPtr->ground_speed_mps;
  struct2msg(msgPtr.header, &structPtr->header);
  msgPtr.heading_rad =  structPtr->heading_rad;
  struct2msg(msgPtr.measurement_stamp, &structPtr->measurement_stamp);
  msgPtr.rtk_confirmed =  structPtr->rtk_confirmed;
  msgPtr.sequence =  structPtr->sequence;
  msgPtr.status_code =  structPtr->status_code;
  msgPtr.valid =  structPtr->valid;
  msgPtr.variance_rad2 =  structPtr->variance_rad2;
}

void msg2struct(hfi_a9_heading_msgs_GnssCourseStruct_T* structPtr, const hfi_a9_heading_msgs::msg::GnssCourse& msgPtr)
{
  const std::string rosMessageType("hfi_a9_heading_msgs/GnssCourse");

  structPtr->baseline_m =  msgPtr.baseline_m;
  structPtr->fix_status =  msgPtr.fix_status;
  structPtr->ground_speed_mps =  msgPtr.ground_speed_mps;
  msg2struct(&structPtr->header, msgPtr.header);
  structPtr->heading_rad =  msgPtr.heading_rad;
  msg2struct(&structPtr->measurement_stamp, msgPtr.measurement_stamp);
  structPtr->rtk_confirmed =  msgPtr.rtk_confirmed;
  structPtr->sequence =  msgPtr.sequence;
  structPtr->status_code =  msgPtr.status_code;
  structPtr->valid =  msgPtr.valid;
  structPtr->variance_rad2 =  msgPtr.variance_rad2;
}


// Conversions between hfi_a9_heading_msgs_HeadingStruct_T and hfi_a9_heading_msgs::msg::Heading

void struct2msg(hfi_a9_heading_msgs::msg::Heading& msgPtr, hfi_a9_heading_msgs_HeadingStruct_T const* structPtr)
{
  const std::string rosMessageType("hfi_a9_heading_msgs/Heading");

  msgPtr.bias_updating =  structPtr->bias_updating;
  msgPtr.bias_z_rad_s =  structPtr->bias_z_rad_s;
  msgPtr.display_heading_deg =  structPtr->display_heading_deg;
  struct2msg(msgPtr.header, &structPtr->header);
  msgPtr.heading_rad =  structPtr->heading_rad;
  msgPtr.source =  structPtr->source;
  msgPtr.status_code =  structPtr->status_code;
  msgPtr.valid =  structPtr->valid;
  msgPtr.variance_rad2 =  structPtr->variance_rad2;
}

void msg2struct(hfi_a9_heading_msgs_HeadingStruct_T* structPtr, const hfi_a9_heading_msgs::msg::Heading& msgPtr)
{
  const std::string rosMessageType("hfi_a9_heading_msgs/Heading");

  structPtr->bias_updating =  msgPtr.bias_updating;
  structPtr->bias_z_rad_s =  msgPtr.bias_z_rad_s;
  structPtr->display_heading_deg =  msgPtr.display_heading_deg;
  msg2struct(&structPtr->header, msgPtr.header);
  structPtr->heading_rad =  msgPtr.heading_rad;
  structPtr->source =  msgPtr.source;
  structPtr->status_code =  msgPtr.status_code;
  structPtr->valid =  msgPtr.valid;
  structPtr->variance_rad2 =  msgPtr.variance_rad2;
}


// Conversions between hfi_a9_heading_msgs_HeadingStatusStruct_T and hfi_a9_heading_msgs::msg::HeadingStatus

void struct2msg(hfi_a9_heading_msgs::msg::HeadingStatus& msgPtr, hfi_a9_heading_msgs_HeadingStatusStruct_T const* structPtr)
{
  const std::string rosMessageType("hfi_a9_heading_msgs/HeadingStatus");

  msgPtr.accepted_count =  structPtr->accepted_count;
  msgPtr.calibrated =  structPtr->calibrated;
  msgPtr.gnss_available =  structPtr->gnss_available;
  struct2msg(msgPtr.header, &structPtr->header);
  msgPtr.heading_std_rad =  structPtr->heading_std_rad;
  msgPtr.imu_available =  structPtr->imu_available;
  msgPtr.level =  structPtr->level;
  msgPtr.node_id =  structPtr->node_id;
  msgPtr.rejected_count =  structPtr->rejected_count;
  msgPtr.sample_count =  structPtr->sample_count;
  msgPtr.status_code =  structPtr->status_code;
}

void msg2struct(hfi_a9_heading_msgs_HeadingStatusStruct_T* structPtr, const hfi_a9_heading_msgs::msg::HeadingStatus& msgPtr)
{
  const std::string rosMessageType("hfi_a9_heading_msgs/HeadingStatus");

  structPtr->accepted_count =  msgPtr.accepted_count;
  structPtr->calibrated =  msgPtr.calibrated;
  structPtr->gnss_available =  msgPtr.gnss_available;
  msg2struct(&structPtr->header, msgPtr.header);
  structPtr->heading_std_rad =  msgPtr.heading_std_rad;
  structPtr->imu_available =  msgPtr.imu_available;
  structPtr->level =  msgPtr.level;
  structPtr->node_id =  msgPtr.node_id;
  structPtr->rejected_count =  msgPtr.rejected_count;
  structPtr->sample_count =  msgPtr.sample_count;
  structPtr->status_code =  msgPtr.status_code;
}


// Conversions between sensor_msgs_NavSatFixStruct_T and sensor_msgs::msg::NavSatFix

void struct2msg(sensor_msgs::msg::NavSatFix& msgPtr, sensor_msgs_NavSatFixStruct_T const* structPtr)
{
  const std::string rosMessageType("sensor_msgs/NavSatFix");

  msgPtr.altitude =  structPtr->altitude;
  struct2msg(msgPtr.header, &structPtr->header);
  msgPtr.latitude =  structPtr->latitude;
  msgPtr.longitude =  structPtr->longitude;
  convertFromStructPrimitiveArray(msgPtr.position_covariance, structPtr->position_covariance);
  msgPtr.position_covariance_type =  structPtr->position_covariance_type;
  struct2msg(msgPtr.status, &structPtr->status);
}

void msg2struct(sensor_msgs_NavSatFixStruct_T* structPtr, const sensor_msgs::msg::NavSatFix& msgPtr)
{
  const std::string rosMessageType("sensor_msgs/NavSatFix");

  structPtr->altitude =  msgPtr.altitude;
  msg2struct(&structPtr->header, msgPtr.header);
  structPtr->latitude =  msgPtr.latitude;
  structPtr->longitude =  msgPtr.longitude;
  convertToStructPrimitiveArray(structPtr->position_covariance, msgPtr.position_covariance);
  structPtr->position_covariance_type =  msgPtr.position_covariance_type;
  msg2struct(&structPtr->status, msgPtr.status);
}


// Conversions between sensor_msgs_NavSatStatusStruct_T and sensor_msgs::msg::NavSatStatus

void struct2msg(sensor_msgs::msg::NavSatStatus& msgPtr, sensor_msgs_NavSatStatusStruct_T const* structPtr)
{
  const std::string rosMessageType("sensor_msgs/NavSatStatus");

  msgPtr.service =  structPtr->service;
  msgPtr.status =  structPtr->status;
}

void msg2struct(sensor_msgs_NavSatStatusStruct_T* structPtr, const sensor_msgs::msg::NavSatStatus& msgPtr)
{
  const std::string rosMessageType("sensor_msgs/NavSatStatus");

  structPtr->service =  msgPtr.service;
  structPtr->status =  msgPtr.status;
}


// Conversions between std_msgs_HeaderStruct_T and std_msgs::msg::Header

void struct2msg(std_msgs::msg::Header& msgPtr, std_msgs_HeaderStruct_T const* structPtr)
{
  const std::string rosMessageType("std_msgs/Header");

  convertFromStructPrimitiveArray(msgPtr.frame_id, structPtr->frame_id);
  struct2msg(msgPtr.stamp, &structPtr->stamp);
}

void msg2struct(std_msgs_HeaderStruct_T* structPtr, const std_msgs::msg::Header& msgPtr)
{
  const std::string rosMessageType("std_msgs/Header");

  convertToStructPrimitiveArray(structPtr->frame_id, msgPtr.frame_id);
  msg2struct(&structPtr->stamp, msgPtr.stamp);
}


