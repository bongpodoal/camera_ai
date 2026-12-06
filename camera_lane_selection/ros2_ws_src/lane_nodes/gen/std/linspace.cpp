//
// Academic License - for use in teaching, academic research, and meeting
// course requirements at degree granting institutions only.  Not for
// government, commercial, or other organizational use.
// File: linspace.cpp
//
// MATLAB Coder version            : 26.2
// C/C++ source code generated on  : 06-Dec-2026 21:22:50
//

// Include Files
#include "linspace.h"
#include "rt_nonfinite.h"
#include <cmath>
#include <emmintrin.h>

// Variable Definitions
static const int iv[4]{0, 1, 2, 3};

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
  double dv2[4];
  double dv[2];
  double dv1[2];
  int b_iv[4];
  y[29] = d2;
  y[0] = d1;
  if (d1 == -d2) {
    __m128d r;
    __m128d r1;
    __m128d r2;
    double d2scaled;
    d2scaled = d2 / 29.0;
    r = _mm_set1_pd(2.0);
    r1 = _mm_set1_pd(31.0);
    r2 = _mm_set1_pd(d2scaled);
    for (int k{0}; k <= 24; k += 4) {
      _mm_storeu_si128(
          (__m128i *)&b_iv[0],
          _mm_add_epi32(_mm_add_epi32(_mm_set1_epi32(k),
                                      _mm_loadu_si128((const __m128i *)&iv[0])),
                        _mm_set1_epi32(2)));
      dv2[0] = b_iv[0];
      dv2[1] = b_iv[1];
      dv2[2] = b_iv[2];
      dv2[3] = b_iv[3];
      _mm_storeu_pd(
          &y[k + 1],
          _mm_mul_pd(_mm_sub_pd(_mm_mul_pd(r, _mm_loadu_pd(&dv2[0])), r1), r2));
      _mm_storeu_pd(
          &y[k + 3],
          _mm_mul_pd(_mm_sub_pd(_mm_mul_pd(r, _mm_loadu_pd(&dv2[2])), r1), r2));
    }
  } else if (((d1 < 0.0) != (d2 < 0.0)) &&
             ((std::abs(d1) > 8.988465674311579E+307) ||
              (std::abs(d2) > 8.988465674311579E+307))) {
    double d2scaled;
    double delta2;
    d2scaled = d1 / 29.0;
    delta2 = d2 / 29.0;
    for (int k{0}; k <= 26; k += 2) {
      dv[0] = static_cast<double>(k) + 1.0;
      dv[1] = static_cast<double>(k) + 2.0;
      dv1[0] = static_cast<double>(k) + 1.0;
      dv1[1] = static_cast<double>(k) + 2.0;
      _mm_storeu_pd(
          &y[k + 1],
          _mm_sub_pd(
              _mm_add_pd(_mm_set1_pd(d1),
                         _mm_mul_pd(_mm_set1_pd(delta2), _mm_loadu_pd(&dv[0]))),
              _mm_mul_pd(_mm_set1_pd(d2scaled), _mm_loadu_pd(&dv1[0]))));
    }
  } else {
    double d2scaled;
    d2scaled = (d2 - d1) / 29.0;
    for (int k{0}; k <= 26; k += 2) {
      dv[0] = static_cast<double>(k) + 1.0;
      dv[1] = static_cast<double>(k) + 2.0;
      _mm_storeu_pd(&y[k + 1], _mm_add_pd(_mm_set1_pd(d1),
                                          _mm_mul_pd(_mm_loadu_pd(&dv[0]),
                                                     _mm_set1_pd(d2scaled))));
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
  double dv[4];
  double dv1[2];
  double dv2[2];
  int b_iv[4];
  y[11] = d2;
  y[0] = d1;
  if (d1 == -d2) {
    __m128d r1;
    __m128d r2;
    __m128d r3;
    __m128i r;
    double d2scaled;
    d2scaled = d2 / 11.0;
    r = _mm_set1_epi32(2);
    _mm_storeu_si128(
        (__m128i *)&b_iv[0],
        _mm_add_epi32(_mm_add_epi32(_mm_set1_epi32(0),
                                    _mm_loadu_si128((const __m128i *)&iv[0])),
                      r));
    dv[0] = b_iv[0];
    dv[1] = b_iv[1];
    dv[2] = b_iv[2];
    dv[3] = b_iv[3];
    r1 = _mm_set1_pd(2.0);
    r2 = _mm_set1_pd(13.0);
    r3 = _mm_set1_pd(d2scaled);
    _mm_storeu_pd(
        &y[1],
        _mm_mul_pd(_mm_sub_pd(_mm_mul_pd(r1, _mm_loadu_pd(&dv[0])), r2), r3));
    _mm_storeu_pd(
        &y[3],
        _mm_mul_pd(_mm_sub_pd(_mm_mul_pd(r1, _mm_loadu_pd(&dv[2])), r2), r3));
    _mm_storeu_si128(
        (__m128i *)&b_iv[0],
        _mm_add_epi32(_mm_add_epi32(_mm_set1_epi32(4),
                                    _mm_loadu_si128((const __m128i *)&iv[0])),
                      r));
    dv[0] = b_iv[0];
    dv[1] = b_iv[1];
    dv[2] = b_iv[2];
    dv[3] = b_iv[3];
    _mm_storeu_pd(
        &y[5],
        _mm_mul_pd(_mm_sub_pd(_mm_mul_pd(r1, _mm_loadu_pd(&dv[0])), r2), r3));
    _mm_storeu_pd(
        &y[7],
        _mm_mul_pd(_mm_sub_pd(_mm_mul_pd(r1, _mm_loadu_pd(&dv[2])), r2), r3));
    y[9] = 7.0 * d2scaled;
    y[10] = 9.0 * d2scaled;
  } else if (((d1 < 0.0) != (d2 < 0.0)) &&
             ((std::abs(d1) > 8.988465674311579E+307) ||
              (std::abs(d2) > 8.988465674311579E+307))) {
    double d2scaled;
    double delta2;
    d2scaled = d1 / 11.0;
    delta2 = d2 / 11.0;
    for (int k{0}; k <= 8; k += 2) {
      dv1[0] = static_cast<double>(k) + 1.0;
      dv1[1] = static_cast<double>(k) + 2.0;
      dv2[0] = static_cast<double>(k) + 1.0;
      dv2[1] = static_cast<double>(k) + 2.0;
      _mm_storeu_pd(
          &y[k + 1],
          _mm_sub_pd(
              _mm_add_pd(_mm_set1_pd(d1), _mm_mul_pd(_mm_set1_pd(delta2),
                                                     _mm_loadu_pd(&dv1[0]))),
              _mm_mul_pd(_mm_set1_pd(d2scaled), _mm_loadu_pd(&dv2[0]))));
    }
  } else {
    double d2scaled;
    d2scaled = (d2 - d1) / 11.0;
    for (int k{0}; k <= 8; k += 2) {
      dv1[0] = static_cast<double>(k) + 1.0;
      dv1[1] = static_cast<double>(k) + 2.0;
      _mm_storeu_pd(&y[k + 1], _mm_add_pd(_mm_set1_pd(d1),
                                          _mm_mul_pd(_mm_loadu_pd(&dv1[0]),
                                                     _mm_set1_pd(d2scaled))));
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
  double dv1[4];
  double dv[2];
  double dv2[2];
  int b_iv[4];
  y[9] = d2;
  y[0] = d1;
  if (d1 == -d2) {
    __m128d r1;
    __m128d r2;
    __m128d r3;
    __m128i r;
    r = _mm_set1_epi32(2);
    _mm_storeu_si128(
        (__m128i *)&b_iv[0],
        _mm_add_epi32(_mm_add_epi32(_mm_set1_epi32(0),
                                    _mm_loadu_si128((const __m128i *)&iv[0])),
                      r));
    dv1[0] = b_iv[0];
    dv1[1] = b_iv[1];
    dv1[2] = b_iv[2];
    dv1[3] = b_iv[3];
    r1 = _mm_set1_pd(2.0);
    r2 = _mm_set1_pd(11.0);
    r3 = _mm_set1_pd(d2 / 9.0);
    _mm_storeu_pd(
        &y[1],
        _mm_mul_pd(_mm_sub_pd(_mm_mul_pd(r1, _mm_loadu_pd(&dv1[0])), r2), r3));
    _mm_storeu_pd(
        &y[3],
        _mm_mul_pd(_mm_sub_pd(_mm_mul_pd(r1, _mm_loadu_pd(&dv1[2])), r2), r3));
    _mm_storeu_si128(
        (__m128i *)&b_iv[0],
        _mm_add_epi32(_mm_add_epi32(_mm_set1_epi32(4),
                                    _mm_loadu_si128((const __m128i *)&iv[0])),
                      r));
    dv1[0] = b_iv[0];
    dv1[1] = b_iv[1];
    dv1[2] = b_iv[2];
    dv1[3] = b_iv[3];
    _mm_storeu_pd(
        &y[5],
        _mm_mul_pd(_mm_sub_pd(_mm_mul_pd(r1, _mm_loadu_pd(&dv1[0])), r2), r3));
    _mm_storeu_pd(
        &y[7],
        _mm_mul_pd(_mm_sub_pd(_mm_mul_pd(r1, _mm_loadu_pd(&dv1[2])), r2), r3));
  } else if (((d1 < 0.0) != (d2 < 0.0)) &&
             ((std::abs(d1) > 8.988465674311579E+307) ||
              (std::abs(d2) > 8.988465674311579E+307))) {
    __m128d r1;
    __m128d r2;
    __m128d r3;
    dv[0] = 1.0;
    dv[1] = 2.0;
    dv2[0] = 1.0;
    dv2[1] = 2.0;
    r1 = _mm_set1_pd(d1);
    r2 = _mm_set1_pd(d2 / 9.0);
    r3 = _mm_set1_pd(d1 / 9.0);
    _mm_storeu_pd(
        &y[1], _mm_sub_pd(_mm_add_pd(r1, _mm_mul_pd(r2, _mm_loadu_pd(&dv[0]))),
                          _mm_mul_pd(r3, _mm_loadu_pd(&dv2[0]))));
    dv[0] = 3.0;
    dv[1] = 4.0;
    dv2[0] = 3.0;
    dv2[1] = 4.0;
    _mm_storeu_pd(
        &y[3], _mm_sub_pd(_mm_add_pd(r1, _mm_mul_pd(r2, _mm_loadu_pd(&dv[0]))),
                          _mm_mul_pd(r3, _mm_loadu_pd(&dv2[0]))));
    dv[0] = 5.0;
    dv[1] = 6.0;
    dv2[0] = 5.0;
    dv2[1] = 6.0;
    _mm_storeu_pd(
        &y[5], _mm_sub_pd(_mm_add_pd(r1, _mm_mul_pd(r2, _mm_loadu_pd(&dv[0]))),
                          _mm_mul_pd(r3, _mm_loadu_pd(&dv2[0]))));
    dv[0] = 7.0;
    dv[1] = 8.0;
    dv2[0] = 7.0;
    dv2[1] = 8.0;
    _mm_storeu_pd(
        &y[7], _mm_sub_pd(_mm_add_pd(r1, _mm_mul_pd(r2, _mm_loadu_pd(&dv[0]))),
                          _mm_mul_pd(r3, _mm_loadu_pd(&dv2[0]))));
  } else {
    __m128d r1;
    __m128d r2;
    dv[0] = 1.0;
    dv[1] = 2.0;
    r1 = _mm_set1_pd(d1);
    r2 = _mm_set1_pd((d2 - d1) / 9.0);
    _mm_storeu_pd(&y[1], _mm_add_pd(r1, _mm_mul_pd(_mm_loadu_pd(&dv[0]), r2)));
    dv[0] = 3.0;
    dv[1] = 4.0;
    _mm_storeu_pd(&y[3], _mm_add_pd(r1, _mm_mul_pd(_mm_loadu_pd(&dv[0]), r2)));
    dv[0] = 5.0;
    dv[1] = 6.0;
    _mm_storeu_pd(&y[5], _mm_add_pd(r1, _mm_mul_pd(_mm_loadu_pd(&dv[0]), r2)));
    dv[0] = 7.0;
    dv[1] = 8.0;
    _mm_storeu_pd(&y[7], _mm_add_pd(r1, _mm_mul_pd(_mm_loadu_pd(&dv[0]), r2)));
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
  double dv[4];
  double dv1[2];
  double dv2[2];
  int b_iv[4];
  y[19] = d2;
  y[0] = d1;
  if (d1 == -d2) {
    __m128d r1;
    __m128d r2;
    __m128d r3;
    __m128i r;
    double d2scaled;
    d2scaled = d2 / 19.0;
    r = _mm_set1_epi32(2);
    _mm_storeu_si128(
        (__m128i *)&b_iv[0],
        _mm_add_epi32(_mm_add_epi32(_mm_set1_epi32(0),
                                    _mm_loadu_si128((const __m128i *)&iv[0])),
                      r));
    dv[0] = b_iv[0];
    dv[1] = b_iv[1];
    dv[2] = b_iv[2];
    dv[3] = b_iv[3];
    r1 = _mm_set1_pd(2.0);
    r2 = _mm_set1_pd(21.0);
    r3 = _mm_set1_pd(d2scaled);
    _mm_storeu_pd(
        &y[1],
        _mm_mul_pd(_mm_sub_pd(_mm_mul_pd(r1, _mm_loadu_pd(&dv[0])), r2), r3));
    _mm_storeu_pd(
        &y[3],
        _mm_mul_pd(_mm_sub_pd(_mm_mul_pd(r1, _mm_loadu_pd(&dv[2])), r2), r3));
    _mm_storeu_si128(
        (__m128i *)&b_iv[0],
        _mm_add_epi32(_mm_add_epi32(_mm_set1_epi32(4),
                                    _mm_loadu_si128((const __m128i *)&iv[0])),
                      r));
    dv[0] = b_iv[0];
    dv[1] = b_iv[1];
    dv[2] = b_iv[2];
    dv[3] = b_iv[3];
    _mm_storeu_pd(
        &y[5],
        _mm_mul_pd(_mm_sub_pd(_mm_mul_pd(r1, _mm_loadu_pd(&dv[0])), r2), r3));
    _mm_storeu_pd(
        &y[7],
        _mm_mul_pd(_mm_sub_pd(_mm_mul_pd(r1, _mm_loadu_pd(&dv[2])), r2), r3));
    _mm_storeu_si128(
        (__m128i *)&b_iv[0],
        _mm_add_epi32(_mm_add_epi32(_mm_set1_epi32(8),
                                    _mm_loadu_si128((const __m128i *)&iv[0])),
                      r));
    dv[0] = b_iv[0];
    dv[1] = b_iv[1];
    dv[2] = b_iv[2];
    dv[3] = b_iv[3];
    _mm_storeu_pd(
        &y[9],
        _mm_mul_pd(_mm_sub_pd(_mm_mul_pd(r1, _mm_loadu_pd(&dv[0])), r2), r3));
    _mm_storeu_pd(
        &y[11],
        _mm_mul_pd(_mm_sub_pd(_mm_mul_pd(r1, _mm_loadu_pd(&dv[2])), r2), r3));
    _mm_storeu_si128(
        (__m128i *)&b_iv[0],
        _mm_add_epi32(_mm_add_epi32(_mm_set1_epi32(12),
                                    _mm_loadu_si128((const __m128i *)&iv[0])),
                      r));
    dv[0] = b_iv[0];
    dv[1] = b_iv[1];
    dv[2] = b_iv[2];
    dv[3] = b_iv[3];
    _mm_storeu_pd(
        &y[13],
        _mm_mul_pd(_mm_sub_pd(_mm_mul_pd(r1, _mm_loadu_pd(&dv[0])), r2), r3));
    _mm_storeu_pd(
        &y[15],
        _mm_mul_pd(_mm_sub_pd(_mm_mul_pd(r1, _mm_loadu_pd(&dv[2])), r2), r3));
    y[17] = 15.0 * d2scaled;
    y[18] = 17.0 * d2scaled;
  } else if (((d1 < 0.0) != (d2 < 0.0)) &&
             ((std::abs(d1) > 8.988465674311579E+307) ||
              (std::abs(d2) > 8.988465674311579E+307))) {
    double d2scaled;
    double delta2;
    d2scaled = d1 / 19.0;
    delta2 = d2 / 19.0;
    for (int k{0}; k <= 16; k += 2) {
      dv1[0] = static_cast<double>(k) + 1.0;
      dv1[1] = static_cast<double>(k) + 2.0;
      dv2[0] = static_cast<double>(k) + 1.0;
      dv2[1] = static_cast<double>(k) + 2.0;
      _mm_storeu_pd(
          &y[k + 1],
          _mm_sub_pd(
              _mm_add_pd(_mm_set1_pd(d1), _mm_mul_pd(_mm_set1_pd(delta2),
                                                     _mm_loadu_pd(&dv1[0]))),
              _mm_mul_pd(_mm_set1_pd(d2scaled), _mm_loadu_pd(&dv2[0]))));
    }
  } else {
    double d2scaled;
    d2scaled = (d2 - d1) / 19.0;
    for (int k{0}; k <= 16; k += 2) {
      dv1[0] = static_cast<double>(k) + 1.0;
      dv1[1] = static_cast<double>(k) + 2.0;
      _mm_storeu_pd(&y[k + 1], _mm_add_pd(_mm_set1_pd(d1),
                                          _mm_mul_pd(_mm_loadu_pd(&dv1[0]),
                                                     _mm_set1_pd(d2scaled))));
    }
  }
}

} // namespace coder

//
// File trailer for linspace.cpp
//
// [EOF]
//
