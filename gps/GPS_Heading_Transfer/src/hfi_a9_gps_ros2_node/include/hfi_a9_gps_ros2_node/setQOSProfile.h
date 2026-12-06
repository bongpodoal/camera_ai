//
// Academic License - for use in teaching, academic research, and meeting
// course requirements at degree granting institutions only.  Not for
// government, commercial, or other organizational use.
// File: setQOSProfile.h
//
// MATLAB Coder version            : 26.2
// C/C++ source code generated on  : 2026-11-12 22:44:20
//

#ifndef SETQOSPROFILE_H
#define SETQOSPROFILE_H

// Include Files
#include "rtwtypes.h"
#include "rmw/qos_profiles.h"
#include <cstddef>
#include <cstdlib>

// Function Declarations
namespace coder {
namespace ros {
namespace ros2 {
namespace internal {
rmw_qos_profile_t b_setQOSProfile(rmw_qos_profile_t rmwProfile, double qosDepth,
                                  const char qosReliability[8],
                                  double qosDeadline, double qosLifespan,
                                  const char qosLiveliness[9],
                                  double qosLeaseDuration,
                                  bool qosAvoidROSNamespaceConventions);

rmw_qos_profile_t setQOSProfile(rmw_qos_profile_t rmwProfile, double qosDepth,
                                double qosDeadline, double qosLifespan,
                                const char qosLiveliness[9],
                                double qosLeaseDuration,
                                bool qosAvoidROSNamespaceConventions);

} // namespace internal
} // namespace ros2
} // namespace ros
} // namespace coder

#endif
//
// File trailer for setQOSProfile.h
//
// [EOF]
//
