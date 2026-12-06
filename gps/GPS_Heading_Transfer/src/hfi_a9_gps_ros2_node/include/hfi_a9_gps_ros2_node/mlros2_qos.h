// Copyright 2021-2025 The MathWorks, Inc.
#ifndef _MLROS2_QOS_H
#define _MLROS2_QOS_H

#include "rclcpp/rclcpp.hpp"
#include "rclcpp/qos.hpp"

/**
* Macro to set QOS Values
* @param qosStruct QOS profile structure
* @param _history history setting.
* @param _depth depth which contains queue size.
* @param _durability durability setting.
* @param _reliability reliablity setting
* @param _deadline deadline setting.
* @param _lifespan lifespan setting.
* @param _liveliness liveliness setting.
* @param _lease_duration lease duration setting.
* @param _avoid_ros_namespace_conventions avoid ROS namespace conventions setting.
*/
#ifndef SET_QOS_VALUES
#define SET_QOS_VALUES(qosStruct, _history, _depth, _durability, _reliability, _deadline \
, _lifespan, _liveliness, _lease_duration, _avoid_ros_namespace_conventions)             \
    {                                                                                    \
        qosStruct.history = _history;                                                    \
        qosStruct.depth = _depth;                                                        \
        qosStruct.durability = _durability;                                              \
        qosStruct.reliability = _reliability;                                            \
        qosStruct.deadline.sec = _deadline.sec;                                          \
        qosStruct.deadline.nsec = _deadline.nsec;                                        \
        qosStruct.lifespan.sec = _lifespan.sec;                                          \
        qosStruct.lifespan.nsec = _lifespan.nsec;                                        \
        qosStruct.liveliness = _liveliness;                                              \
        qosStruct.liveliness_lease_duration.sec = _lease_duration.sec;                   \
        qosStruct.liveliness_lease_duration.nsec = _lease_duration.nsec;                 \
        qosStruct.avoid_ros_namespace_conventions = _avoid_ros_namespace_conventions;    \
    }
#endif

// Get QOS Settings from RMW
inline rclcpp::QoS getQOSSettingsFromRMW(const rmw_qos_profile_t& qosProfile) {
  // pull in history & depth
  auto init = rclcpp::QoSInitialization::from_rmw(qosProfile);

  // set durability, reliability, deadline, lifespan, liveliness policy and lease duration,avoid ROS namespace convention
  rclcpp::QoS qos(init, qosProfile);

  return qos;
}

#endif
