//
// Academic License - for use in teaching, academic research, and meeting
// course requirements at degree granting institutions only.  Not for
// government, commercial, or other organizational use.
// File: mldivide.cpp
//
// MATLAB Coder version            : 26.1
// C/C++ source code generated on  : 2026-12-08 20:49:56
//

// Include Files
#include "mldivide.h"
#include "rt_nonfinite.h"
#include "xnrm2.h"
#include <algorithm>
#include <cmath>
#include <cstring>

// Function Definitions
//
// Arguments    : const double A[1024]
//                const double B[512]
//                double Y[2]
// Return Type  : void
//
namespace coder {
void b_mldivide(const double A[1024], const double B[512], double Y[2])
{
  double b_A[1024];
  double b_B[512];
  double tau[2];
  double vn2[2];
  double work[2];
  double absxk;
  double scale;
  double temp;
  int exitg1;
  int ix;
  int knt;
  int rankA;
  signed char jpvt[2];
  std::copy(&A[0], &A[1024], &b_A[0]);
  for (int j{0}; j < 2; j++) {
    boolean_T b;
    jpvt[j] = static_cast<signed char>(j + 1);
    work[j] = 0.0;
    knt = (j << 9) + 1;
    temp = 0.0;
    scale = 3.312168642111238E-170;
    for (int k{knt}; k <= knt + 511; k++) {
      absxk = std::abs(A[k - 1]);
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
      ix = knt;
      do {
        exitg1 = 0;
        if (ix <= knt + 511) {
          if (std::isnan(A[ix - 1])) {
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
    Y[j] = temp;
    vn2[j] = temp;
  }
  for (int i{0}; i < 2; i++) {
    int ii;
    int ii_tmp;
    int pvt;
    ii_tmp = i << 9;
    ii = ii_tmp + i;
    ix = 0;
    if ((2 - i > 1) && (Y[i + 1] > Y[i])) {
      ix = 1;
    }
    pvt = i + ix;
    if (pvt != i) {
      ix = pvt << 9;
      for (int k{0}; k < 512; k++) {
        knt = ix + k;
        temp = b_A[knt];
        rankA = ii_tmp + k;
        b_A[knt] = b_A[rankA];
        b_A[rankA] = temp;
      }
      ix = jpvt[pvt];
      jpvt[pvt] = jpvt[i];
      jpvt[i] = static_cast<signed char>(ix);
      Y[pvt] = Y[i];
      vn2[pvt] = vn2[i];
    }
    rankA = ii + 2;
    absxk = b_A[ii];
    tau[i] = 0.0;
    temp = internal::blas::b_xnrm2(511 - i, b_A, ii + 2);
    if (temp != 0.0) {
      scale = std::abs(b_A[ii]);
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
      if (b_A[ii] >= 0.0) {
        scale = -scale;
      }
      if (std::abs(scale) < 1.0020841800044864E-292) {
        knt = 0;
        ix = (ii - i) + 512;
        do {
          knt++;
          for (int k{rankA}; k <= ix; k++) {
            b_A[k - 1] *= 9.9792015476736E+291;
          }
          scale *= 9.9792015476736E+291;
          absxk *= 9.9792015476736E+291;
        } while ((std::abs(scale) < 1.0020841800044864E-292) && (knt < 20));
        temp = internal::blas::b_xnrm2(511 - i, b_A, ii + 2);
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
        for (int k{rankA}; k <= ix; k++) {
          b_A[k - 1] *= temp;
        }
        for (int k{0}; k < knt; k++) {
          scale *= 1.0020841800044864E-292;
        }
        absxk = scale;
      } else {
        tau[i] = (scale - b_A[ii]) / scale;
        temp = 1.0 / (b_A[ii] - scale);
        ix = (ii - i) + 512;
        for (int k{rankA}; k <= ix; k++) {
          b_A[k - 1] *= temp;
        }
        absxk = scale;
      }
    }
    b_A[ii] = absxk;
    if (i + 1 < 2) {
      scale = b_A[ii];
      b_A[ii] = 1.0;
      ii_tmp = ii + 513;
      if (tau[0] != 0.0) {
        pvt = 512;
        knt = ii + 511;
        while ((pvt > 0) && (b_A[knt] == 0.0)) {
          pvt--;
          knt--;
        }
        knt = 1;
        ix = ii + 512;
        do {
          exitg1 = 0;
          if (ix + 1 <= (ii + pvt) + 512) {
            if (b_A[ix] != 0.0) {
              exitg1 = 1;
            } else {
              ix++;
            }
          } else {
            knt = 0;
            exitg1 = 1;
          }
        } while (exitg1 == 0);
      } else {
        pvt = 0;
        knt = 0;
      }
      if (pvt > 0) {
        if (knt != 0) {
          work[0] = 0.0;
          for (int j{ii_tmp}; j <= ii_tmp; j += 512) {
            temp = 0.0;
            ix = j + pvt;
            for (int k{j}; k < ix; k++) {
              temp += b_A[k - 1] * b_A[(ii + k) - j];
            }
            ix = ((j - ii) - 513) / 512;
            work[ix] += temp;
          }
        }
        if (!(-tau[0] == 0.0)) {
          ix = ii + 512;
          for (int k{0}; k < knt; k++) {
            if (work[0] != 0.0) {
              temp = work[0] * -tau[0];
              rankA = pvt + ix;
              for (int j{ix + 1}; j <= rankA; j++) {
                b_A[j - 1] += b_A[((ii + j) - ix) - 1] * temp;
              }
            }
            ix += 512;
          }
        }
      }
      b_A[ii] = scale;
    }
    for (int k{i + 2}; k < 3; k++) {
      if (Y[1] != 0.0) {
        temp = std::abs(b_A[i + 512]) / Y[1];
        temp = 1.0 - temp * temp;
        if (temp < 0.0) {
          temp = 0.0;
        }
        scale = Y[1] / vn2[1];
        scale = temp * (scale * scale);
        if (scale <= 1.4901161193847656E-8) {
          temp = internal::blas::b_xnrm2(511 - i, b_A, i + 514);
          Y[1] = temp;
          vn2[1] = temp;
        } else {
          Y[1] *= std::sqrt(temp);
        }
      }
    }
  }
  rankA = 0;
  temp = 1.1368683772161603E-12 * std::abs(b_A[0]);
  while ((rankA < 2) && !(std::abs(b_A[rankA + (rankA << 9)]) <= temp)) {
    rankA++;
  }
  std::copy(&B[0], &B[512], &b_B[0]);
  for (int j{0}; j < 2; j++) {
    Y[j] = 0.0;
    if (tau[j] != 0.0) {
      temp = b_B[j];
      for (int k{j + 2}; k < 513; k++) {
        temp += b_A[(k + (j << 9)) - 1] * b_B[k - 1];
      }
      temp *= tau[j];
      if (temp != 0.0) {
        b_B[j] -= temp;
        for (int k{j + 2}; k < 513; k++) {
          b_B[k - 1] -= b_A[(k + (j << 9)) - 1] * temp;
        }
      }
    }
  }
  for (int k{0}; k < rankA; k++) {
    Y[jpvt[k] - 1] = b_B[k];
  }
  for (int k{rankA}; k >= 1; k--) {
    ix = jpvt[k - 1] - 1;
    knt = (k - 1) << 9;
    Y[ix] /= b_A[(k + knt) - 1];
    for (int j{0}; j <= k - 2; j++) {
      Y[jpvt[0] - 1] -= Y[ix] * b_A[knt];
    }
  }
}

//
// Arguments    : const double A[16]
//                double B[4]
// Return Type  : void
//
void mldivide(const double A[16], double B[4])
{
  double b_A[16];
  double smax;
  int jA;
  signed char ipiv[4];
  std::copy(&A[0], &A[16], &b_A[0]);
  ipiv[0] = 1;
  ipiv[1] = 2;
  ipiv[2] = 3;
  ipiv[3] = 4;
  for (int j{0}; j < 3; j++) {
    int a;
    int b;
    int jj;
    int mmj;
    signed char b_i;
    mmj = 2 - j;
    b = j * 5;
    jj = j * 5;
    jA = 5 - j;
    a = 0;
    smax = std::abs(b_A[jj]);
    for (int k{2}; k < jA; k++) {
      double s;
      s = std::abs(b_A[(b + k) - 1]);
      if (s > smax) {
        a = k - 1;
        smax = s;
      }
    }
    if (b_A[jj + a] != 0.0) {
      if (a != 0) {
        jA = j + a;
        ipiv[j] = static_cast<signed char>(jA + 1);
        smax = b_A[j];
        b_A[j] = b_A[jA];
        b_A[jA] = smax;
        smax = b_A[j + 4];
        b_A[j + 4] = b_A[jA + 4];
        b_A[jA + 4] = smax;
        smax = b_A[j + 8];
        b_A[j + 8] = b_A[jA + 8];
        b_A[jA + 8] = smax;
        smax = b_A[j + 12];
        b_A[j + 12] = b_A[jA + 12];
        b_A[jA + 12] = smax;
      }
      jA = (jj - j) + 4;
      for (int i{b + 2}; i <= jA; i++) {
        b_A[i - 1] /= b_A[jj];
      }
    }
    jA = jj;
    for (int i{0}; i <= mmj; i++) {
      smax = b_A[(b + (i << 2)) + 4];
      if (smax != 0.0) {
        a = (jA - j) + 8;
        for (int k{jA + 6}; k <= a; k++) {
          b_A[k - 1] += b_A[((jj + k) - jA) - 5] * -smax;
        }
      }
      jA += 4;
    }
    b_i = ipiv[j];
    if (b_i != j + 1) {
      smax = B[j];
      B[j] = B[b_i - 1];
      B[b_i - 1] = smax;
    }
  }
  for (int i{0}; i < 4; i++) {
    jA = i << 2;
    if (B[i] != 0.0) {
      for (int k{i + 2}; k < 5; k++) {
        B[k - 1] -= B[i] * b_A[(k + jA) - 1];
      }
    }
  }
  for (int i{3}; i >= 0; i--) {
    jA = i << 2;
    smax = B[i];
    if (smax != 0.0) {
      smax /= b_A[i + jA];
      B[i] = smax;
      for (int k{0}; k < i; k++) {
        B[k] -= B[i] * b_A[k + jA];
      }
    }
  }
}

//
// Arguments    : const double A[2048]
//                const double B[512]
//                double Y[4]
// Return Type  : void
//
void mldivide(const double A[2048], const double B[512], double Y[4])
{
  double b_A[2048];
  double b_B[512];
  double tau[4];
  double vn2[4];
  double work[4];
  double absxk;
  double scale;
  double smax;
  int A_tmp;
  int exitg1;
  int ix;
  int knt;
  int pvt;
  signed char jpvt[4];
  std::copy(&A[0], &A[2048], &b_A[0]);
  for (int j{0}; j < 4; j++) {
    boolean_T b;
    jpvt[j] = static_cast<signed char>(j + 1);
    work[j] = 0.0;
    knt = (j << 9) + 1;
    smax = 0.0;
    scale = 3.312168642111238E-170;
    for (int k{knt}; k <= knt + 511; k++) {
      absxk = std::abs(A[k - 1]);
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
      ix = knt;
      do {
        exitg1 = 0;
        if (ix <= knt + 511) {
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
    Y[j] = smax;
    vn2[j] = smax;
  }
  for (int i{0}; i < 4; i++) {
    int ii;
    int lastv;
    lastv = i << 9;
    ii = lastv + i;
    ix = 5 - i;
    knt = 0;
    if (4 - i > 1) {
      smax = Y[i];
      for (int k{2}; k < ix; k++) {
        scale = Y[(i + k) - 1];
        if (scale > smax) {
          knt = k - 1;
          smax = scale;
        }
      }
    }
    pvt = i + knt;
    if (pvt != i) {
      ix = pvt << 9;
      for (int k{0}; k < 512; k++) {
        knt = ix + k;
        smax = b_A[knt];
        A_tmp = lastv + k;
        b_A[knt] = b_A[A_tmp];
        b_A[A_tmp] = smax;
      }
      ix = jpvt[pvt];
      jpvt[pvt] = jpvt[i];
      jpvt[i] = static_cast<signed char>(ix);
      Y[pvt] = Y[i];
      vn2[pvt] = vn2[i];
    }
    A_tmp = ii + 2;
    absxk = b_A[ii];
    tau[i] = 0.0;
    smax = internal::blas::xnrm2(511 - i, b_A, ii + 2);
    if (smax != 0.0) {
      scale = std::abs(b_A[ii]);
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
      if (b_A[ii] >= 0.0) {
        scale = -scale;
      }
      if (std::abs(scale) < 1.0020841800044864E-292) {
        knt = 0;
        ix = (ii - i) + 512;
        do {
          knt++;
          for (int k{A_tmp}; k <= ix; k++) {
            b_A[k - 1] *= 9.9792015476736E+291;
          }
          scale *= 9.9792015476736E+291;
          absxk *= 9.9792015476736E+291;
        } while ((std::abs(scale) < 1.0020841800044864E-292) && (knt < 20));
        smax = internal::blas::xnrm2(511 - i, b_A, ii + 2);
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
        for (int k{A_tmp}; k <= ix; k++) {
          b_A[k - 1] *= smax;
        }
        for (int k{0}; k < knt; k++) {
          scale *= 1.0020841800044864E-292;
        }
        absxk = scale;
      } else {
        tau[i] = (scale - b_A[ii]) / scale;
        smax = 1.0 / (b_A[ii] - scale);
        ix = (ii - i) + 512;
        for (int k{A_tmp}; k <= ix; k++) {
          b_A[k - 1] *= smax;
        }
        absxk = scale;
      }
    }
    b_A[ii] = absxk;
    if (i + 1 < 4) {
      scale = b_A[ii];
      b_A[ii] = 1.0;
      if (tau[i] != 0.0) {
        boolean_T exitg2;
        lastv = 512 - i;
        knt = (ii - i) + 511;
        while ((lastv > 0) && (b_A[knt] == 0.0)) {
          lastv--;
          knt--;
        }
        pvt = 2 - i;
        exitg2 = false;
        while (!exitg2 && (pvt + 1 > 0)) {
          ix = (ii + (pvt << 9)) + 512;
          knt = ix;
          do {
            exitg1 = 0;
            if (knt + 1 <= ix + lastv) {
              if (b_A[knt] != 0.0) {
                exitg1 = 1;
              } else {
                knt++;
              }
            } else {
              pvt--;
              exitg1 = 2;
            }
          } while (exitg1 == 0);
          if (exitg1 == 1) {
            exitg2 = true;
          }
        }
      } else {
        lastv = 0;
        pvt = -1;
      }
      if (lastv > 0) {
        if (pvt + 1 != 0) {
          std::memset(&work[0], 0,
                      static_cast<unsigned int>(pvt + 1) * sizeof(double));
          A_tmp = (ii + (pvt << 9)) + 513;
          for (int j{ii + 513}; j <= A_tmp; j += 512) {
            smax = 0.0;
            ix = j + lastv;
            for (int k{j}; k < ix; k++) {
              smax += b_A[k - 1] * b_A[(ii + k) - j];
            }
            ix = ((j - ii) - 513) / 512;
            work[ix] += smax;
          }
        }
        if (!(-tau[i] == 0.0)) {
          ix = ii + 512;
          for (int k{0}; k <= pvt; k++) {
            smax = work[k];
            if (smax != 0.0) {
              smax *= -tau[i];
              A_tmp = lastv + ix;
              for (int j{ix + 1}; j <= A_tmp; j++) {
                b_A[j - 1] += b_A[((ii + j) - ix) - 1] * smax;
              }
            }
            ix += 512;
          }
        }
      }
      b_A[ii] = scale;
    }
    for (int k{i + 2}; k < 5; k++) {
      ix = i + ((k - 1) << 9);
      smax = Y[k - 1];
      if (smax != 0.0) {
        scale = std::abs(b_A[ix]) / smax;
        scale = 1.0 - scale * scale;
        if (scale < 0.0) {
          scale = 0.0;
        }
        absxk = smax / vn2[k - 1];
        absxk = scale * (absxk * absxk);
        if (absxk <= 1.4901161193847656E-8) {
          smax = internal::blas::xnrm2(511 - i, b_A, ix + 2);
          Y[k - 1] = smax;
          vn2[k - 1] = smax;
        } else {
          Y[k - 1] = smax * std::sqrt(scale);
        }
      }
    }
  }
  pvt = 0;
  smax = 1.1368683772161603E-12 * std::abs(b_A[0]);
  while ((pvt < 4) && !(std::abs(b_A[pvt + (pvt << 9)]) <= smax)) {
    pvt++;
  }
  std::copy(&B[0], &B[512], &b_B[0]);
  for (int j{0}; j < 4; j++) {
    Y[j] = 0.0;
    if (tau[j] != 0.0) {
      smax = b_B[j];
      for (int k{j + 2}; k < 513; k++) {
        smax += b_A[(k + (j << 9)) - 1] * b_B[k - 1];
      }
      smax *= tau[j];
      if (smax != 0.0) {
        b_B[j] -= smax;
        for (int k{j + 2}; k < 513; k++) {
          b_B[k - 1] -= b_A[(k + (j << 9)) - 1] * smax;
        }
      }
    }
  }
  for (int k{0}; k < pvt; k++) {
    Y[jpvt[k] - 1] = b_B[k];
  }
  for (int k{pvt}; k >= 1; k--) {
    ix = jpvt[k - 1] - 1;
    knt = (k - 1) << 9;
    Y[ix] /= b_A[(k + knt) - 1];
    for (int j{0}; j <= k - 2; j++) {
      A_tmp = jpvt[j] - 1;
      Y[A_tmp] -= Y[ix] * b_A[j + knt];
    }
  }
}

} // namespace coder

//
// File trailer for mldivide.cpp
//
// [EOF]
//
