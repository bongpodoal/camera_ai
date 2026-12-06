//
// Academic License - for use in teaching, academic research, and meeting
// course requirements at degree granting institutions only.  Not for
// government, commercial, or other organizational use.
// File: setQOSProfile.cpp
//
// MATLAB Coder version            : 26.2
// C/C++ source code generated on  : 2026-11-12 22:44:20
//

// Include Files
#include "setQOSProfile.h"
#include "hfi_a9_gps_ros2_node_data.h"
#include "hfi_a9_gps_ros2_node_types.h"
#include "rt_nonfinite.h"
#include "mlros2_qos.h"
#include "rmw/qos_profiles.h"
#include "rmw/types.h"
#include <cmath>

// Function Definitions
//
// Arguments    : rmw_qos_profile_t rmwProfile
//                double qosDepth
//                const char qosReliability[8]
//                double qosDeadline
//                double qosLifespan
//                const char qosLiveliness[9]
//                double qosLeaseDuration
//                bool qosAvoidROSNamespaceConventions
// Return Type  : rmw_qos_profile_t
//
namespace coder {
namespace ros {
namespace ros2 {
namespace internal {
rmw_qos_profile_t b_setQOSProfile(rmw_qos_profile_t rmwProfile, double qosDepth,
                                  const char qosReliability[8],
                                  double qosDeadline, double qosLifespan,
                                  const char qosLiveliness[9],
                                  double qosLeaseDuration,
                                  bool qosAvoidROSNamespaceConventions)
{
  static const char b_cv[8]{'r', 'e', 'l', 'i', 'a', 'b', 'l', 'e'};
  rmw_qos_liveliness_policy_t liveliness;
  rmw_qos_reliability_policy_t reliability;
  struct_T deadline;
  struct_T lifespan;
  struct_T liveliness_lease_duration;
  double sec;
  int b_k;
  char b_s[9];
  char s[8];
  char c;
  bool p;
  for (int k{0}; k < 8; k++) {
    c = qosReliability[k];
    s[k] = c;
    if ((c >= 'A') && (c <= 'Z')) {
      s[k] = static_cast<char>(static_cast<unsigned int>(c) + 32U);
    }
  }
  p = true;
  b_k = 0;
  while (b_k < 8) {
    if (s[b_k] != b_cv[b_k]) {
      p = false;
      break;
    } else {
      b_k++;
    }
  }
  if (p) {
    reliability = RMW_QOS_POLICY_RELIABILITY_RELIABLE;
  } else {
    reliability = RMW_QOS_POLICY_RELIABILITY_BEST_EFFORT;
  }
  for (int k{0}; k < 9; k++) {
    c = qosLiveliness[k];
    b_s[k] = c;
    if ((c >= 'A') && (c <= 'Z')) {
      b_s[k] = static_cast<char>(static_cast<unsigned int>(c) + 32U);
    }
  }
  p = true;
  b_k = 0;
  while (b_k < 9) {
    if (b_s[b_k] != cv1[b_k]) {
      p = false;
      break;
    } else {
      b_k++;
    }
  }
  if (p) {
    liveliness = RMW_QOS_POLICY_LIVELINESS_AUTOMATIC;
  } else {
    liveliness = RMW_QOS_POLICY_LIVELINESS_MANUAL_BY_TOPIC;
  }
  sec = std::floor(qosDeadline);
  deadline.nsec = (qosDeadline - sec) * 1.0E+9;
  deadline.sec = sec;
  sec = std::floor(qosLifespan);
  lifespan.nsec = (qosLifespan - sec) * 1.0E+9;
  lifespan.sec = sec;
  sec = std::floor(qosLeaseDuration);
  liveliness_lease_duration.nsec = (qosLeaseDuration - sec) * 1.0E+9;
  liveliness_lease_duration.sec = sec;
  SET_QOS_VALUES(rmwProfile, RMW_QOS_POLICY_HISTORY_KEEP_LAST,
                 static_cast<size_t>(qosDepth),
                 RMW_QOS_POLICY_DURABILITY_VOLATILE, reliability, deadline,
                 lifespan, liveliness, liveliness_lease_duration,
                 (bool)qosAvoidROSNamespaceConventions);
  return rmwProfile;
}

//
// Arguments    : rmw_qos_profile_t rmwProfile
//                double qosDepth
//                double qosDeadline
//                double qosLifespan
//                const char qosLiveliness[9]
//                double qosLeaseDuration
//                bool qosAvoidROSNamespaceConventions
// Return Type  : rmw_qos_profile_t
//
rmw_qos_profile_t setQOSProfile(rmw_qos_profile_t rmwProfile, double qosDepth,
                                double qosDeadline, double qosLifespan,
                                const char qosLiveliness[9],
                                double qosLeaseDuration,
                                bool qosAvoidROSNamespaceConventions)
{
  rmw_qos_liveliness_policy_t liveliness;
  struct_T deadline;
  struct_T lifespan;
  struct_T liveliness_lease_duration;
  double sec;
  int b_k;
  char s[9];
  bool p;
  for (int k{0}; k < 9; k++) {
    char c;
    c = qosLiveliness[k];
    s[k] = c;
    if ((c >= 'A') && (c <= 'Z')) {
      s[k] = static_cast<char>(static_cast<unsigned int>(c) + 32U);
    }
  }
  p = true;
  b_k = 0;
  while (b_k < 9) {
    if (s[b_k] != cv1[b_k]) {
      p = false;
      break;
    } else {
      b_k++;
    }
  }
  if (p) {
    liveliness = RMW_QOS_POLICY_LIVELINESS_AUTOMATIC;
  } else {
    liveliness = RMW_QOS_POLICY_LIVELINESS_MANUAL_BY_TOPIC;
  }
  sec = std::floor(qosDeadline);
  deadline.nsec = (qosDeadline - sec) * 1.0E+9;
  deadline.sec = sec;
  sec = std::floor(qosLifespan);
  lifespan.nsec = (qosLifespan - sec) * 1.0E+9;
  lifespan.sec = sec;
  sec = std::floor(qosLeaseDuration);
  liveliness_lease_duration.nsec = (qosLeaseDuration - sec) * 1.0E+9;
  liveliness_lease_duration.sec = sec;
  SET_QOS_VALUES(
      rmwProfile, RMW_QOS_POLICY_HISTORY_KEEP_LAST,
      static_cast<size_t>(qosDepth), RMW_QOS_POLICY_DURABILITY_VOLATILE,
      RMW_QOS_POLICY_RELIABILITY_BEST_EFFORT, deadline, lifespan, liveliness,
      liveliness_lease_duration, (bool)qosAvoidROSNamespaceConventions);
  return rmwProfile;
}

} // namespace internal
} // namespace ros2
} // namespace ros
} // namespace coder

//
// File trailer for setQOSProfile.cpp
//
// [EOF]
//
