//
// Academic License - for use in teaching, academic research, and meeting
// course requirements at degree granting institutions only.  Not for
// government, commercial, or other organizational use.
// File: sort.cpp
//
// MATLAB Coder version            : 26.1
// C/C++ source code generated on  : 2026-12-08 20:49:56
//

// Include Files
#include "sort.h"
#include "rt_nonfinite.h"
#include "sortIdx.h"
#include <cstring>

// Function Definitions
//
// Arguments    : double x[512]
//                int idx[512]
// Return Type  : void
//
namespace coder {
namespace internal {
void sort(double x[512], int idx[512])
{
  double xwork[512];
  double x4[4];
  int iwork[512];
  int bLen;
  int i1;
  int i2;
  int i4;
  int ib;
  int offset;
  short idx4[4];
  x4[0] = 0.0;
  idx4[0] = 0;
  x4[1] = 0.0;
  idx4[1] = 0;
  x4[2] = 0.0;
  idx4[2] = 0;
  x4[3] = 0.0;
  idx4[3] = 0;
  ib = 0;
  for (int k{0}; k < 512; k++) {
    idx[k] = 0;
    ib++;
    idx4[ib - 1] = static_cast<short>(k + 1);
    x4[ib - 1] = x[k];
    if (ib == 4) {
      double d;
      double d1;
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
          offset = i1;
          bLen = i2;
          i1 = ib;
          i2 = i4;
        } else if (x4[i2 - 1] <= x4[i4 - 1]) {
          offset = i1;
          bLen = ib;
          i1 = i2;
          i2 = i4;
        } else {
          offset = i1;
          bLen = ib;
          i1 = i4;
        }
      } else if (d <= x4[i4 - 1]) {
        if (x4[i2 - 1] <= x4[i4 - 1]) {
          offset = ib;
          bLen = i1;
          i1 = i2;
          i2 = i4;
        } else {
          offset = ib;
          bLen = i1;
          i1 = i4;
        }
      } else {
        offset = ib;
        bLen = i4;
      }
      idx[k - 3] = idx4[offset - 1];
      idx[k - 2] = idx4[bLen - 1];
      idx[k - 1] = idx4[i1 - 1];
      idx[k] = idx4[i2 - 1];
      x[k - 3] = x4[offset - 1];
      x[k - 2] = x4[bLen - 1];
      x[k - 1] = x4[i1 - 1];
      x[k] = x4[i2 - 1];
      ib = 0;
    }
  }
  if (ib > 0) {
    signed char perm[4];
    perm[1] = 0;
    perm[2] = 0;
    perm[3] = 0;
    if (ib == 1) {
      perm[0] = 1;
    } else if (ib == 2) {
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
    for (int k{0}; k < ib; k++) {
      i1 = (k - ib) + 512;
      i2 = perm[k];
      idx[i1] = idx4[i2 - 1];
      x[i1] = x4[i2 - 1];
    }
  }
  for (int b{0}; b < 2; b++) {
    double b_xwork[256];
    short b_iwork[256];
    offset = (b << 8) - 1;
    for (int b_b{0}; b_b < 6; b_b++) {
      int bLen2;
      int nPairs;
      bLen = 1 << (b_b + 2);
      bLen2 = bLen << 1;
      nPairs = 256 >> (b_b + 3);
      for (int b_k{0}; b_k < nPairs; b_k++) {
        i2 = (offset + b_k * bLen2) + 1;
        for (int k{0}; k < bLen2; k++) {
          ib = i2 + k;
          b_iwork[k] = static_cast<short>(idx[ib]);
          b_xwork[k] = x[ib];
        }
        i4 = 0;
        i1 = bLen;
        ib = i2 - 1;
        int exitg1;
        do {
          exitg1 = 0;
          ib++;
          if (b_xwork[i4] <= b_xwork[i1]) {
            idx[ib] = b_iwork[i4];
            x[ib] = b_xwork[i4];
            if (i4 + 1 < bLen) {
              i4++;
            } else {
              exitg1 = 1;
            }
          } else {
            idx[ib] = b_iwork[i1];
            x[ib] = b_xwork[i1];
            if (i1 + 1 < bLen2) {
              i1++;
            } else {
              ib -= i4;
              for (int k{i4 + 1}; k <= bLen; k++) {
                i1 = ib + k;
                idx[i1] = b_iwork[k - 1];
                x[i1] = b_xwork[k - 1];
              }
              exitg1 = 1;
            }
          }
        } while (exitg1 == 0);
      }
    }
  }
  std::memset(&iwork[0], 0, 512U * sizeof(int));
  merge(idx, x, iwork, xwork);
}

} // namespace internal
} // namespace coder

//
// File trailer for sort.cpp
//
// [EOF]
//
