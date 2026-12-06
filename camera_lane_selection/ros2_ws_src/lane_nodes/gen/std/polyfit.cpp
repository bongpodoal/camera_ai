//
// Academic License - for use in teaching, academic research, and meeting
// course requirements at degree granting institutions only.  Not for
// government, commercial, or other organizational use.
// File: polyfit.cpp
//
// MATLAB Coder version            : 26.2
// C/C++ source code generated on  : 06-Dec-2026 21:22:50
//

// Include Files
#include "polyfit.h"
#include "qrsolve.h"
#include "rt_nonfinite.h"
#include "xgeqp3.h"
#include "xnrm2.h"
#include <algorithm>
#include <cmath>
#include <emmintrin.h>

// Function Definitions
//
// Arguments    : const double x[30]
//                const double y[30]
//                double coeffs[4]
// Return Type  : void
//
namespace coder {
void b_polyfit(const double x[30], const double y[30], double coeffs[4])
{
  double V[120];
  double b_y[30];
  double tau[4];
  int jpvt[4];
  int assumedRank;
  for (int k{0}; k < 30; k++) {
    V[k + 90] = 1.0;
    V[k + 60] = x[k];
  }
  for (int k{0}; k < 2; k++) {
    for (int b_k{0}; b_k <= 28; b_k += 2) {
      _mm_storeu_pd(&V[b_k + 30 * (1 - k)],
                    _mm_mul_pd(_mm_loadu_pd(&x[b_k]),
                               _mm_loadu_pd(&V[b_k + 30 * (2 - k)])));
    }
  }
  internal::lapack::xgeqp3(V, tau, jpvt);
  assumedRank = 0;
  if (V[0] != 0.0) {
    assumedRank = 1;
  }
  if (V[31] != 0.0) {
    assumedRank++;
  }
  if (V[62] != 0.0) {
    assumedRank++;
  }
  if (V[93] != 0.0) {
    assumedRank++;
  }
  std::copy(&y[0], &y[30], &b_y[0]);
  internal::LSQFromQR(V, tau, jpvt, b_y, assumedRank, coeffs);
}

//
// Arguments    : const double x[20]
//                const double y[20]
//                double coeffs[2]
// Return Type  : void
//
void polyfit(const double x[20], const double y[20], double coeffs[2])
{
  double V[40];
  double B[20];
  double tau[2];
  double vn2[2];
  double work[2];
  double absxk;
  double scale;
  double temp;
  int assumedRank;
  int exitg1;
  int ix;
  int iy;
  signed char jpvt[2];
  for (int k{0}; k < 20; k++) {
    V[k + 20] = 1.0;
    V[k] = x[k];
  }
  for (int b_k{0}; b_k < 2; b_k++) {
    boolean_T b;
    jpvt[b_k] = static_cast<signed char>(b_k + 1);
    work[b_k] = 0.0;
    iy = b_k * 20 + 1;
    temp = 0.0;
    scale = 3.312168642111238E-170;
    for (int k{iy}; k <= iy + 19; k++) {
      absxk = std::abs(V[k - 1]);
      if (absxk > scale) {
        double t;
        t = scale / absxk;
        temp = temp * t * t + 1.0;
        scale = absxk;
      } else {
        double t;
        t = absxk / scale;
        temp += t * t;
      }
    }
    temp = scale * std::sqrt(temp);
    b = std::isnan(temp);
    if (b) {
      ix = iy;
      do {
        exitg1 = 0;
        if (ix <= iy + 19) {
          if (std::isnan(V[ix - 1])) {
            exitg1 = 1;
          } else {
            ix++;
          }
        } else {
          temp = rtInf;
          exitg1 = 1;
        }
      } while (exitg1 == 0);
    }
    coeffs[b_k] = temp;
    vn2[b_k] = temp;
  }
  for (int i{0}; i < 2; i++) {
    int ii;
    int knt;
    int pvt;
    ii = i * 20 + i;
    ix = 0;
    if ((2 - i > 1) && (coeffs[1] > coeffs[i])) {
      ix = 1;
    }
    pvt = i + ix;
    if (pvt != i) {
      ix = pvt * 20;
      iy = i * 20;
      for (int k{0}; k < 20; k++) {
        assumedRank = ix + k;
        temp = V[assumedRank];
        knt = iy + k;
        V[assumedRank] = V[knt];
        V[knt] = temp;
      }
      ix = jpvt[pvt];
      jpvt[pvt] = jpvt[i];
      jpvt[i] = static_cast<signed char>(ix);
      coeffs[pvt] = coeffs[i];
      vn2[pvt] = vn2[i];
    }
    absxk = V[ii];
    pvt = ii + 2;
    tau[i] = 0.0;
    temp = internal::blas::xnrm2(19 - i, V, ii + 2);
    if (temp != 0.0) {
      scale = std::abs(V[ii]);
      if (scale < temp) {
        scale /= temp;
        scale = temp * std::sqrt(scale * scale + 1.0);
      } else if (scale > temp) {
        temp /= scale;
        scale *= std::sqrt(temp * temp + 1.0);
      } else if (std::isnan(temp)) {
        scale = rtNaN;
      } else {
        scale *= 1.4142135623730951;
      }
      if (V[ii] >= 0.0) {
        scale = -scale;
      }
      if (std::abs(scale) < 1.0020841800044864E-292) {
        knt = 0;
        iy = (ii - i) + 20;
        assumedRank = (((((iy - ii) - 1) / 2) << 1) + ii) + 2;
        ix = assumedRank - 2;
        do {
          knt++;
          for (int k{pvt}; k <= ix; k += 2) {
            _mm_storeu_pd(&V[k - 1],
                          _mm_mul_pd(_mm_set1_pd(9.9792015476736E+291),
                                     _mm_loadu_pd(&V[k - 1])));
          }
          for (int k{assumedRank}; k <= iy; k++) {
            V[k - 1] *= 9.9792015476736E+291;
          }
          scale *= 9.9792015476736E+291;
          absxk *= 9.9792015476736E+291;
        } while ((std::abs(scale) < 1.0020841800044864E-292) && (knt < 20));
        temp = internal::blas::xnrm2(19 - i, V, ii + 2);
        scale = std::abs(absxk);
        if (scale < temp) {
          scale /= temp;
          scale = temp * std::sqrt(scale * scale + 1.0);
        } else if (scale > temp) {
          temp /= scale;
          scale *= std::sqrt(temp * temp + 1.0);
        } else if (std::isnan(temp)) {
          scale = rtNaN;
        } else {
          scale *= 1.4142135623730951;
        }
        if (absxk >= 0.0) {
          scale = -scale;
        }
        tau[i] = (scale - absxk) / scale;
        temp = 1.0 / (absxk - scale);
        ix = assumedRank - 2;
        for (int k{pvt}; k <= ix; k += 2) {
          _mm_storeu_pd(&V[k - 1],
                        _mm_mul_pd(_mm_set1_pd(temp), _mm_loadu_pd(&V[k - 1])));
        }
        for (int k{assumedRank}; k <= iy; k++) {
          V[k - 1] *= temp;
        }
        for (int k{0}; k < knt; k++) {
          scale *= 1.0020841800044864E-292;
        }
        absxk = scale;
      } else {
        tau[i] = (scale - V[ii]) / scale;
        temp = 1.0 / (V[ii] - scale);
        ix = (ii - i) + 20;
        iy = (((((ix - ii) - 1) / 2) << 1) + ii) + 2;
        assumedRank = iy - 2;
        for (int k{pvt}; k <= assumedRank; k += 2) {
          _mm_storeu_pd(&V[k - 1],
                        _mm_mul_pd(_mm_set1_pd(temp), _mm_loadu_pd(&V[k - 1])));
        }
        for (int k{iy}; k <= ix; k++) {
          V[k - 1] *= temp;
        }
        absxk = scale;
      }
    }
    V[ii] = absxk;
    if (i + 1 < 2) {
      scale = V[ii];
      V[ii] = 1.0;
      assumedRank = ii + 21;
      if (tau[0] != 0.0) {
        knt = 20;
        iy = ii + 19;
        while ((knt > 0) && (V[iy] == 0.0)) {
          knt--;
          iy--;
        }
        pvt = 1;
        ix = ii + 20;
        do {
          exitg1 = 0;
          if (ix + 1 <= (ii + knt) + 20) {
            if (V[ix] != 0.0) {
              exitg1 = 1;
            } else {
              ix++;
            }
          } else {
            pvt = 0;
            exitg1 = 1;
          }
        } while (exitg1 == 0);
      } else {
        knt = 0;
        pvt = 0;
      }
      if (knt > 0) {
        if (pvt != 0) {
          work[0] = 0.0;
          for (int b_k{assumedRank}; b_k <= assumedRank; b_k += 20) {
            temp = 0.0;
            ix = b_k + knt;
            for (int k{b_k}; k < ix; k++) {
              temp += V[k - 1] * V[(ii + k) - b_k];
            }
            ix = ((b_k - ii) - 21) / 20;
            work[ix] += temp;
          }
        }
        if (!(-tau[0] == 0.0)) {
          ix = ii + 20;
          for (int k{0}; k < pvt; k++) {
            if (work[0] != 0.0) {
              temp = work[0] * -tau[0];
              iy = knt + ix;
              for (int b_k{ix + 1}; b_k <= iy; b_k++) {
                V[b_k - 1] += V[((ii + b_k) - ix) - 1] * temp;
              }
            }
            ix += 20;
          }
        }
      }
      V[ii] = scale;
    }
    for (int k{i + 2}; k < 3; k++) {
      if (coeffs[1] != 0.0) {
        temp = std::abs(V[i + 20]) / coeffs[1];
        temp = 1.0 - temp * temp;
        if (temp < 0.0) {
          temp = 0.0;
        }
        scale = coeffs[1] / vn2[1];
        scale = temp * (scale * scale);
        if (scale <= 1.4901161193847656E-8) {
          temp = internal::blas::xnrm2(19 - i, V, i + 22);
          coeffs[1] = temp;
          vn2[1] = temp;
        } else {
          coeffs[1] *= std::sqrt(temp);
        }
      }
    }
  }
  assumedRank = 0;
  if (V[0] != 0.0) {
    assumedRank = 1;
  }
  if (V[21] != 0.0) {
    assumedRank++;
  }
  std::copy(&y[0], &y[20], &B[0]);
  for (int b_k{0}; b_k < 2; b_k++) {
    coeffs[b_k] = 0.0;
    if (tau[b_k] != 0.0) {
      temp = B[b_k];
      for (int k{b_k + 2}; k < 21; k++) {
        temp += V[(k + 20 * b_k) - 1] * B[k - 1];
      }
      temp *= tau[b_k];
      if (temp != 0.0) {
        B[b_k] -= temp;
        ix = b_k + 20;
        iy = b_k + 18;
        for (int k{b_k + 2}; k <= iy; k += 2) {
          _mm_storeu_pd(
              &B[k - 1],
              _mm_sub_pd(_mm_loadu_pd(&B[k - 1]),
                         _mm_mul_pd(_mm_loadu_pd(&V[(k + 20 * b_k) - 1]),
                                    _mm_set1_pd(temp))));
        }
        for (int k{ix}; k < 21; k++) {
          B[19] -= V[20 * b_k + 19] * temp;
        }
      }
    }
  }
  for (int k{0}; k < assumedRank; k++) {
    coeffs[jpvt[k] - 1] = B[k];
  }
  for (int k{assumedRank}; k >= 1; k--) {
    ix = jpvt[k - 1] - 1;
    iy = 20 * (k - 1);
    coeffs[ix] /= V[(k + iy) - 1];
    for (int b_k{0}; b_k <= k - 2; b_k++) {
      coeffs[jpvt[0] - 1] -= coeffs[ix] * V[iy];
    }
  }
}

} // namespace coder

//
// File trailer for polyfit.cpp
//
// [EOF]
//
