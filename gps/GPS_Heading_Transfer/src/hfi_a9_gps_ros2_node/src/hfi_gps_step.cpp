//
// Academic License - for use in teaching, academic research, and meeting
// course requirements at degree granting institutions only.  Not for
// government, commercial, or other organizational use.
// File: hfi_gps_step.cpp
//
// MATLAB Coder version            : 26.2
// C/C++ source code generated on  : 2026-11-12 22:44:20
//

// Include Files
#include "hfi_gps_step.h"
#include "atan2.h"
#include "hfi_a9_gps_ros2_node_internal_types.h"
#include "hypot.h"
#include "mod.h"
#include "rt_nonfinite.h"
#include <cmath>

// Function Definitions
//
// HFI_GPS_STEP Position baseline to departure-relative GNSS course.
//  The navigation bearing is atan2(dE,dN), then converted to REP-103 ENU yaw.
//
// Arguments    : c_struct_T &state
//                double stampSec
//                double latitudeDeg
//                double longitudeDeg
//                double positionSigmaM
//                bool fixValid
//                bool signedSpeedValid
//                double signedSpeedMps
// Return Type  : b_struct_T
//
b_struct_T hfi_gps_step(c_struct_T &state, double stampSec, double latitudeDeg,
                        double longitudeDeg, double positionSigmaM,
                        bool fixValid, bool signedSpeedValid,
                        double signedSpeedMps)
{
  b_struct_T out;
  unsigned int q0;
  unsigned int qY;
  out.valid = false;
  out.headingRad = rtNaN;
  out.displayHeadingDeg = rtNaN;
  out.varianceRad2 = rtNaN;
  out.groundSpeedMps = rtNaN;
  out.baselineM = rtNaN;
  out.measurementStampSec = rtNaN;
  out.sequence = 0U;
  q0 = state.fixCount;
  qY = q0 + 1U;
  if (q0 + 1U < q0) {
    qY = MAX_uint32_T;
  }
  state.fixCount = qY;
  if (!std::isinf(latitudeDeg) && !std::isnan(latitudeDeg) &&
      (!std::isinf(longitudeDeg) && !std::isnan(longitudeDeg))) {
    if ((std::abs(latitudeDeg) > 90.0) || (std::abs(longitudeDeg) > 180.0)) {
      out.statusCode = 6U;
      q0 = state.rejectedCount;
      qY = q0 + 1U;
      if (q0 + 1U < q0) {
        qY = MAX_uint32_T;
      }
      state.rejectedCount = qY;
    } else if (!fixValid) {
      out.statusCode = 2U;
      q0 = state.rejectedCount;
      qY = q0 + 1U;
      if (q0 + 1U < q0) {
        qY = MAX_uint32_T;
      }
      state.rejectedCount = qY;
    } else if (signedSpeedValid && (signedSpeedMps < -0.2)) {
      out.statusCode = 4U;
      q0 = state.rejectedCount;
      qY = q0 + 1U;
      if (q0 + 1U < q0) {
        qY = MAX_uint32_T;
      }
      state.rejectedCount = qY;
    } else {
      double lat1;
      double lat2;
      bool guard1;
      if (std::isinf(positionSigmaM) || std::isnan(positionSigmaM) ||
          !(positionSigmaM > 0.0)) {
        positionSigmaM = 0.03;
      }
      //  Reset history on non-monotonic timestamps or a position jump.
      guard1 = false;
      if (state.count > 0U) {
        if (stampSec <= state.time[static_cast<int>(state.count) - 1]) {
          state.count = 1U;
          state.time[0] = stampSec;
          state.latitudeDeg[0] = latitudeDeg;
          state.longitudeDeg[0] = longitudeDeg;
          state.sigmaM[0] = positionSigmaM;
          out.statusCode = 7U;
          q0 = state.rejectedCount;
          qY = q0 + 1U;
          if (q0 + 1U < q0) {
            qY = MAX_uint32_T;
          }
          state.rejectedCount = qY;
        } else {
          // HFI_LOCAL_DISPLACEMENT Equirectangular local tangent approximation.
          lat1 = state.latitudeDeg[static_cast<int>(state.count) - 1] *
                 3.141592653589793 / 180.0;
          lat2 = latitudeDeg * 3.141592653589793 / 180.0;
          lat1 = coder::b_hypot(
              6.378137E+6 * std::cos(0.5 * (lat1 + lat2)) *
                  (longitudeDeg -
                   state.longitudeDeg[static_cast<int>(state.count) - 1]) *
                  3.141592653589793 / 180.0,
              6.378137E+6 * (lat2 - lat1));
          if ((lat1 > 20.0) ||
              (lat1 /
                   (stampSec - state.time[static_cast<int>(state.count) - 1]) >
               15.0)) {
            state.count = 1U;
            state.time[0] = stampSec;
            state.latitudeDeg[0] = latitudeDeg;
            state.longitudeDeg[0] = longitudeDeg;
            state.sigmaM[0] = positionSigmaM;
            out.statusCode = 8U;
            q0 = state.rejectedCount;
            qY = q0 + 1U;
            if (q0 + 1U < q0) {
              qY = MAX_uint32_T;
            }
            state.rejectedCount = qY;
          } else {
            guard1 = true;
          }
        }
      } else {
        guard1 = true;
      }
      if (guard1) {
        int i;
        unsigned int previousIndex;
        if (state.count < 128U) {
          q0 = state.count;
          qY = q0 + 1U;
          if (q0 + 1U < q0) {
            qY = MAX_uint32_T;
          }
          state.count = qY;
        } else {
          for (int k{0}; k < 127; k++) {
            state.time[k] = state.time[k + 1];
            state.latitudeDeg[k] = state.latitudeDeg[k + 1];
            state.longitudeDeg[k] = state.longitudeDeg[k + 1];
            state.sigmaM[k] = state.sigmaM[k + 1];
          }
        }
        state.time[static_cast<int>(state.count) - 1] = stampSec;
        state.latitudeDeg[static_cast<int>(state.count) - 1] = latitudeDeg;
        state.longitudeDeg[static_cast<int>(state.count) - 1] = longitudeDeg;
        state.sigmaM[static_cast<int>(state.count) - 1] = positionSigmaM;
        previousIndex = 0U;
        i = static_cast<int>(state.count);
        for (int k{0}; k < i; k++) {
          if (state.time[k] <= stampSec - 2.0) {
            previousIndex = static_cast<unsigned int>(k) + 1U;
          }
        }
        if (previousIndex == 0U) {
          out.statusCode = 1U;
        } else {
          double interval;
          interval = stampSec - state.time[static_cast<int>(previousIndex) - 1];
          if (std::abs(interval - 2.0) > 0.75) {
            out.statusCode = 9U;
            q0 = state.rejectedCount;
            qY = q0 + 1U;
            if (q0 + 1U < q0) {
              qY = MAX_uint32_T;
            }
            state.rejectedCount = qY;
          } else {
            double distance;
            double north;
            // HFI_LOCAL_DISPLACEMENT Equirectangular local tangent
            // approximation.
            lat1 = state.latitudeDeg[static_cast<int>(previousIndex) - 1] *
                   3.141592653589793 / 180.0;
            lat2 = latitudeDeg * 3.141592653589793 / 180.0;
            north = 6.378137E+6 * (lat2 - lat1);
            lat2 = 6.378137E+6 * std::cos(0.5 * (lat1 + lat2)) *
                   (longitudeDeg -
                    state.longitudeDeg[static_cast<int>(previousIndex) - 1]) *
                   3.141592653589793 / 180.0;
            distance = coder::b_hypot(lat2, north);
            lat1 = distance / interval;
            out.groundSpeedMps = lat1;
            out.baselineM = distance;
            if (distance < 0.25) {
              out.statusCode = 10U;
            } else if (lat1 < (0.5 / 3.6)) {
              out.statusCode = 11U;
            } else if (lat1 > 15.0) {
              out.statusCode = 12U;
              q0 = state.rejectedCount;
              qY = q0 + 1U;
              if (q0 + 1U < q0) {
                qY = MAX_uint32_T;
              }
              state.rejectedCount = qY;
            } else {
              lat1 = coder::b_atan2(lat2, north);
              lat2 = coder::b_mod((1.5707963267948966 - lat1) +
                                  3.141592653589793) -
                     3.141592653589793;
              if (!state.hasReference) {
                state.hasReference = true;
              }
              //  Waypoint consumes absolute Local ENU yaw: East=0, North=+pi/2
              //  and counter-clockwise positive. Do not subtract the first
              //  valid course.
              lat1 = coder::b_atan2(
                  coder::b_hypot(
                      state.sigmaM[static_cast<int>(previousIndex) - 1],
                      positionSigmaM),
                  distance);
              q0 = state.sequence;
              qY = q0 + 1U;
              if (q0 + 1U < q0) {
                qY = MAX_uint32_T;
              }
              state.sequence = qY;
              q0 = state.validCount;
              qY = q0 + 1U;
              if (q0 + 1U < q0) {
                qY = MAX_uint32_T;
              }
              state.validCount = qY;
              out.valid = true;
              out.statusCode = 0U;
              out.headingRad = lat2;
              out.displayHeadingDeg = -lat2 * 180.0 / 3.141592653589793;
              out.varianceRad2 = lat1 * lat1 + 0.00024674011002723397;
              out.measurementStampSec =
                  0.5 *
                  (state.time[static_cast<int>(previousIndex) - 1] + stampSec);
              out.sequence = state.sequence;
            }
          }
        }
      }
    }
  } else {
    out.statusCode = 5U;
    q0 = state.rejectedCount;
    qY = q0 + 1U;
    if (q0 + 1U < q0) {
      qY = MAX_uint32_T;
    }
    state.rejectedCount = qY;
  }
  return out;
}

//
// File trailer for hfi_gps_step.cpp
//
// [EOF]
//
