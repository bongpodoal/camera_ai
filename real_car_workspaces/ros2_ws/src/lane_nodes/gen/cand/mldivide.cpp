//
// Academic License - for use in teaching, academic research, and meeting
// course requirements at degree granting institutions only.  Not for
// government, commercial, or other organizational use.
// File: mldivide.cpp
//
// MATLAB Coder version            : 26.2
// C/C++ source code generated on  : 06-Dec-2026 21:22:39
//

// Include Files
#include "mldivide.h"
#include "rt_nonfinite.h"
#include "xnrm2.h"
#include <algorithm>
#include <cmath>
#include <cstring>
#include <emmintrin.h>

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
  int b_i;
  int exitg1;
  int ix;
  int rankA;
  signed char jpvt[2];
  std::copy(&A[0], &A[1024], &b_A[0]);
  for (int j{0}; j < 2; j++) {
    boolean_T b;
    jpvt[j] = static_cast<signed char>(j + 1);
    work[j] = 0.0;
    b_i = (j << 9) + 1;
    temp = 0.0;
    scale = 3.312168642111238E-170;
    for (int k{b_i}; k <= b_i + 511; k++) {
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
      ix = b_i;
      do {
        exitg1 = 0;
        if (ix <= b_i + 511) {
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
    int knt;
    int pvt;
    knt = i << 9;
    ii = knt + i;
    ix = 0;
    if ((2 - i > 1) && (Y[1] > Y[i])) {
      ix = 1;
    }
    pvt = i + ix;
    if (pvt != i) {
      ix = pvt << 9;
      for (int k{0}; k < 512; k++) {
        b_i = ix + k;
        temp = b_A[b_i];
        rankA = knt + k;
        b_A[b_i] = b_A[rankA];
        b_A[rankA] = temp;
      }
      ix = jpvt[pvt];
      jpvt[pvt] = jpvt[i];
      jpvt[i] = static_cast<signed char>(ix);
      Y[pvt] = Y[i];
      vn2[pvt] = vn2[i];
    }
    absxk = b_A[ii];
    pvt = ii + 2;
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
        rankA = (((((ix - ii) - 1) / 2) << 1) + ii) + 2;
        b_i = rankA - 2;
        do {
          knt++;
          for (int k{pvt}; k <= b_i; k += 2) {
            _mm_storeu_pd(&b_A[k - 1],
                          _mm_mul_pd(_mm_set1_pd(9.9792015476736E+291),
                                     _mm_loadu_pd(&b_A[k - 1])));
          }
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
        b_i = rankA - 2;
        for (int k{pvt}; k <= b_i; k += 2) {
          _mm_storeu_pd(&b_A[k - 1], _mm_mul_pd(_mm_set1_pd(temp),
                                                _mm_loadu_pd(&b_A[k - 1])));
        }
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
        b_i = (((((ix - ii) - 1) / 2) << 1) + ii) + 2;
        rankA = b_i - 2;
        for (int k{pvt}; k <= rankA; k += 2) {
          _mm_storeu_pd(&b_A[k - 1], _mm_mul_pd(_mm_set1_pd(temp),
                                                _mm_loadu_pd(&b_A[k - 1])));
        }
        for (int k{b_i}; k <= ix; k++) {
          b_A[k - 1] *= temp;
        }
        absxk = scale;
      }
    }
    b_A[ii] = absxk;
    if (i + 1 < 2) {
      scale = b_A[ii];
      b_A[ii] = 1.0;
      rankA = ii + 513;
      if (tau[0] != 0.0) {
        knt = 512;
        b_i = ii + 511;
        while ((knt > 0) && (b_A[b_i] == 0.0)) {
          knt--;
          b_i--;
        }
        pvt = 1;
        ix = ii + 512;
        do {
          exitg1 = 0;
          if (ix + 1 <= (ii + knt) + 512) {
            if (b_A[ix] != 0.0) {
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
          for (int j{rankA}; j <= rankA; j += 512) {
            temp = 0.0;
            b_i = j + knt;
            for (int k{j}; k < b_i; k++) {
              temp += b_A[k - 1] * b_A[(ii + k) - j];
            }
            ix = ((j - ii) - 513) / 512;
            work[ix] += temp;
          }
        }
        if (!(-tau[0] == 0.0)) {
          b_i = ii + 512;
          for (int k{0}; k < pvt; k++) {
            if (work[0] != 0.0) {
              temp = work[0] * -tau[0];
              ix = knt + b_i;
              for (int j{b_i + 1}; j <= ix; j++) {
                b_A[j - 1] += b_A[((ii + j) - b_i) - 1] * temp;
              }
            }
            b_i += 512;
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
        ix = j + 512;
        b_i = j + 510;
        for (int k{j + 2}; k <= b_i; k += 2) {
          _mm_storeu_pd(
              &b_B[k - 1],
              _mm_sub_pd(_mm_loadu_pd(&b_B[k - 1]),
                         _mm_mul_pd(_mm_loadu_pd(&b_A[(k + (j << 9)) - 1]),
                                    _mm_set1_pd(temp))));
        }
        for (int k{ix}; k < 513; k++) {
          b_B[511] -= b_A[(j << 9) + 511] * temp;
        }
      }
    }
  }
  for (int k{0}; k < rankA; k++) {
    Y[jpvt[k] - 1] = b_B[k];
  }
  for (int k{rankA}; k >= 1; k--) {
    ix = jpvt[k - 1] - 1;
    b_i = (k - 1) << 9;
    Y[ix] /= b_A[(k + b_i) - 1];
    for (int j{0}; j <= k - 2; j++) {
      Y[jpvt[0] - 1] -= Y[ix] * b_A[b_i];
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
    int mmj;
    signed char b_i;
    mmj = 2 - j;
    b = j * 5;
    jA = 5 - j;
    a = 0;
    smax = std::abs(b_A[b]);
    for (int k{2}; k < jA; k++) {
      double s;
      s = std::abs(b_A[(b + k) - 1]);
      if (s > smax) {
        a = k - 1;
        smax = s;
      }
    }
    if (b_A[b + a] != 0.0) {
      int vectorUB;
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
      jA = (b - j) + 4;
      a = (((((jA - b) - 1) / 2) << 1) + b) + 2;
      vectorUB = a - 2;
      for (int i{b + 2}; i <= vectorUB; i += 2) {
        _mm_storeu_pd(&b_A[i - 1], _mm_div_pd(_mm_loadu_pd(&b_A[i - 1]),
                                              _mm_set1_pd(b_A[b])));
      }
      for (int i{a}; i <= jA; i++) {
        b_A[i - 1] /= b_A[b];
      }
    }
    jA = b;
    for (int k{0}; k <= mmj; k++) {
      smax = b_A[(b + (k << 2)) + 4];
      if (smax != 0.0) {
        a = (jA - j) + 8;
        for (int i{jA + 6}; i <= a; i++) {
          b_A[i - 1] += b_A[((b + i) - jA) - 5] * -smax;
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
  for (int k{0}; k < 4; k++) {
    jA = k << 2;
    if (B[k] != 0.0) {
      for (int i{k + 2}; i < 5; i++) {
        B[i - 1] -= B[k] * b_A[(i + jA) - 1];
      }
    }
  }
  for (int k{3}; k >= 0; k--) {
    jA = k << 2;
    smax = B[k];
    if (smax != 0.0) {
      smax /= b_A[k + jA];
      B[k] = smax;
      for (int i{0}; i < k; i++) {
        B[i] -= B[k] * b_A[i + jA];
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
  int b_i;
  int exitg1;
  int ix;
  int pvt;
  signed char jpvt[4];
  std::copy(&A[0], &A[2048], &b_A[0]);
  for (int j{0}; j < 4; j++) {
    boolean_T b;
    jpvt[j] = static_cast<signed char>(j + 1);
    work[j] = 0.0;
    b_i = (j << 9) + 1;
    smax = 0.0;
    scale = 3.312168642111238E-170;
    for (int k{b_i}; k <= b_i + 511; k++) {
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
      ix = b_i;
      do {
        exitg1 = 0;
        if (ix <= b_i + 511) {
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
    b_i = 0;
    if (4 - i > 1) {
      smax = Y[i];
      for (int k{2}; k < ix; k++) {
        scale = Y[(i + k) - 1];
        if (scale > smax) {
          b_i = k - 1;
          smax = scale;
        }
      }
    }
    pvt = i + b_i;
    if (pvt != i) {
      ix = pvt << 9;
      for (int k{0}; k < 512; k++) {
        b_i = ix + k;
        smax = b_A[b_i];
        A_tmp = lastv + k;
        b_A[b_i] = b_A[A_tmp];
        b_A[A_tmp] = smax;
      }
      ix = jpvt[pvt];
      jpvt[pvt] = jpvt[i];
      jpvt[i] = static_cast<signed char>(ix);
      Y[pvt] = Y[i];
      vn2[pvt] = vn2[i];
    }
    absxk = b_A[ii];
    lastv = ii + 2;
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
        pvt = 0;
        ix = (ii - i) + 512;
        A_tmp = (((((ix - ii) - 1) / 2) << 1) + ii) + 2;
        b_i = A_tmp - 2;
        do {
          pvt++;
          for (int k{lastv}; k <= b_i; k += 2) {
            _mm_storeu_pd(&b_A[k - 1],
                          _mm_mul_pd(_mm_set1_pd(9.9792015476736E+291),
                                     _mm_loadu_pd(&b_A[k - 1])));
          }
          for (int k{A_tmp}; k <= ix; k++) {
            b_A[k - 1] *= 9.9792015476736E+291;
          }
          scale *= 9.9792015476736E+291;
          absxk *= 9.9792015476736E+291;
        } while ((std::abs(scale) < 1.0020841800044864E-292) && (pvt < 20));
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
        b_i = A_tmp - 2;
        for (int k{lastv}; k <= b_i; k += 2) {
          _mm_storeu_pd(&b_A[k - 1], _mm_mul_pd(_mm_set1_pd(smax),
                                                _mm_loadu_pd(&b_A[k - 1])));
        }
        for (int k{A_tmp}; k <= ix; k++) {
          b_A[k - 1] *= smax;
        }
        for (int k{0}; k < pvt; k++) {
          scale *= 1.0020841800044864E-292;
        }
        absxk = scale;
      } else {
        tau[i] = (scale - b_A[ii]) / scale;
        smax = 1.0 / (b_A[ii] - scale);
        ix = (ii - i) + 512;
        b_i = (((((ix - ii) - 1) / 2) << 1) + ii) + 2;
        A_tmp = b_i - 2;
        for (int k{lastv}; k <= A_tmp; k += 2) {
          _mm_storeu_pd(&b_A[k - 1], _mm_mul_pd(_mm_set1_pd(smax),
                                                _mm_loadu_pd(&b_A[k - 1])));
        }
        for (int k{b_i}; k <= ix; k++) {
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
        lastv = 512 - i;
        b_i = (ii - i) + 511;
        while ((lastv > 0) && (b_A[b_i] == 0.0)) {
          lastv--;
          b_i--;
        }
        pvt = 2 - i;
        while (pvt + 1 > 0) {
          ix = (ii + (pvt << 9)) + 512;
          b_i = ix;
          do {
            exitg1 = 0;
            if (b_i + 1 <= ix + lastv) {
              if (b_A[b_i] != 0.0) {
                exitg1 = 1;
              } else {
                b_i++;
              }
            } else {
              pvt--;
              exitg1 = 2;
            }
          } while (exitg1 == 0);
          if (exitg1 == 1) {
            break;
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
            b_i = j + lastv;
            for (int k{j}; k < b_i; k++) {
              smax += b_A[k - 1] * b_A[(ii + k) - j];
            }
            ix = ((j - ii) - 513) / 512;
            work[ix] += smax;
          }
        }
        if (!(-tau[i] == 0.0)) {
          b_i = ii + 512;
          for (int k{0}; k <= pvt; k++) {
            smax = work[k];
            if (smax != 0.0) {
              smax *= -tau[i];
              ix = lastv + b_i;
              for (int j{b_i + 1}; j <= ix; j++) {
                b_A[j - 1] += b_A[((ii + j) - b_i) - 1] * smax;
              }
            }
            b_i += 512;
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
        ix = ((((511 - j) / 2) << 1) + j) + 2;
        b_i = ix - 2;
        for (int k{j + 2}; k <= b_i; k += 2) {
          _mm_storeu_pd(
              &b_B[k - 1],
              _mm_sub_pd(_mm_loadu_pd(&b_B[k - 1]),
                         _mm_mul_pd(_mm_loadu_pd(&b_A[(k + (j << 9)) - 1]),
                                    _mm_set1_pd(smax))));
        }
        for (int k{ix}; k < 513; k++) {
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
    b_i = (k - 1) << 9;
    Y[ix] /= b_A[(k + b_i) - 1];
    for (int j{0}; j <= k - 2; j++) {
      A_tmp = jpvt[j] - 1;
      Y[A_tmp] -= Y[ix] * b_A[j + b_i];
    }
  }
}

} // namespace coder

//
// File trailer for mldivide.cpp
//
// [EOF]
//
