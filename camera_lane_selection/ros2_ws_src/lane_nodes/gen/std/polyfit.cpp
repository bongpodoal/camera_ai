//
// Academic License - for use in teaching, academic research, and meeting
// course requirements at degree granting institutions only.  Not for
// government, commercial, or other organizational use.
// File: polyfit.cpp
//
// MATLAB Coder version            : 26.1
// C/C++ source code generated on  : 2026-12-08 20:49:44
//

// Include Files
#include "polyfit.h"
#include "qrsolve.h"
#include "rt_nonfinite.h"
#include "xgeqp3.h"
#include "xnrm2.h"
#include <algorithm>
#include <cmath>

// Function Definitions
//
// Arguments    : const double x[30]
//                const double y[30]
//                double p[4]
// Return Type  : void
//
namespace coder {
void b_polyfit(const double x[30], const double y[30], double p[4])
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
    for (int b_k{0}; b_k < 30; b_k++) {
      V[b_k + 30 * (1 - k)] = x[b_k] * V[b_k + 30 * (2 - k)];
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
  internal::LSQFromQR(V, tau, jpvt, b_y, assumedRank, p);
}

//
// Arguments    : const double x[20]
//                const double y[20]
//                double p[2]
// Return Type  : void
//
void polyfit(const double x[20], const double y[20], double p[2])
{
  double V[40];
  double B[20];
  double tau[2];
  double vn2[2];
  double work[2];
  double absxk;
  double scale;
  double temp;
  int exitg1;
  int ix;
  int iy;
  int lastv;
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
    p[b_k] = temp;
    vn2[b_k] = temp;
  }
  for (int i{0}; i < 2; i++) {
    int V_tmp;
    int ii;
    int pvt;
    ii = i * 20 + i;
    ix = 0;
    if ((2 - i > 1) && (p[i + 1] > p[i])) {
      ix = 1;
    }
    pvt = i + ix;
    if (pvt != i) {
      ix = pvt * 20;
      iy = i * 20;
      for (int k{0}; k < 20; k++) {
        lastv = ix + k;
        temp = V[lastv];
        V_tmp = iy + k;
        V[lastv] = V[V_tmp];
        V[V_tmp] = temp;
      }
      ix = jpvt[pvt];
      jpvt[pvt] = jpvt[i];
      jpvt[i] = static_cast<signed char>(ix);
      p[pvt] = p[i];
      vn2[pvt] = vn2[i];
    }
    lastv = ii + 2;
    absxk = V[ii];
    tau[i] = 0.0;
    temp = internal::blas::b_xnrm2(19 - i, V, ii + 2);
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
        iy = 0;
        ix = (ii - i) + 20;
        do {
          iy++;
          for (int k{lastv}; k <= ix; k++) {
            V[k - 1] *= 9.9792015476736E+291;
          }
          scale *= 9.9792015476736E+291;
          absxk *= 9.9792015476736E+291;
        } while ((std::abs(scale) < 1.0020841800044864E-292) && (iy < 20));
        temp = internal::blas::b_xnrm2(19 - i, V, ii + 2);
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
        for (int k{lastv}; k <= ix; k++) {
          V[k - 1] *= temp;
        }
        for (int k{0}; k < iy; k++) {
          scale *= 1.0020841800044864E-292;
        }
        absxk = scale;
      } else {
        tau[i] = (scale - V[ii]) / scale;
        temp = 1.0 / (V[ii] - scale);
        ix = (ii - i) + 20;
        for (int k{lastv}; k <= ix; k++) {
          V[k - 1] *= temp;
        }
        absxk = scale;
      }
    }
    V[ii] = absxk;
    if (i + 1 < 2) {
      scale = V[ii];
      V[ii] = 1.0;
      V_tmp = ii + 21;
      if (tau[0] != 0.0) {
        lastv = 20;
        iy = ii + 19;
        while ((lastv > 0) && (V[iy] == 0.0)) {
          lastv--;
          iy--;
        }
        pvt = 1;
        ix = ii + 20;
        do {
          exitg1 = 0;
          if (ix + 1 <= (ii + lastv) + 20) {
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
        lastv = 0;
        pvt = 0;
      }
      if (lastv > 0) {
        if (pvt != 0) {
          work[0] = 0.0;
          for (int b_k{V_tmp}; b_k <= V_tmp; b_k += 20) {
            temp = 0.0;
            ix = b_k + lastv;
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
              iy = lastv + ix;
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
      if (p[1] != 0.0) {
        temp = std::abs(V[i + 20]) / p[1];
        temp = 1.0 - temp * temp;
        if (temp < 0.0) {
          temp = 0.0;
        }
        scale = p[1] / vn2[1];
        scale = temp * (scale * scale);
        if (scale <= 1.4901161193847656E-8) {
          temp = internal::blas::b_xnrm2(19 - i, V, i + 22);
          p[1] = temp;
          vn2[1] = temp;
        } else {
          p[1] *= std::sqrt(temp);
        }
      }
    }
  }
  lastv = 0;
  if (V[0] != 0.0) {
    lastv = 1;
  }
  if (V[21] != 0.0) {
    lastv++;
  }
  std::copy(&y[0], &y[20], &B[0]);
  for (int b_k{0}; b_k < 2; b_k++) {
    p[b_k] = 0.0;
    if (tau[b_k] != 0.0) {
      temp = B[b_k];
      for (int k{b_k + 2}; k < 21; k++) {
        temp += V[(k + 20 * b_k) - 1] * B[k - 1];
      }
      temp *= tau[b_k];
      if (temp != 0.0) {
        B[b_k] -= temp;
        for (int k{b_k + 2}; k < 21; k++) {
          B[k - 1] -= V[(k + 20 * b_k) - 1] * temp;
        }
      }
    }
  }
  for (int k{0}; k < lastv; k++) {
    p[jpvt[k] - 1] = B[k];
  }
  for (int k{lastv}; k >= 1; k--) {
    ix = jpvt[k - 1] - 1;
    iy = 20 * (k - 1);
    p[ix] /= V[(k + iy) - 1];
    for (int b_k{0}; b_k <= k - 2; b_k++) {
      p[jpvt[0] - 1] -= p[ix] * V[iy];
    }
  }
}

} // namespace coder

//
// File trailer for polyfit.cpp
//
// [EOF]
//
