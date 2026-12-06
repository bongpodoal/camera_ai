//
// Academic License - for use in teaching, academic research, and meeting
// course requirements at degree granting institutions only.  Not for
// government, commercial, or other organizational use.
// File: median.cpp
//
// MATLAB Coder version            : 26.1
// C/C++ source code generated on  : 26-Nov-2026 22:59:22
//

// Include Files
#include "median.h"
#include "quickselect.h"
#include "rt_nonfinite.h"
#include <algorithm>
#include <cmath>

// Function Definitions
//
// Arguments    : const double x_data[]
//                const int x_size[2]
// Return Type  : double
//
namespace coder {
double median(const double x_data[], const int x_size[2])
{
  double a__4_data[20];
  double y;
  int j2;
  int j3;
  int k;
  int n;
  n = x_size[1];
  k = 0;
  int exitg1;
  do {
    exitg1 = 0;
    if (k <= n - 1) {
      if (std::isnan(x_data[k])) {
        y = rtNaN;
        exitg1 = 1;
      } else {
        k++;
      }
    } else {
      if (n <= 4) {
        if (n == 1) {
          y = x_data[0];
        } else if (n == 2) {
          if (((x_data[0] < 0.0) != (x_data[1] < 0.0)) ||
              std::isinf(x_data[0])) {
            y = (x_data[0] + x_data[1]) / 2.0;
          } else {
            y = x_data[0] + (x_data[1] - x_data[0]) / 2.0;
          }
        } else if (n == 3) {
          if (x_data[0] < x_data[1]) {
            if (x_data[1] < x_data[2]) {
              k = 1;
            } else if (x_data[0] < x_data[2]) {
              k = 2;
            } else {
              k = 0;
            }
          } else if (x_data[0] < x_data[2]) {
            k = 0;
          } else if (x_data[1] < x_data[2]) {
            k = 2;
          } else {
            k = 1;
          }
          y = x_data[k];
        } else {
          if (x_data[0] < x_data[1]) {
            if (x_data[1] < x_data[2]) {
              k = 0;
              j2 = 1;
              j3 = 2;
            } else if (x_data[0] < x_data[2]) {
              k = 0;
              j2 = 2;
              j3 = 1;
            } else {
              k = 2;
              j2 = 0;
              j3 = 1;
            }
          } else if (x_data[0] < x_data[2]) {
            k = 1;
            j2 = 0;
            j3 = 2;
          } else if (x_data[1] < x_data[2]) {
            k = 1;
            j2 = 2;
            j3 = 0;
          } else {
            k = 2;
            j2 = 1;
            j3 = 0;
          }
          if (x_data[k] < x_data[3]) {
            if (x_data[3] < x_data[j3]) {
              if (((x_data[j2] < 0.0) != (x_data[3] < 0.0)) ||
                  std::isinf(x_data[j2])) {
                y = (x_data[j2] + x_data[3]) / 2.0;
              } else {
                y = x_data[j2] + (x_data[3] - x_data[j2]) / 2.0;
              }
            } else if (((x_data[j2] < 0.0) != (x_data[j3] < 0.0)) ||
                       std::isinf(x_data[j2])) {
              y = (x_data[j2] + x_data[j3]) / 2.0;
            } else {
              y = x_data[j2] + (x_data[j3] - x_data[j2]) / 2.0;
            }
          } else if (((x_data[k] < 0.0) != (x_data[j2] < 0.0)) ||
                     std::isinf(x_data[k])) {
            y = (x_data[k] + x_data[j2]) / 2.0;
          } else {
            y = x_data[k] + (x_data[j2] - x_data[k]) / 2.0;
          }
        }
      } else {
        int midm1;
        midm1 = n >> 1;
        if ((static_cast<unsigned int>(n) & 1U) == 0U) {
          std::copy(&x_data[0], &x_data[n], &a__4_data[0]);
          y = internal::quickselect(a__4_data, midm1 + 1, n, k, j3);
          if (midm1 < k) {
            double b;
            b = internal::quickselect(a__4_data, midm1, j3 - 1, k, j2);
            if (((y < 0.0) != (b < 0.0)) || std::isinf(y)) {
              y = (y + b) / 2.0;
            } else {
              y += (b - y) / 2.0;
            }
          }
        } else {
          std::copy(&x_data[0], &x_data[n], &a__4_data[0]);
          y = internal::quickselect(a__4_data, midm1 + 1, n, k, j2);
        }
      }
      exitg1 = 1;
    }
  } while (exitg1 == 0);
  return y;
}

} // namespace coder

//
// File trailer for median.cpp
//
// [EOF]
//
