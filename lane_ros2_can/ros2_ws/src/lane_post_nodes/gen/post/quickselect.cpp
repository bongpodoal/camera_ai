//
// Academic License - for use in teaching, academic research, and meeting
// course requirements at degree granting institutions only.  Not for
// government, commercial, or other organizational use.
// File: quickselect.cpp
//
// MATLAB Coder version            : 26.1
// C/C++ source code generated on  : 26-Nov-2026 22:59:22
//

// Include Files
#include "quickselect.h"
#include "rt_nonfinite.h"

// Function Declarations
namespace coder {
namespace internal {
static int thirdOfFive(const double v_data[], int ia, int ib);

}
} // namespace coder

// Function Definitions
//
// Arguments    : const double v_data[]
//                int ia
//                int ib
// Return Type  : int
//
namespace coder {
namespace internal {
static int thirdOfFive(const double v_data[], int ia, int ib)
{
  int im;
  if ((ia == ib) || (ia + 1 == ib)) {
    im = ia;
  } else if ((ia + 2 == ib) || (ia + 3 == ib)) {
    double v4;
    v4 = v_data[ia - 1];
    if (v4 < v_data[ia]) {
      if (v_data[ia] < v_data[ia + 1]) {
        im = ia + 1;
      } else if (v4 < v_data[ia + 1]) {
        im = ia + 2;
      } else {
        im = ia;
      }
    } else if (v4 < v_data[ia + 1]) {
      im = ia;
    } else if (v_data[ia] < v_data[ia + 1]) {
      im = ia + 2;
    } else {
      im = ia + 1;
    }
  } else {
    double v4;
    double v5;
    int j2;
    int j3;
    int j4;
    int j5;
    v4 = v_data[ia - 1];
    if (v4 < v_data[ia]) {
      if (v_data[ia] < v_data[ia + 1]) {
        im = ia;
        j2 = ia;
        j3 = ia + 2;
      } else if (v4 < v_data[ia + 1]) {
        im = ia;
        j2 = ia + 1;
        j3 = ia + 1;
      } else {
        im = ia + 2;
        j2 = ia - 1;
        j3 = ia + 1;
      }
    } else if (v4 < v_data[ia + 1]) {
      im = ia + 1;
      j2 = ia - 1;
      j3 = ia + 2;
    } else if (v_data[ia] < v_data[ia + 1]) {
      im = ia + 1;
      j2 = ia + 1;
      j3 = ia;
    } else {
      im = ia + 2;
      j2 = ia;
      j3 = ia;
    }
    j4 = ia;
    j5 = ia + 1;
    v4 = v_data[ia + 2];
    v5 = v_data[ia + 3];
    if (v5 < v4) {
      j4 = ia + 1;
      j5 = ia;
      v5 = v4;
      v4 = v_data[ia + 3];
    }
    if (!(v5 < v_data[im - 1])) {
      if (v5 < v_data[j2]) {
        im = j5 + 3;
      } else if (v4 < v_data[j2]) {
        im = j2 + 1;
      } else if (v4 < v_data[j3 - 1]) {
        im = j4 + 3;
      } else {
        im = j3;
      }
    }
  }
  return im;
}

//
// Arguments    : double v_data[]
//                int n
//                int vlen
//                int &nfirst
//                int &nlast
// Return Type  : double
//
double quickselect(double v_data[], int n, int vlen, int &nfirst, int &nlast)
{
  double vn;
  if (n > vlen) {
    vn = rtNaN;
    nfirst = 0;
    nlast = 0;
  } else {
    int ia;
    int ib;
    int ifirst;
    int ilast;
    int ipiv;
    int oldnv;
    boolean_T checkspeed;
    boolean_T exitg1;
    boolean_T isslow;
    ipiv = n;
    ia = 0;
    ib = vlen - 1;
    ifirst = 1;
    ilast = vlen - 1;
    oldnv = vlen;
    checkspeed = false;
    isslow = false;
    exitg1 = false;
    while (!exitg1 && (ia + 1 < ib + 1)) {
      boolean_T guard1;
      vn = v_data[ipiv - 1];
      v_data[ipiv - 1] = v_data[ib];
      v_data[ib] = vn;
      ilast = ia;
      ipiv = -1;
      for (int k{ia + 1}; k <= ib; k++) {
        double vk;
        vk = v_data[k - 1];
        if (vk == vn) {
          v_data[k - 1] = v_data[ilast];
          v_data[ilast] = vk;
          ipiv++;
          ilast++;
        } else if (vk < vn) {
          v_data[k - 1] = v_data[ilast];
          v_data[ilast] = vk;
          ilast++;
        }
      }
      v_data[ib] = v_data[ilast];
      v_data[ilast] = vn;
      guard1 = false;
      if (n <= ilast + 1) {
        ifirst = ilast - ipiv;
        if (n >= ifirst) {
          exitg1 = true;
        } else {
          ib = ilast - 1;
          guard1 = true;
        }
      } else {
        ia = ilast + 1;
        guard1 = true;
      }
      if (guard1) {
        ilast = (ib - ia) + 1;
        if (checkspeed) {
          isslow = (ilast > oldnv / 2);
          oldnv = ilast;
        }
        checkspeed = !checkspeed;
        if (isslow) {
          while (ilast > 1) {
            int b_nlast;
            int i;
            int ngroupsof5;
            ngroupsof5 =
                static_cast<int>(static_cast<unsigned int>(ilast) / 5U);
            b_nlast = ilast - ngroupsof5 * 5;
            ilast = ngroupsof5;
            i = static_cast<unsigned char>(ngroupsof5);
            for (int k{0}; k < i; k++) {
              ipiv = (ia + k * 5) + 1;
              ipiv = thirdOfFive(v_data, ipiv, ipiv + 4) - 1;
              ifirst = ia + k;
              vn = v_data[ifirst];
              v_data[ifirst] = v_data[ipiv];
              v_data[ipiv] = vn;
            }
            if (b_nlast > 0) {
              ipiv = (ia + ngroupsof5 * 5) + 1;
              ipiv = thirdOfFive(v_data, ipiv, (ipiv + b_nlast) - 1) - 1;
              ifirst = ia + ngroupsof5;
              vn = v_data[ifirst];
              v_data[ifirst] = v_data[ipiv];
              v_data[ipiv] = vn;
              ilast = ngroupsof5 + 1;
            }
          }
        } else if (ilast >= 3) {
          ipiv =
              ia + static_cast<int>(static_cast<unsigned int>(ilast - 1) >> 1);
          if (v_data[ia] < v_data[ipiv]) {
            if (!(v_data[ipiv] < v_data[ib])) {
              if (v_data[ia] < v_data[ib]) {
                ipiv = ib;
              } else {
                ipiv = ia;
              }
            }
          } else if (v_data[ia] < v_data[ib]) {
            ipiv = ia;
          } else if (v_data[ipiv] < v_data[ib]) {
            ipiv = ib;
          }
          if (ipiv + 1 > ia + 1) {
            vn = v_data[ia];
            v_data[ia] = v_data[ipiv];
            v_data[ipiv] = vn;
          }
        }
        ipiv = ia + 1;
        ifirst = ia + 1;
        ilast = ib;
      }
    }
    vn = v_data[ilast];
    nfirst = ifirst;
    nlast = ilast + 1;
  }
  return vn;
}

} // namespace internal
} // namespace coder

//
// File trailer for quickselect.cpp
//
// [EOF]
//
