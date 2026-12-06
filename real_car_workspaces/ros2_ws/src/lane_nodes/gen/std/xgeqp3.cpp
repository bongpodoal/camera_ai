//
// Academic License - for use in teaching, academic research, and meeting
// course requirements at degree granting institutions only.  Not for
// government, commercial, or other organizational use.
// File: xgeqp3.cpp
//
// MATLAB Coder version            : 26.1
// C/C++ source code generated on  : 2026-11-26 20:36:32
//

// Include Files
#include "xgeqp3.h"
#include "rt_nonfinite.h"
#include "xnrm2.h"
#include <cmath>
#include <cstring>

// Function Definitions
//
// Arguments    : double A[120]
//                double tau[4]
//                int jpvt[4]
// Return Type  : void
//
namespace coder {
namespace internal {
namespace lapack {
void xgeqp3(double A[120], double tau[4], int jpvt[4])
{
  double vn1[4];
  double vn2[4];
  double work[4];
  double absxk;
  double scale;
  double smax;
  int exitg1;
  int ix;
  int iy;
  for (int k{0}; k < 4; k++) {
    boolean_T b;
    jpvt[k] = k + 1;
    work[k] = 0.0;
    iy = k * 30 + 1;
    smax = 0.0;
    scale = 3.312168642111238E-170;
    for (int b_k{iy}; b_k <= iy + 29; b_k++) {
      absxk = std::abs(A[b_k - 1]);
      if (absxk > scale) {
        double t;
        t = scale / absxk;
        smax = smax * t * t + 1.0;
        scale = absxk;
      } else {
        double t;
        t = absxk / scale;
        smax += t * t;
      }
    }
    smax = scale * std::sqrt(smax);
    b = std::isnan(smax);
    if (b) {
      ix = iy;
      do {
        exitg1 = 0;
        if (ix <= iy + 29) {
          if (std::isnan(A[ix - 1])) {
            exitg1 = 1;
          } else {
            ix++;
          }
        } else {
          smax = rtInf;
          exitg1 = 1;
        }
      } while (exitg1 == 0);
    }
    vn1[k] = smax;
    vn2[k] = smax;
  }
  for (int i{0}; i < 4; i++) {
    int ii;
    int lastc;
    int lastv;
    int pvt;
    ii = i * 30 + i;
    ix = 5 - i;
    iy = 0;
    if (4 - i > 1) {
      smax = vn1[i];
      for (int b_k{2}; b_k < ix; b_k++) {
        scale = vn1[(i + b_k) - 1];
        if (scale > smax) {
          iy = b_k - 1;
          smax = scale;
        }
      }
    }
    pvt = i + iy;
    if (pvt != i) {
      ix = pvt * 30;
      iy = i * 30;
      for (int b_k{0}; b_k < 30; b_k++) {
        lastc = ix + b_k;
        smax = A[lastc];
        lastv = iy + b_k;
        A[lastc] = A[lastv];
        A[lastv] = smax;
      }
      ix = jpvt[pvt];
      jpvt[pvt] = jpvt[i];
      jpvt[i] = ix;
      vn1[pvt] = vn1[i];
      vn2[pvt] = vn2[i];
    }
    lastc = ii + 2;
    absxk = A[ii];
    tau[i] = 0.0;
    smax = blas::b_xnrm2(29 - i, A, ii + 2);
    if (smax != 0.0) {
      scale = std::abs(A[ii]);
      if (scale < smax) {
        scale /= smax;
        scale = smax * std::sqrt(scale * scale + 1.0);
      } else if (scale > smax) {
        smax /= scale;
        scale *= std::sqrt(smax * smax + 1.0);
      } else if (std::isnan(smax)) {
        scale = rtNaN;
      } else {
        scale *= 1.4142135623730951;
      }
      if (A[ii] >= 0.0) {
        scale = -scale;
      }
      if (std::abs(scale) < 1.0020841800044864E-292) {
        iy = 0;
        ix = (ii - i) + 30;
        do {
          iy++;
          for (int b_k{lastc}; b_k <= ix; b_k++) {
            A[b_k - 1] *= 9.9792015476736E+291;
          }
          scale *= 9.9792015476736E+291;
          absxk *= 9.9792015476736E+291;
        } while ((std::abs(scale) < 1.0020841800044864E-292) && (iy < 20));
        smax = blas::b_xnrm2(29 - i, A, ii + 2);
        scale = std::abs(absxk);
        if (scale < smax) {
          scale /= smax;
          scale = smax * std::sqrt(scale * scale + 1.0);
        } else if (scale > smax) {
          smax /= scale;
          scale *= std::sqrt(smax * smax + 1.0);
        } else if (std::isnan(smax)) {
          scale = rtNaN;
        } else {
          scale *= 1.4142135623730951;
        }
        if (absxk >= 0.0) {
          scale = -scale;
        }
        tau[i] = (scale - absxk) / scale;
        smax = 1.0 / (absxk - scale);
        for (int b_k{lastc}; b_k <= ix; b_k++) {
          A[b_k - 1] *= smax;
        }
        for (int b_k{0}; b_k < iy; b_k++) {
          scale *= 1.0020841800044864E-292;
        }
        absxk = scale;
      } else {
        tau[i] = (scale - A[ii]) / scale;
        smax = 1.0 / (A[ii] - scale);
        ix = (ii - i) + 30;
        for (int b_k{lastc}; b_k <= ix; b_k++) {
          A[b_k - 1] *= smax;
        }
        absxk = scale;
      }
    }
    A[ii] = absxk;
    if (i + 1 < 4) {
      scale = A[ii];
      A[ii] = 1.0;
      if (tau[i] != 0.0) {
        boolean_T exitg2;
        lastv = 30 - i;
        iy = (ii - i) + 29;
        while ((lastv > 0) && (A[iy] == 0.0)) {
          lastv--;
          iy--;
        }
        lastc = 2 - i;
        exitg2 = false;
        while (!exitg2 && (lastc + 1 > 0)) {
          ix = (ii + lastc * 30) + 30;
          iy = ix;
          do {
            exitg1 = 0;
            if (iy + 1 <= ix + lastv) {
              if (A[iy] != 0.0) {
                exitg1 = 1;
              } else {
                iy++;
              }
            } else {
              lastc--;
              exitg1 = 2;
            }
          } while (exitg1 == 0);
          if (exitg1 == 1) {
            exitg2 = true;
          }
        }
      } else {
        lastv = 0;
        lastc = -1;
      }
      if (lastv > 0) {
        if (lastc + 1 != 0) {
          std::memset(&work[0], 0,
                      static_cast<unsigned int>(lastc + 1) * sizeof(double));
          iy = (ii + 30 * lastc) + 31;
          for (int k{ii + 31}; k <= iy; k += 30) {
            smax = 0.0;
            ix = k + lastv;
            for (int b_k{k}; b_k < ix; b_k++) {
              smax += A[b_k - 1] * A[(ii + b_k) - k];
            }
            ix = ((k - ii) - 31) / 30;
            work[ix] += smax;
          }
        }
        if (!(-tau[i] == 0.0)) {
          ix = ii + 30;
          for (int b_k{0}; b_k <= lastc; b_k++) {
            smax = work[b_k];
            if (smax != 0.0) {
              smax *= -tau[i];
              iy = lastv + ix;
              for (int k{ix + 1}; k <= iy; k++) {
                A[k - 1] += A[((ii + k) - ix) - 1] * smax;
              }
            }
            ix += 30;
          }
        }
      }
      A[ii] = scale;
    }
    for (int b_k{i + 2}; b_k < 5; b_k++) {
      ix = i + (b_k - 1) * 30;
      smax = vn1[b_k - 1];
      if (smax != 0.0) {
        scale = std::abs(A[ix]) / smax;
        scale = 1.0 - scale * scale;
        if (scale < 0.0) {
          scale = 0.0;
        }
        absxk = smax / vn2[b_k - 1];
        absxk = scale * (absxk * absxk);
        if (absxk <= 1.4901161193847656E-8) {
          smax = blas::b_xnrm2(29 - i, A, ix + 2);
          vn1[b_k - 1] = smax;
          vn2[b_k - 1] = smax;
        } else {
          vn1[b_k - 1] = smax * std::sqrt(scale);
        }
      }
    }
  }
}

} // namespace lapack
} // namespace internal
} // namespace coder

//
// File trailer for xgeqp3.cpp
//
// [EOF]
//
