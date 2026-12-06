//
// Academic License - for use in teaching, academic research, and meeting
// course requirements at degree granting institutions only.  Not for
// government, commercial, or other organizational use.
// File: sort.cpp
//
// MATLAB Coder version            : 26.2
// C/C++ source code generated on  : 06-Dec-2026 21:22:50
//

// Include Files
#include "sort.h"
#include "rt_nonfinite.h"
#include "sortIdx.h"
#include <cmath>
#include <cstring>

// Function Definitions
//
// Arguments    : double x_data[]
//                const int x_size[2]
// Return Type  : void
//
namespace coder {
namespace internal {
void sort(double x_data[], const int x_size[2])
{
  double xwork_data[20];
  double x4[4];
  int idx_data[20];
  int iwork_data[20];
  int i1;
  int i2;
  int i4;
  int ib;
  int loop_ub;
  int nNaNs;
  int quartetOffset;
  signed char idx4[4];
  loop_ub = x_size[1];
  if (loop_ub - 1 >= 0) {
    std::memset(&idx_data[0], 0,
                static_cast<unsigned int>(loop_ub) * sizeof(int));
    std::memset(&iwork_data[0], 0,
                static_cast<unsigned int>(loop_ub) * sizeof(int));
  }
  x4[0] = 0.0;
  idx4[0] = 0;
  x4[1] = 0.0;
  idx4[1] = 0;
  x4[2] = 0.0;
  idx4[2] = 0;
  x4[3] = 0.0;
  idx4[3] = 0;
  nNaNs = 0;
  ib = -1;
  for (int k{0}; k < loop_ub; k++) {
    if (std::isnan(x_data[k])) {
      i1 = (loop_ub - nNaNs) - 1;
      idx_data[i1] = k + 1;
      xwork_data[i1] = x_data[k];
      nNaNs++;
    } else {
      ib++;
      idx4[ib] = static_cast<signed char>(k + 1);
      x4[ib] = x_data[k];
      if (ib + 1 == 4) {
        double d;
        double d1;
        int b_i1;
        int i;
        quartetOffset = k - nNaNs;
        if (x4[0] <= x4[1]) {
          i1 = 1;
          i2 = 2;
        } else {
          i1 = 2;
          i2 = 1;
        }
        if (x4[2] <= x4[3]) {
          ib = 3;
          i4 = 4;
        } else {
          ib = 4;
          i4 = 3;
        }
        d = x4[i1 - 1];
        d1 = x4[ib - 1];
        if (d <= d1) {
          if (x4[i2 - 1] <= d1) {
            i = i1;
            b_i1 = i2;
            i1 = ib;
            i2 = i4;
          } else if (x4[i2 - 1] <= x4[i4 - 1]) {
            i = i1;
            b_i1 = ib;
            i1 = i2;
            i2 = i4;
          } else {
            i = i1;
            b_i1 = ib;
            i1 = i4;
          }
        } else if (d <= x4[i4 - 1]) {
          if (x4[i2 - 1] <= x4[i4 - 1]) {
            i = ib;
            b_i1 = i1;
            i1 = i2;
            i2 = i4;
          } else {
            i = ib;
            b_i1 = i1;
            i1 = i4;
          }
        } else {
          i = ib;
          b_i1 = i4;
        }
        idx_data[quartetOffset - 3] = idx4[i - 1];
        idx_data[quartetOffset - 2] = idx4[b_i1 - 1];
        idx_data[quartetOffset - 1] = idx4[i1 - 1];
        idx_data[quartetOffset] = idx4[i2 - 1];
        x_data[quartetOffset - 3] = x4[i - 1];
        x_data[quartetOffset - 2] = x4[b_i1 - 1];
        x_data[quartetOffset - 1] = x4[i1 - 1];
        x_data[quartetOffset] = x4[i2 - 1];
        ib = -1;
      }
    }
  }
  i4 = x_size[1] - nNaNs;
  if (ib + 1 > 0) {
    signed char perm[4];
    perm[1] = 0;
    perm[2] = 0;
    perm[3] = 0;
    if (ib + 1 == 1) {
      perm[0] = 1;
    } else if (ib + 1 == 2) {
      if (x4[0] <= x4[1]) {
        perm[0] = 1;
        perm[1] = 2;
      } else {
        perm[0] = 2;
        perm[1] = 1;
      }
    } else if (x4[0] <= x4[1]) {
      if (x4[1] <= x4[2]) {
        perm[0] = 1;
        perm[1] = 2;
        perm[2] = 3;
      } else if (x4[0] <= x4[2]) {
        perm[0] = 1;
        perm[1] = 3;
        perm[2] = 2;
      } else {
        perm[0] = 3;
        perm[1] = 1;
        perm[2] = 2;
      }
    } else if (x4[0] <= x4[2]) {
      perm[0] = 2;
      perm[1] = 1;
      perm[2] = 3;
    } else if (x4[1] <= x4[2]) {
      perm[0] = 2;
      perm[1] = 3;
      perm[2] = 1;
    } else {
      perm[0] = 3;
      perm[1] = 2;
      perm[2] = 1;
    }
    for (int k{0}; k <= ib; k++) {
      i1 = ((i4 - ib) + k) - 1;
      quartetOffset = perm[k];
      idx_data[i1] = idx4[quartetOffset - 1];
      x_data[i1] = x4[quartetOffset - 1];
    }
  }
  i1 = (nNaNs >> 1) + 1;
  for (int k{0}; k <= i1 - 2; k++) {
    quartetOffset = i4 + k;
    i2 = idx_data[quartetOffset];
    ib = (loop_ub - k) - 1;
    idx_data[quartetOffset] = idx_data[ib];
    idx_data[ib] = i2;
    x_data[quartetOffset] = xwork_data[ib];
    x_data[ib] = xwork_data[quartetOffset];
  }
  if ((static_cast<unsigned int>(nNaNs) & 1U) != 0U) {
    i1 = (i4 + i1) - 1;
    x_data[i1] = xwork_data[i1];
  }
  if (i4 > 1) {
    i2 = i4 >> 2;
    ib = 4;
    while (i2 > 1) {
      if ((static_cast<unsigned int>(i2) & 1U) != 0U) {
        i2--;
        i1 = ib * i2;
        quartetOffset = i4 - i1;
        if (quartetOffset > ib) {
          merge(idx_data, x_data, i1, ib, quartetOffset - ib, iwork_data,
                xwork_data);
        }
      }
      i1 = ib << 1;
      i2 >>= 1;
      for (int k{0}; k < i2; k++) {
        merge(idx_data, x_data, k * i1, ib, ib, iwork_data, xwork_data);
      }
      ib = i1;
    }
    if (i4 > ib) {
      merge(idx_data, x_data, 0, ib, i4 - ib, iwork_data, xwork_data);
    }
  }
}

} // namespace internal
} // namespace coder

//
// File trailer for sort.cpp
//
// [EOF]
//
