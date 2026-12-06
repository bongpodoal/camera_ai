//
// Academic License - for use in teaching, academic research, and meeting
// course requirements at degree granting institutions only.  Not for
// government, commercial, or other organizational use.
// File: linspace.cpp
//
// MATLAB Coder version            : 26.1
// C/C++ source code generated on  : 2026-11-26 20:36:32
//

// Include Files
#include "linspace.h"
#include "rt_nonfinite.h"
#include <cmath>

// Function Definitions
//
// Arguments    : double d1
//                double d2
//                double y[30]
// Return Type  : void
//
namespace coder {
void b_linspace(double d1, double d2, double y[30])
{
  y[29] = d2;
  y[0] = d1;
  if (d1 == -d2) {
    double d2scaled;
    d2scaled = d2 / 29.0;
    for (int k{0}; k < 28; k++) {
      y[k + 1] = (2.0 * (static_cast<double>(k) + 2.0) - 31.0) * d2scaled;
    }
  } else if (((d1 < 0.0) != (d2 < 0.0)) &&
             ((std::abs(d1) > 8.988465674311579E+307) ||
              (std::abs(d2) > 8.988465674311579E+307))) {
    double d2scaled;
    double delta2;
    d2scaled = d1 / 29.0;
    delta2 = d2 / 29.0;
    for (int k{0}; k < 28; k++) {
      y[k + 1] = (d1 + delta2 * (static_cast<double>(k) + 1.0)) -
                 d2scaled * (static_cast<double>(k) + 1.0);
    }
  } else {
    double d2scaled;
    d2scaled = (d2 - d1) / 29.0;
    for (int k{0}; k < 28; k++) {
      y[k + 1] = d1 + (static_cast<double>(k) + 1.0) * d2scaled;
    }
  }
}

//
// Arguments    : double d1
//                double d2
//                double y[12]
// Return Type  : void
//
void c_linspace(double d1, double d2, double y[12])
{
  y[11] = d2;
  y[0] = d1;
  if (d1 == -d2) {
    double d2scaled;
    d2scaled = d2 / 11.0;
    for (int k{0}; k < 10; k++) {
      y[k + 1] = (2.0 * (static_cast<double>(k) + 2.0) - 13.0) * d2scaled;
    }
  } else if (((d1 < 0.0) != (d2 < 0.0)) &&
             ((std::abs(d1) > 8.988465674311579E+307) ||
              (std::abs(d2) > 8.988465674311579E+307))) {
    double d2scaled;
    double delta2;
    d2scaled = d1 / 11.0;
    delta2 = d2 / 11.0;
    for (int k{0}; k < 10; k++) {
      y[k + 1] = (d1 + delta2 * (static_cast<double>(k) + 1.0)) -
                 d2scaled * (static_cast<double>(k) + 1.0);
    }
  } else {
    double d2scaled;
    d2scaled = (d2 - d1) / 11.0;
    for (int k{0}; k < 10; k++) {
      y[k + 1] = d1 + (static_cast<double>(k) + 1.0) * d2scaled;
    }
  }
}

//
// Arguments    : double d1
//                double d2
//                double y[10]
// Return Type  : void
//
void d_linspace(double d1, double d2, double y[10])
{
  y[9] = d2;
  y[0] = d1;
  if (d1 == -d2) {
    double d2scaled;
    d2scaled = d2 / 9.0;
    for (int k{0}; k < 8; k++) {
      y[k + 1] = (2.0 * (static_cast<double>(k) + 2.0) - 11.0) * d2scaled;
    }
  } else if (((d1 < 0.0) != (d2 < 0.0)) &&
             ((std::abs(d1) > 8.988465674311579E+307) ||
              (std::abs(d2) > 8.988465674311579E+307))) {
    double d2scaled;
    double delta2;
    d2scaled = d1 / 9.0;
    delta2 = d2 / 9.0;
    for (int k{0}; k < 8; k++) {
      y[k + 1] = (d1 + delta2 * (static_cast<double>(k) + 1.0)) -
                 d2scaled * (static_cast<double>(k) + 1.0);
    }
  } else {
    double d2scaled;
    d2scaled = (d2 - d1) / 9.0;
    for (int k{0}; k < 8; k++) {
      y[k + 1] = d1 + (static_cast<double>(k) + 1.0) * d2scaled;
    }
  }
}

//
// Arguments    : double d1
//                double d2
//                double y[20]
// Return Type  : void
//
void linspace(double d1, double d2, double y[20])
{
  y[19] = d2;
  y[0] = d1;
  if (d1 == -d2) {
    double d2scaled;
    d2scaled = d2 / 19.0;
    for (int k{0}; k < 18; k++) {
      y[k + 1] = (2.0 * (static_cast<double>(k) + 2.0) - 21.0) * d2scaled;
    }
  } else if (((d1 < 0.0) != (d2 < 0.0)) &&
             ((std::abs(d1) > 8.988465674311579E+307) ||
              (std::abs(d2) > 8.988465674311579E+307))) {
    double d2scaled;
    double delta2;
    d2scaled = d1 / 19.0;
    delta2 = d2 / 19.0;
    for (int k{0}; k < 18; k++) {
      y[k + 1] = (d1 + delta2 * (static_cast<double>(k) + 1.0)) -
                 d2scaled * (static_cast<double>(k) + 1.0);
    }
  } else {
    double d2scaled;
    d2scaled = (d2 - d1) / 19.0;
    for (int k{0}; k < 18; k++) {
      y[k + 1] = d1 + (static_cast<double>(k) + 1.0) * d2scaled;
    }
  }
}

} // namespace coder

//
// File trailer for linspace.cpp
//
// [EOF]
//
