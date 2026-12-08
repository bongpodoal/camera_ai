//
// Academic License - for use in teaching, academic research, and meeting
// course requirements at degree granting institutions only.  Not for
// government, commercial, or other organizational use.
// File: lane_std_core.cpp
//
// MATLAB Coder version            : 26.1
// C/C++ source code generated on  : 2026-12-08 20:49:44
//

// Include Files
#include "lane_std_core.h"
#include "lane_std_core_data.h"
#include "lane_std_core_initialize.h"
#include "linspace.h"
#include "mean.h"
#include "mldivide.h"
#include "mod.h"
#include "nnz.h"
#include "polyfit.h"
#include "rt_nonfinite.h"
#include <algorithm>
#include <cmath>
#include <cstring>

// Type Definitions
struct struct_T {
  boolean_T v;
  double p[4];
  double xr[2];
  double conf;
  double id;
};

struct b_struct_T {
  boolean_T v;
  struct_T L;
  struct_T R;
  double W;
  double coast;
  double conf;
  boolean_T vL;
  boolean_T vR;
  double hL;
  double hR;
  double gL;
  double gR;
  struct_T mL;
  struct_T mR;
  double nF;
  double cL;
  double cR;
  boolean_T fL;
  boolean_T fR;
  double kL;
  double kR;
  double Wh[20];
  double nW;
  double bN;
};

struct c_struct_T {
  struct_T C[8];
  double nC;
  double frame;
  double dt;
  double v;
  double dpsi;
};

struct d_struct_T {
  b_struct_T Sc;
  double prevFr;
  double qn;
  c_struct_T Q[3];
  double hn;
  double hf[8];
  boolean_T hr[16];
};

struct e_struct_T {
  double srcL;
  double srcR;
  struct_T L;
  struct_T R;
  double W;
};

// Variable Definitions
static d_struct_T lv;

static double yawPrev;

// Function Declarations
static void S0_(b_struct_T &S);

static double a0gate_(struct_T &F, double &src, boolean_T P_v,
                      const double P_p[4], const double P_xr[2], double P_conf,
                      double n0, boolean_T fake);

static boolean_T center_(const double L_p[4], const double L_xr[2],
                         double L_conf, const double R_p[4],
                         const double R_xr[2], double R_conf, double c_p[4],
                         double c_xr[2], double &c_conf, double &c_id);

static boolean_T common_(const double a_xr[2], const double b_xr[2],
                         double X[12]);

static double fuse_(struct_T &M, boolean_T P_v, const double P_p[4],
                    const double P_xr[2]);

static boolean_T move_(const double l0_p[4], const double l0_xr[2],
                       double l0_conf, double dx, double dy, double dpsi,
                       double l_p[4], double l_xr[2], double &l_conf,
                       double &l_id);

static double pick_axis_(const struct_T C[8], double n, double &j,
                         double &side);

static double pick_nearest_(const struct_T C[8], double n,
                            const double path_p[4], boolean_T havePred,
                            double &iR);

static double range_(struct_T &FL, struct_T &FR, double &sL, double &sR,
                     const struct_T &pL, const struct_T &pR, double c0L,
                     double c0R, double Wprev, double &cR);

static double rt_powd_snf(double u0, double u1);

static void select_(const struct_T Cl[8], double nC, double f, b_struct_T &S,
                    double prevFr, double dt, double vEgo, double dpsi,
                    e_struct_T &res);

static double vgate_(struct_T &V, const struct_T &R, boolean_T on);

static void wupd_(double &W, double Wm, double Wh[20], double &nW);

// Function Definitions
//
// Arguments    : b_struct_T &S
// Return Type  : void
//
static void S0_(b_struct_T &S)
{
  S.v = false;
  S.L.v = false;
  S.L.p[0] = 0.0;
  S.L.p[1] = 0.0;
  S.L.p[2] = 0.0;
  S.L.p[3] = 0.0;
  S.L.xr[0] = 0.0;
  S.L.xr[1] = 0.0;
  S.L.conf = 0.0;
  S.L.id = 0.0;
  S.R.v = false;
  S.R.p[0] = 0.0;
  S.R.p[1] = 0.0;
  S.R.p[2] = 0.0;
  S.R.p[3] = 0.0;
  S.R.xr[0] = 0.0;
  S.R.xr[1] = 0.0;
  S.R.conf = 0.0;
  S.R.id = 0.0;
  S.W = 3.0;
  S.coast = 0.0;
  S.conf = 0.0;
  S.vL = false;
  S.vR = false;
  S.hL = 0.0;
  S.hR = 0.0;
  S.gL = 0.0;
  S.gR = 0.0;
  S.mL.v = false;
  S.mL.p[0] = 0.0;
  S.mL.p[1] = 0.0;
  S.mL.p[2] = 0.0;
  S.mL.p[3] = 0.0;
  S.mL.xr[0] = 0.0;
  S.mL.xr[1] = 0.0;
  S.mL.conf = 0.0;
  S.mL.id = 0.0;
  S.mR.v = false;
  S.mR.p[0] = 0.0;
  S.mR.p[1] = 0.0;
  S.mR.p[2] = 0.0;
  S.mR.p[3] = 0.0;
  S.mR.xr[0] = 0.0;
  S.mR.xr[1] = 0.0;
  S.mR.conf = 0.0;
  S.mR.id = 0.0;
  S.nF = 0.0;
  S.cL = 0.0;
  S.cR = 0.0;
  S.fL = false;
  S.fR = false;
  S.kL = 99.0;
  S.kR = 99.0;
  std::memset(&S.Wh[0], 0, 20U * sizeof(double));
  S.nW = 0.0;
  S.bN = 0.0;
}

//
// a0 변화 제한: |a0 새 − a0 기존| > A0Gate × |a0 기존| 이면 기존 선(ego 이동한
// 직전 선)을 그대로 씀 → src 4(예측)
//
// Arguments    : struct_T &F
//                double &src
//                boolean_T P_v
//                const double P_p[4]
//                const double P_xr[2]
//                double P_conf
//                double n0
//                boolean_T fake
// Return Type  : double
//
static double a0gate_(struct_T &F, double &src, boolean_T P_v,
                      const double P_p[4], const double P_xr[2], double P_conf,
                      double n0, boolean_T fake)
{
  double n;
  n = 0.0;
  if (P_v && (!fake || !(F.conf >= 0.25) || !(F.xr[1] - F.xr[0] >= 3.0)) &&
      (std::abs(F.p[0] - P_p[0]) >= 1.0E+6) && (n0 < 10.0)) {
    //  (12-06 수정 2) 기존 선이 가상선에서 이어진 것이면 강한 실측 후보는 제한
    //  없이 받음
    F.v = true;
    F.p[0] = P_p[0];
    F.p[1] = P_p[1];
    F.p[2] = P_p[2];
    F.p[3] = P_p[3];
    F.xr[0] = P_xr[0];
    F.xr[1] = P_xr[1];
    F.conf = P_conf;
    F.id = 0.0;
    src = 4.0;
    n = n0 + 1.0;
  }
  return n;
}

//
// Arguments    : const double L_p[4]
//                const double L_xr[2]
//                double L_conf
//                const double R_p[4]
//                const double R_xr[2]
//                double R_conf
//                double c_p[4]
//                double c_xr[2]
//                double &c_conf
//                double &c_id
// Return Type  : boolean_T
//
static boolean_T center_(const double L_p[4], const double L_xr[2],
                         double L_conf, const double R_p[4],
                         const double R_xr[2], double R_conf, double c_p[4],
                         double c_xr[2], double &c_conf, double &c_id)
{
  double X[12];
  double xr_idx_0;
  double xr_idx_1;
  boolean_T c_v;
  boolean_T guard1;
  boolean_T ok;
  c_v = false;
  c_p[0] = 0.0;
  c_p[1] = 0.0;
  c_p[2] = 0.0;
  c_p[3] = 0.0;
  c_xr[0] = 0.0;
  c_xr[1] = 0.0;
  c_conf = 0.0;
  c_id = 0.0;
  xr_idx_0 = std::fmax(L_xr[0], R_xr[0]);
  xr_idx_1 = std::fmin(L_xr[1], R_xr[1]);
  ok = (xr_idx_1 - xr_idx_0 >= 1.5);
  std::memset(&X[0], 0, 12U * sizeof(double));
  if (ok) {
    coder::b_linspace(xr_idx_0, xr_idx_1, X);
  }
  xr_idx_0 = X[0];
  xr_idx_1 = X[11];
  guard1 = false;
  if (!ok) {
    //  겹치는 구간이 짧으면 더 긴 선의 범위를 씀
    if (L_xr[1] - L_xr[0] >= R_xr[1] - R_xr[0]) {
      xr_idx_0 = L_xr[0];
      xr_idx_1 = L_xr[1];
    } else {
      xr_idx_0 = R_xr[0];
      xr_idx_1 = R_xr[1];
    }
    if (!(xr_idx_1 - xr_idx_0 < 1.5)) {
      guard1 = true;
    }
  } else {
    guard1 = true;
  }
  if (guard1) {
    double b_L_p[30];
    double b_X[30];
    double d;
    double d1;
    double d2;
    double d3;
    double d4;
    double d5;
    coder::linspace(xr_idx_0, xr_idx_1, b_X);
    c_v = true;
    //  ================================================================ 곡선
    //  도우미
    xr_idx_0 = L_p[0];
    xr_idx_1 = L_p[1];
    d = L_p[2];
    d1 = L_p[3];
    d2 = R_p[0];
    d3 = R_p[1];
    d4 = R_p[2];
    d5 = R_p[3];
    for (int i{0}; i < 30; i++) {
      double d6;
      d6 = b_X[i];
      b_L_p[i] = ((xr_idx_0 + d6 * (xr_idx_1 + d6 * (d + d6 * d1))) +
                  (d2 + d6 * (d3 + d6 * (d4 + d6 * d5)))) /
                 2.0;
    }
    double c[4];
    coder::b_polyfit(b_X, b_L_p, c);
    c_p[0] = c[3];
    c_p[1] = c[2];
    c_p[2] = c[1];
    c_p[3] = c[0];
    c_xr[0] = b_X[0];
    c_xr[1] = b_X[29];
    c_conf = std::fmin(L_conf, R_conf);
  }
  return c_v;
}

//
// Arguments    : const double a_xr[2]
//                const double b_xr[2]
//                double X[12]
// Return Type  : boolean_T
//
static boolean_T common_(const double a_xr[2], const double b_xr[2],
                         double X[12])
{
  double d;
  double d1;
  boolean_T ok;
  d = std::fmax(a_xr[0], b_xr[0]);
  d1 = std::fmin(a_xr[1], b_xr[1]);
  ok = (d1 - d >= 1.5);
  std::memset(&X[0], 0, 12U * sizeof(double));
  if (ok) {
    coder::b_linspace(d, d1, X);
  }
  return ok;
}

//
// Y_F = a Y_M + (1-a) Y_P  (Gate 통과 시)
//
// Arguments    : struct_T &M
//                boolean_T P_v
//                const double P_p[4]
//                const double P_xr[2]
// Return Type  : double
//
static double fuse_(struct_T &M, boolean_T P_v, const double P_p[4],
                    const double P_xr[2])
{
  double fused;
  fused = 0.0;
  if (P_v) {
    double b_M;
    double b_d;
    double c_M;
    double d;
    double d1;
    double d2;
    double d3;
    double d_M;
    double e_M;
    if (std::fmin(M.xr[1], P_xr[1]) - std::fmax(M.xr[0], P_xr[0]) >= 1.5) {
      double X[12];
      double y[12];
      coder::b_linspace(std::fmax(M.xr[0], P_xr[0]),
                        std::fmin(M.xr[1], P_xr[1]), X);
      //  ================================================================ 곡선
      //  도우미
      b_M = M.p[0];
      c_M = M.p[1];
      d_M = M.p[2];
      e_M = M.p[3];
      b_d = P_p[0];
      d1 = P_p[1];
      d2 = P_p[2];
      d3 = P_p[3];
      for (int k{0}; k < 12; k++) {
        d = X[k];
        d = (b_M + d * (c_M + d * (d_M + d * e_M))) -
            (b_d + d * (d1 + d * (d2 + d * d3)));
        X[k] = d;
        y[k] = std::abs(d);
      }
      d = coder::mean(y);
    } else {
      d = rtNaN;
    }
    if (!std::isnan(d) && !(d > 0.6)) {
      double a[30];
      double b_X[30];
      d = std::fmin(0.95, std::fmax(0.3, 0.7 * (M.conf + 0.5)));
      coder::linspace(M.xr[0], M.xr[1], b_X);
      //  ================================================================ 곡선
      //  도우미
      b_M = M.p[0];
      c_M = M.p[1];
      d_M = M.p[2];
      e_M = M.p[3];
      b_d = P_p[0];
      d1 = P_p[1];
      d2 = P_p[2];
      d3 = P_p[3];
      for (int k{0}; k < 30; k++) {
        fused = b_X[k];
        a[k] = d * (b_M + fused * (c_M + fused * (d_M + fused * e_M))) +
               (1.0 - d) * (b_d + fused * (d1 + fused * (d2 + fused * d3)));
      }
      double c[4];
      coder::b_polyfit(b_X, a, c);
      M.p[0] = c[3];
      M.p[1] = c[2];
      M.p[2] = c[1];
      M.p[3] = c[0];
      fused = 1.0;
    }
  }
  return fused;
}

//
// p' = R(-dpsi) (p - [dx; dy]) 후 재적합 (X >= 0.3 인 점만; 고정 크기로 마스크
// 처리)
//
// Arguments    : const double l0_p[4]
//                const double l0_xr[2]
//                double l0_conf
//                double dx
//                double dy
//                double dpsi
//                double l_p[4]
//                double l_xr[2]
//                double &l_conf
//                double &l_id
// Return Type  : boolean_T
//
static boolean_T move_(const double l0_p[4], const double l0_xr[2],
                       double l0_conf, double dx, double dy, double dpsi,
                       double l_p[4], double l_xr[2], double &l_conf,
                       double &l_id)
{
  double Q[60];
  double X[30];
  double c;
  double d;
  double d1;
  double d2;
  double hi;
  double s;
  int X_tmp;
  boolean_T k[30];
  boolean_T l_v;
  //  ================================================================ Ego
  //  Motion 예측 / 융합 / 가상 차선
  l_v = false;
  l_p[0] = 0.0;
  l_p[1] = 0.0;
  l_p[2] = 0.0;
  l_p[3] = 0.0;
  l_xr[0] = 0.0;
  l_xr[1] = 0.0;
  l_conf = 0.0;
  l_id = 0.0;
  coder::linspace(l0_xr[0], l0_xr[1], X);
  //  ================================================================ 곡선
  //  도우미
  c = std::cos(-dpsi);
  s = std::sin(-dpsi);
  std::memset(&Q[0], 0, 60U * sizeof(double));
  hi = l0_p[0];
  d = l0_p[1];
  d1 = l0_p[2];
  d2 = l0_p[3];
  for (int j{0}; j < 30; j++) {
    double d3;
    double d4;
    double d5;
    double d6;
    X_tmp = j << 1;
    d3 = X[j];
    d4 = d3 - dx;
    d5 = Q[X_tmp] + c * d4;
    d6 = Q[X_tmp + 1] + s * d4;
    d4 = (hi + d3 * (d + d3 * (d1 + d3 * d2))) - dy;
    d5 += -s * d4;
    Q[X_tmp] = d5;
    d6 += c * d4;
    Q[X_tmp + 1] = d6;
    k[j] = (d5 >= 0.3);
  }
  if (coder::intnnz(k) >= 6) {
    double dv[120];
    s = rtInf;
    hi = rtMinusInf;
    for (int j{0}; j < 30; j++) {
      l_v = k[j];
      if (l_v) {
        c = Q[j << 1];
        s = std::fmin(s, c);
        hi = std::fmax(hi, c);
      }
      X[j] = l_v;
      c = Q[j << 1];
      dv[j] = rt_powd_snf(c, 3.0);
      dv[j + 30] = c * c;
      dv[j + 60] = c;
      dv[j + 90] = 1.0;
    }
    for (int j{0}; j < 4; j++) {
      for (int i{0}; i < 30; i++) {
        X_tmp = i + 30 * j;
        dv[X_tmp] *= X[i];
      }
    }
    for (int j{0}; j < 30; j++) {
      X[j] = Q[(j << 1) + 1] * static_cast<double>(k[j]);
    }
    double cc[4];
    coder::mldivide(dv, X, cc);
    //  마스크된 행은 0 → 선택된 점만의 3차 최소제곱 (polyfit 과 같은 해)
    l_v = true;
    l_p[0] = cc[3];
    l_p[1] = cc[2];
    l_p[2] = cc[1];
    l_p[3] = cc[0];
    l_xr[0] = s;
    l_xr[1] = hi;
    l_conf = l0_conf;
  }
  return l_v;
}

//
// 차량 축(Y=0) 기준: 가장 가까운 선 k, 반대쪽 가장 가까운 선 j
//
// Arguments    : const struct_T C[8]
//                double n
//                double &j
//                double &side
// Return Type  : double
//
static double pick_axis_(const struct_T C[8], double n, double &j, double &side)
{
  double k;
  //  ================================================================ 선택
  k = 0.0;
  j = 0.0;
  side = 0.0;
  if (!(n == 0.0)) {
    double rel[8];
    double best;
    double d;
    unsigned int a;
    int b_i;
    for (int i{0}; i < 8; i++) {
      rel[i] = rtNaN;
    }
    b_i = static_cast<int>(n);
    a = 0U;
    best = rtInf;
    for (int i{0}; i < b_i; i++) {
      d = std::fmin(std::fmax(6.0, C[i].xr[0]), C[i].xr[1]);
      //  ================================================================ 곡선
      //  도우미
      d = C[i].p[0] + d * (C[i].p[1] + d * (C[i].p[2] + d * C[i].p[3]));
      rel[i] = d;
      d = std::abs(d);
      if ((d <= 5.0) && (d < best)) {
        best = d;
        a = static_cast<unsigned int>(i) + 1U;
      }
    }
    if (a != 0U) {
      double bd;
      double sa;
      unsigned int b;
      k = rel[static_cast<int>(a) - 1];
      if (std::isnan(k)) {
        sa = rtNaN;
      } else if (k < 0.0) {
        sa = -1.0;
      } else {
        sa = (k > 0.0);
      }
      if (sa == 0.0) {
        sa = 1.0;
      }
      b = 0U;
      bd = rtInf;
      for (int i{0}; i < b_i; i++) {
        d = rel[i];
        if (std::isnan(d)) {
          best = rtNaN;
        } else if (d < 0.0) {
          best = -1.0;
        } else {
          best = (d > 0.0);
        }
        if ((best == -sa) && (std::abs(d) <= 5.0)) {
          d = std::abs(d - k);
          if ((d >= 2.0) && (d < bd)) {
            bd = d;
            b = static_cast<unsigned int>(i) + 1U;
          }
          //  [시험] 간격 상한(WidthMax)·기억 폭 차이(WTol) 조건 제거
        }
      }
      if (b == 0U) {
        k = a;
        side = sa;
      } else {
        side = 1.0;
        if (sa > 0.0) {
          k = a;
          j = b;
        } else {
          k = b;
          j = a;
        }
      }
    }
  }
  return k;
}

//
// 진행 경로에서 가장 가까운 선을 기준선으로, 반대쪽에서 기준선에 가장 가까운
// 선을 짝으로
//
// Arguments    : const struct_T C[8]
//                double n
//                const double path_p[4]
//                boolean_T havePred
//                double &iR
// Return Type  : double
//
static double pick_nearest_(const struct_T C[8], double n,
                            const double path_p[4], boolean_T havePred,
                            double &iR)
{
  double iL;
  iL = 0.0;
  iR = 0.0;
  if (!(n < 2.0)) {
    double rel[8];
    double b_d;
    double bd;
    double best;
    double d;
    double d1;
    double d2;
    double d3;
    double d4;
    double d5;
    unsigned int a;
    int b_i;
    for (int i{0}; i < 8; i++) {
      rel[i] = rtNaN;
    }
    b_i = static_cast<int>(n);
    a = 0U;
    best = rtInf;
    d = path_p[0];
    d1 = path_p[1];
    d2 = path_p[2];
    d3 = path_p[3];
    for (int i{0}; i < b_i; i++) {
      double X[10];
      coder::d_linspace(C[i].xr[0], C[i].xr[1], X);
      //  ================================================================ 곡선
      //  도우미
      b_d = C[i].p[0];
      d4 = C[i].p[1];
      d5 = C[i].p[2];
      bd = C[i].p[3];
      for (int i1{0}; i1 < 10; i1++) {
        double d6;
        d6 = X[i1];
        d6 = (b_d + d6 * (d4 + d6 * (d5 + d6 * bd))) -
             (d + d6 * (d1 + d6 * (d2 + d6 * d3)));
        X[i1] = d6;
      }
      b_d = coder::b_mean(X);
      rel[i] = b_d;
      if (havePred && !(std::abs(b_d) <= 5.0)) {
        b_d = rtNaN;
        rel[i] = rtNaN;
      }
      if (!std::isnan(b_d)) {
        b_d = std::abs(b_d);
        if ((b_d <= 5.0) && (b_d < best)) {
          best = b_d;
          a = static_cast<unsigned int>(i) + 1U;
        }
      }
    }
    if (a != 0U) {
      unsigned int b;
      b = 0U;
      bd = rtInf;
      for (int i{0}; i < b_i; i++) {
        b_d = rel[i];
        if (!std::isnan(b_d)) {
          d5 = rel[static_cast<int>(a) - 1];
          if (std::isnan(b_d)) {
            b_d = rtNaN;
          } else if (b_d < 0.0) {
            b_d = -1.0;
          } else {
            b_d = (b_d > 0.0);
          }
          if (std::isnan(d5)) {
            d4 = rtNaN;
          } else if (d5 < 0.0) {
            d4 = -1.0;
          } else {
            d4 = (d5 > 0.0);
          }
          if (b_d == -d4) {
            b_d = std::abs(rel[i] - d5);
            if ((b_d >= 2.0) && (b_d < bd)) {
              bd = b_d;
              b = static_cast<unsigned int>(i) + 1U;
            }
            //  [시험] 간격 상한(WidthMax)·기억 폭 차이(WTol) 조건 제거
          }
        }
      }
      if (b != 0U) {
        if (rel[static_cast<int>(a) - 1] > 0.0) {
          iL = a;
          iR = b;
        } else {
          iL = b;
          iR = a;
        }
      }
    }
  }
  return iL;
}

//
// a0 범위 검사(11-25): 실측 선 a0 가 왼쪽 0~RangeMax · 오른쪽 −RangeMax~0
// 밖이면
//
// Arguments    : struct_T &FL
//                struct_T &FR
//                double &sL
//                double &sR
//                const struct_T &pL
//                const struct_T &pR
//                double c0L
//                double c0R
//                double Wprev
//                double &cR
// Return Type  : double
//
static double range_(struct_T &FL, struct_T &FR, double &sL, double &sR,
                     const struct_T &pL, const struct_T &pR, double c0L,
                     double c0R, double Wprev, double &cR)
{
  double cL;
  boolean_T oR;
  boolean_T wL;
  boolean_T wR;
  if (((sL == 1.0) || (sL == 2.0)) &&
      (!(FL.p[0] > 0.0) || !(FL.p[0] < 1.0E+6))) {
    wR = true;
  } else {
    wR = false;
  }
  //    RangeHold 프레임 동안 대기: 이전 선 유지 → 없으면 반대쪽 정상 실측에서
  //    가상선 → 그것도 없으면 출력 없음.
  if (((sR == 1.0) || (sR == 2.0)) &&
      (!(FR.p[0] < 0.0) || !(FR.p[0] > -1.0E+6))) {
    oR = true;
  } else {
    oR = false;
  }
  //    RangeHold 프레임 넘게 계속 밖이면 그 선을 인정
  cL = 0.0;
  cR = 0.0;
  if (wR) {
    cL = c0L + 1.0;
  }
  if (oR) {
    cR = c0R + 1.0;
  }
  if (wR && (cL <= 5.0)) {
    wL = true;
  } else {
    wL = false;
  }
  if (oR && (cR <= 5.0)) {
    wR = true;
  } else {
    wR = false;
  }
  if (wL && pL.v) {
    FL = pL;
    sL = 4.0;
    wL = false;
  }
  if (wR && pR.v) {
    FR = pR;
    sR = 4.0;
    wR = false;
  }
  if (wL && !wR && ((sR == 1.0) || (sR == 2.0))) {
    FL = FR;
    FL.p[0] = FR.p[0] + Wprev;
    FL.id = 0.0;
    sL = 3.0;
    wL = false;
  }
  if (wR && !wL && ((sL == 1.0) || (sL == 2.0))) {
    FR = FL;
    FR.p[0] = FL.p[0] - Wprev;
    FR.id = 0.0;
    sR = 3.0;
    wR = false;
  }
  if (wL || wR) {
    FL.v = false;
    FL.p[0] = 0.0;
    FL.p[1] = 0.0;
    FL.p[2] = 0.0;
    FL.p[3] = 0.0;
    FL.xr[0] = 0.0;
    FL.xr[1] = 0.0;
    FL.conf = 0.0;
    FL.id = 0.0;
    FR.v = false;
    FR.p[0] = 0.0;
    FR.p[1] = 0.0;
    FR.p[2] = 0.0;
    FR.p[3] = 0.0;
    FR.xr[0] = 0.0;
    FR.xr[1] = 0.0;
    FR.conf = 0.0;
    FR.id = 0.0;
    sL = 0.0;
    sR = 0.0;
  }
  return cL;
}

//
// Arguments    : double u0
//                double u1
// Return Type  : double
//
static double rt_powd_snf(double u0, double u1)
{
  double y;
  if (std::isnan(u0) || std::isnan(u1)) {
    y = rtNaN;
  } else {
    double d;
    y = std::abs(u0);
    d = std::abs(u1);
    if (std::isinf(u1)) {
      if (y == 1.0) {
        y = 1.0;
      } else if (y > 1.0) {
        if (u1 > 0.0) {
          y = rtInf;
        } else {
          y = 0.0;
        }
      } else if (u1 > 0.0) {
        y = 0.0;
      } else {
        y = rtInf;
      }
    } else if (d == 0.0) {
      y = 1.0;
    } else if (d == 1.0) {
      if (u1 > 0.0) {
        y = u0;
      } else {
        y = 1.0 / u0;
      }
    } else if (u1 == 2.0) {
      y = u0 * u0;
    } else if ((u1 == 0.5) && (u0 >= 0.0)) {
      y = std::sqrt(u0);
    } else if ((u0 < 0.0) && (u1 > std::floor(u1))) {
      y = rtNaN;
    } else {
      y = std::pow(u0, u1);
    }
  }
  return y;
}

//
// Arguments    : const struct_T Cl[8]
//                double nC
//                double f
//                b_struct_T &S
//                double prevFr
//                double dt
//                double vEgo
//                double dpsi
//                e_struct_T &res
// Return Type  : void
//
static void select_(const struct_T Cl[8], double nC, double f, b_struct_T &S,
                    double prevFr, double dt, double vEgo, double dpsi,
                    e_struct_T &res)
{
  struct_T b_expl_temp;
  struct_T expl_temp;
  struct_T gR;
  struct_T pC;
  double Whk[20];
  double path_p[4];
  double W;
  double Wk;
  double cL1;
  double cR1;
  double coast;
  double conf;
  double dx;
  double g0L;
  double g0R;
  double iL;
  double iR;
  double nF;
  double nW;
  double nWk;
  double pL_conf;
  double pR_conf;
  double srcL;
  double srcR;
  boolean_T fL0;
  boolean_T fR0;
  boolean_T havePred;
  boolean_T pL_v;
  boolean_T pR_v;
  boolean_T vOn;
  //  ================================================================ 한 프레임
  //  선정 (select_ 와 같음: nearest · AxisSingle · virtual 'prev')
  if (std::isnan(f) || (f - prevFr != 1.0)) {
    Wk = S.W;
    std::copy(&S.Wh[0], &S.Wh[20], &Whk[0]);
    nWk = S.nW;
    S0_(S);
    S.W = Wk;
    std::copy(&Whk[0], &Whk[20], &S.Wh[0]);
    S.nW = nWk;
  }
  //  번호가 끊겨도 마지막 차로 폭은 기억 (11-26)
  Wk = vEgo * dt;
  nWk = dpsi / 2.0;
  dx = Wk * std::cos(nWk);
  nWk = Wk * std::sin(nWk);
  pL_v = false;
  expl_temp.p[0] = 0.0;
  expl_temp.p[1] = 0.0;
  expl_temp.p[2] = 0.0;
  expl_temp.p[3] = 0.0;
  expl_temp.xr[0] = 0.0;
  expl_temp.xr[1] = 0.0;
  pL_conf = 0.0;
  pR_v = false;
  b_expl_temp.p[0] = 0.0;
  b_expl_temp.p[1] = 0.0;
  b_expl_temp.p[2] = 0.0;
  b_expl_temp.p[3] = 0.0;
  b_expl_temp.xr[0] = 0.0;
  b_expl_temp.xr[1] = 0.0;
  pR_conf = 0.0;
  pC.p[0] = 0.0;
  pC.p[1] = 0.0;
  pC.p[2] = 0.0;
  pC.p[3] = 0.0;
  havePred = false;
  if (S.v) {
    pL_v = move_(S.L.p, S.L.xr, S.L.conf, dx, nWk, dpsi, expl_temp.p,
                 expl_temp.xr, pL_conf, Wk);
    pR_v = move_(S.R.p, S.R.xr, S.R.conf, dx, nWk, dpsi, b_expl_temp.p,
                 b_expl_temp.xr, pR_conf, Wk);
    if (pL_v && pR_v) {
      pC.v = center_(expl_temp.p, expl_temp.xr, pL_conf, b_expl_temp.p,
                     b_expl_temp.xr, pR_conf, pC.p, pC.xr, pC.conf, pC.id);
      havePred = pC.v;
    }
  }
  if (!havePred) {
    pL_v = false;
    expl_temp.p[0] = 0.0;
    expl_temp.p[1] = 0.0;
    expl_temp.p[2] = 0.0;
    expl_temp.p[3] = 0.0;
    expl_temp.xr[0] = 0.0;
    expl_temp.xr[1] = 0.0;
    pL_conf = 0.0;
    pR_v = false;
    b_expl_temp.p[0] = 0.0;
    b_expl_temp.p[1] = 0.0;
    b_expl_temp.p[2] = 0.0;
    b_expl_temp.p[3] = 0.0;
    b_expl_temp.xr[0] = 0.0;
    b_expl_temp.xr[1] = 0.0;
    pR_conf = 0.0;
  }
  path_p[0] = 0.0;
  path_p[1] = 0.0;
  path_p[2] = 0.0;
  path_p[3] = 0.0;
  if (havePred) {
    path_p[0] = pC.p[0];
    path_p[1] = pC.p[1];
    path_p[2] = pC.p[2];
    path_p[3] = pC.p[3];
  }
  pC.v = pL_v;
  pC.p[0] = expl_temp.p[0];
  pC.p[1] = expl_temp.p[1];
  pC.p[2] = expl_temp.p[2];
  pC.p[3] = expl_temp.p[3];
  pC.xr[0] = expl_temp.xr[0];
  pC.xr[1] = expl_temp.xr[1];
  gR.v = pR_v;
  gR.p[0] = b_expl_temp.p[0];
  gR.p[1] = b_expl_temp.p[1];
  gR.p[2] = b_expl_temp.p[2];
  gR.p[3] = b_expl_temp.p[3];
  gR.xr[0] = b_expl_temp.xr[0];
  gR.xr[1] = b_expl_temp.xr[1];
  if (havePred && S.vL) {
    pC.v = false;
    pC.p[0] = 0.0;
    pC.p[1] = 0.0;
    pC.p[2] = 0.0;
    pC.p[3] = 0.0;
    pC.xr[0] = 0.0;
    pC.xr[1] = 0.0;
  }
  if (havePred && S.vR) {
    gR.v = false;
    gR.p[0] = 0.0;
    gR.p[1] = 0.0;
    gR.p[2] = 0.0;
    gR.p[3] = 0.0;
    gR.xr[0] = 0.0;
    gR.xr[1] = 0.0;
  }
  //  차로 폭 기억(11-26): 초기화돼도 3.5 m 로 돌아가지 않고 마지막 폭 유지 (S0_
  //  의 W 는 처음 시작할 때만 Wnom)
  res.L.v = false;
  res.L.p[0] = 0.0;
  res.L.p[1] = 0.0;
  res.L.p[2] = 0.0;
  res.L.p[3] = 0.0;
  res.L.xr[0] = 0.0;
  res.L.xr[1] = 0.0;
  res.L.conf = 0.0;
  res.L.id = 0.0;
  res.R.v = false;
  res.R.p[0] = 0.0;
  res.R.p[1] = 0.0;
  res.R.p[2] = 0.0;
  res.R.p[3] = 0.0;
  res.R.xr[0] = 0.0;
  res.R.xr[1] = 0.0;
  res.R.conf = 0.0;
  res.R.id = 0.0;
  srcL = 0.0;
  srcR = 0.0;
  W = S.W;
  conf = 0.0;
  coast = 0.0;
  g0L = 0.0;
  g0R = 0.0;
  if (S.v) {
    g0L = S.gL;
    g0R = S.gR;
  }
  //  (12-06 v2 방안 4) a0 유지 횟수를 후보 없는 프레임에서 0 으로 되돌리지 않음
  std::copy(&S.Wh[0], &S.Wh[20], &Whk[0]);
  nW = S.nW;
  //  (12-06 v2 방안 5·6) 폭 기록
  if (S.v && S.fL) {
    fL0 = true;
  } else {
    fL0 = false;
  }
  if (S.v && S.fR) {
    fR0 = true;
  } else {
    fR0 = false;
  }
  //  (12-06 수정 2) 직전 선이 가상선에서 이어진 것인가           % a0 변화
  //  제한으로 기존 선을 유지한 연속 프레임 수
  nF = S.nF + 1.0;
  vOn = (S.nF + 1.0 > 50.0);
  //  가상선 조건: 처음 GateWarm 프레임은 검사 안 함
  iR = pick_nearest_(Cl, nC, path_p, havePred, iL);
  if (iR > 0.0) {
    double X[12];
    res.L = Cl[static_cast<int>(iR) - 1];
    Wk = fuse_(res.L, pC.v, pC.p, pC.xr);
    res.R = Cl[static_cast<int>(iL) - 1];
    nWk = fuse_(res.R, gR.v, gR.p, gR.xr);
    srcL = Wk + 1.0;
    g0L = a0gate_(res.L, srcL, pL_v, expl_temp.p, expl_temp.xr, pL_conf, g0L,
                  fL0);
    srcR = nWk + 1.0;
    g0R = a0gate_(res.R, srcR, pR_v, b_expl_temp.p, b_expl_temp.xr, pR_conf,
                  g0R, fR0);
    vOn = common_(res.L.xr, res.R.xr, X);
    if (vOn && ((srcL == 1.0) || (srcL == 2.0)) &&
        ((srcR == 1.0) || (srcR == 2.0))) {
      double d;
      double d1;
      //  ================================================================ 곡선
      //  도우미
      Wk = res.L.p[0];
      nWk = res.L.p[1];
      dx = res.L.p[2];
      cR1 = res.L.p[3];
      cL1 = res.R.p[0];
      conf = res.R.p[1];
      d = res.R.p[2];
      d1 = res.R.p[3];
      for (int i{0}; i < 12; i++) {
        double d2;
        d2 = X[i];
        d2 = (Wk + d2 * (nWk + d2 * (dx + d2 * cR1))) -
             (cL1 + d2 * (conf + d2 * (d + d2 * d1)));
        X[i] = d2;
      }
      wupd_(W, coder::mean(X), Whk, nW);
    }
    conf = (Cl[static_cast<int>(iR) - 1].conf +
            Cl[static_cast<int>(iL) - 1].conf) /
           2.0;
  } else {
    iR = pick_axis_(Cl, nC, nWk, Wk);
    if (nWk > 0.0) {
      double X[12];
      if (Wk > 0.0) {
        iL = iR;
        iR = nWk;
      } else {
        iL = nWk;
      }
      res.L = Cl[static_cast<int>(iL) - 1];
      Wk = fuse_(res.L, pC.v, pC.p, pC.xr);
      res.R = Cl[static_cast<int>(iR) - 1];
      nWk = fuse_(res.R, gR.v, gR.p, gR.xr);
      srcL = Wk + 1.0;
      g0L = a0gate_(res.L, srcL, pL_v, expl_temp.p, expl_temp.xr, pL_conf, g0L,
                    fL0);
      srcR = nWk + 1.0;
      g0R = a0gate_(res.R, srcR, pR_v, b_expl_temp.p, b_expl_temp.xr, pR_conf,
                    g0R, fR0);
      havePred = common_(res.L.xr, res.R.xr, X);
      if (havePred && ((srcL == 1.0) || (srcL == 2.0)) &&
          ((srcR == 1.0) || (srcR == 2.0))) {
        double d;
        double d1;
        //  ================================================================
        //  곡선 도우미
        Wk = res.L.p[0];
        nWk = res.L.p[1];
        dx = res.L.p[2];
        cR1 = res.L.p[3];
        cL1 = res.R.p[0];
        conf = res.R.p[1];
        d = res.R.p[2];
        d1 = res.R.p[3];
        for (int i{0}; i < 12; i++) {
          double d2;
          d2 = X[i];
          d2 = (Wk + d2 * (nWk + d2 * (dx + d2 * cR1))) -
               (cL1 + d2 * (conf + d2 * (d + d2 * d1)));
          X[i] = d2;
        }
        wupd_(W, coder::mean(X), Whk, nW);
      }
      conf = (Cl[static_cast<int>(iL) - 1].conf +
              Cl[static_cast<int>(iR) - 1].conf) /
             2.0;
    } else if (iR > 0.0) {
      if (Wk > 0.0) {
        res.L = Cl[static_cast<int>(iR) - 1];
        Wk = fuse_(res.L, pC.v, pC.p, pC.xr);
        srcL = Wk + 1.0;
        g0L = a0gate_(res.L, srcL, pL_v, expl_temp.p, expl_temp.xr, pL_conf,
                      g0L, fL0);
        res.R = res.L;
        res.R.p[0] = res.L.p[0] - S.W;
        res.R.id = 0.0;
        if (vOn && ((S.kR < 5.0) || ((std::abs(res.R.p[0]) < 1.2) &&
                                     (std::abs(S.mR.p[0]) >= 1.2)))) {
          havePred = true;
        } else {
          havePred = false;
        }
        srcR = vgate_(res.R, S.mR, havePred);
        if ((srcR == 3.0) && S.mR.v && res.R.v) {
          res.R.p[1] = S.mR.p[1];
          res.R.p[2] = S.mR.p[2];
          res.R.p[3] = S.mR.p[3];
        }
        //  [시험 방안 2] 가상선 모양 = 마지막 실측 자기 선
        if (pR_v && (S.kR < 5.0)) {
          res.R.v = true;
          res.R.p[0] = b_expl_temp.p[0];
          res.R.p[1] = b_expl_temp.p[1];
          res.R.p[2] = b_expl_temp.p[2];
          res.R.p[3] = b_expl_temp.p[3];
          res.R.xr[0] = b_expl_temp.xr[0];
          res.R.xr[1] = b_expl_temp.xr[1];
          res.R.conf = pR_conf;
          res.R.id = 0.0;
          srcR = 4.0;
        }
        //  (12-06 v2 방안 4) 오른쪽을 최근 HoldOwnN 프레임 안에 실측했으면
        //  가상선 대신 자기 선 예측 유지
      } else {
        res.R = Cl[static_cast<int>(iR) - 1];
        Wk = fuse_(res.R, gR.v, gR.p, gR.xr);
        srcR = Wk + 1.0;
        g0R = a0gate_(res.R, srcR, pR_v, b_expl_temp.p, b_expl_temp.xr, pR_conf,
                      g0R, fR0);
        res.L = res.R;
        res.L.p[0] = res.R.p[0] + S.W;
        res.L.id = 0.0;
        if (vOn && ((S.kL < 5.0) || ((std::abs(res.L.p[0]) < 1.2) &&
                                     (std::abs(S.mL.p[0]) >= 1.2)))) {
          havePred = true;
        } else {
          havePred = false;
        }
        srcL = vgate_(res.L, S.mL, havePred);
        if ((srcL == 3.0) && S.mL.v && res.L.v) {
          res.L.p[1] = S.mL.p[1];
          res.L.p[2] = S.mL.p[2];
          res.L.p[3] = S.mL.p[3];
        }
        //  [시험 방안 2]
        if (pL_v && (S.kL < 5.0)) {
          res.L.v = true;
          res.L.p[0] = expl_temp.p[0];
          res.L.p[1] = expl_temp.p[1];
          res.L.p[2] = expl_temp.p[2];
          res.L.p[3] = expl_temp.p[3];
          res.L.xr[0] = expl_temp.xr[0];
          res.L.xr[1] = expl_temp.xr[1];
          res.L.conf = pL_conf;
          res.L.id = 0.0;
          srcL = 4.0;
        }
        //  (12-06 v2 방안 4) 왼쪽도 같음
      }
      conf = Cl[static_cast<int>(iR) - 1].conf;
    } else if (havePred && (S.coast < 25.0)) {
      res.L = S.L;
      res.R = S.R;
      //  차선이 하나도 안 잡히면 이전 차선을 옮기지 않고 그대로 (MaxCoast
      //  10프레임 = 2 s 까지, 11-25)
      srcL = 4.0;
      srcR = 4.0;
      coast = S.coast + 1.0;
      conf = S.conf * 0.7;
    }
  }
  //  출력이 없어 상태가 비워져도 범위 밖 연속 수는 이어감
  pC = res.L;
  gR = res.R;
  expl_temp.id = 0.0;
  expl_temp.conf = pL_conf;
  expl_temp.v = pL_v;
  b_expl_temp.id = 0.0;
  b_expl_temp.conf = pR_conf;
  b_expl_temp.v = pR_v;
  cL1 =
      range_(pC, gR, srcL, srcR, expl_temp, b_expl_temp, S.cL, S.cR, S.W, cR1);
  res.L = pC;
  res.R = gR;
  if ((srcL == 4.0) && fL0) {
    srcL = 3.0;
  }
  //  [시험 12-07] 가상선에서 이어진 선은 추정(실선)으로 유지하지 않고 계속
  //  가상선(점선)으로
  if ((srcR == 4.0) && fR0) {
    srcR = 3.0;
  }
  //  a0 범위 검사(11-25)
  if (((srcL == 1.0) || (srcL == 2.0)) && ((srcR == 1.0) || (srcR == 2.0)) &&
      pC.v && gR.v) {
    //  (12-08 v2) X = 3 m 각도(도)
    Wk = 57.29577951308232 *
         std::atan((pC.p[1] + 2.0 * pC.p[2] * 4.5) + 3.0 * pC.p[3] * 20.25);
    //  (12-08 v2) X = 3 m 각도(도)
    dx = 57.29577951308232 *
         std::atan((gR.p[1] + 2.0 * gR.p[2] * 4.5) + 3.0 * gR.p[3] * 20.25);
    if (std::abs(Wk - dx) > 15.0) {
      //  [시험 12-07] 좌우 평행 검사: X=4.5 m 각도 차 > 15도면 직전 자기 선과
      //  더 달라진 쪽을 버리고 반대편 평행 가상선으로
      nWk = std::abs(Wk);
      if (pL_v) {
        //  (12-08 v2) X = 3 m 각도(도)
        nWk = std::abs(
            Wk - 57.29577951308232 *
                     std::atan((expl_temp.p[1] + 2.0 * expl_temp.p[2] * 4.5) +
                               3.0 * expl_temp.p[3] * 20.25));
      }
      Wk = std::abs(dx);
      if (pR_v) {
        //  (12-08 v2) X = 3 m 각도(도)
        Wk = std::abs(dx - 57.29577951308232 *
                               std::atan((b_expl_temp.p[1] +
                                          2.0 * b_expl_temp.p[2] * 4.5) +
                                         3.0 * b_expl_temp.p[3] * 20.25));
      }
      if (Wk >= nWk) {
        pC.p[0] -= S.W;
        pC.id = 0.0;
        res.R = pC;
        srcR = 3.0;
      } else {
        gR.p[0] += S.W;
        gR.id = 0.0;
        res.L = gR;
        srcL = 3.0;
      }
      W = S.W;
      std::copy(&S.Wh[0], &S.Wh[20], &Whk[0]);
      nW = S.nW;
      //  이 프레임의 폭 측정은 무효
    }
  }
  //  [시험 방안 2] 평행 규칙 끔: 추정 선도 자기 모양 유지   % (12-06 v2 평행)
  //  옛 선·유지 선을 써도 위치(a0)만 그 선, 기울기·곡률은 반대쪽 실측 선 → 평행
  //  [시험 방안 2] 평행 규칙 끔
  //  [시험 12-07] 가상선 a0 이동 제한(VRate) 끔: 가상선은 반대편 선의 완전한
  //  평행 이동
  if ((srcL == 3.0) && res.L.v && res.R.v && (srcR != 3.0) && (srcR != 0.0)) {
    res.L.p[0] = res.R.p[0] + S.W;
    res.L.p[1] = res.R.p[1];
    res.L.p[2] = res.R.p[2];
    res.L.p[3] = res.R.p[3];
  }
  //  [시험 12-07] 가상선 = 반대편 실선(실측·추정)의 완전한 평행 이동: a0 =
  //  반대편 a0 ± 기억 폭 W, a1~a3 = 반대편, 무조건 (a1 만 맞추면 a1·a2 보상
  //  때문에 흔들림)
  if ((srcR == 3.0) && res.L.v && res.R.v && (srcL != 3.0) && (srcL != 0.0)) {
    res.R.p[0] = res.L.p[0] - S.W;
    res.R.p[1] = res.L.p[1];
    res.R.p[2] = res.L.p[2];
    res.R.p[3] = res.L.p[3];
  }
  if ((srcL == 3.0) && res.L.v && res.R.v && (srcR != 3.0) && (srcR != 0.0) &&
      (res.L.p[0] < 0.9)) {
    res.L.p[0] = std::fmax(-res.R.p[0], 0.9);
  }
  //  (12-08 v2 보강 1) 가상선 하한: 가상선이 차 반폭(VMin 0.9 m) 안쪽이나
  //  반대편이면
  if ((srcR == 3.0) && res.L.v && res.R.v && (srcL != 3.0) && (srcL != 0.0) &&
      (res.R.p[0] > -0.9)) {
    res.R.p[0] = std::fmin(-res.L.p[0], -0.9);
  }
  //    반대편 실측 선과 차 중심 대칭 위치로 (차가 차로 가운데 있다고 봄)
  if ((srcL == 1.0) || (srcL == 2.0)) {
    vOn = true;
  } else {
    vOn = false;
  }
  if ((srcR == 1.0) || (srcR == 2.0)) {
    havePred = true;
  } else {
    havePred = false;
  }
  if (!vOn || !havePred) {
    Whk[19] = 0.0;
  }
  //  [시험 폭 갱신] 양쪽 실측이 끊기면 연속 프레임 수 0
  if (Whk[17] > 0.0) {
    Whk[18] = 0.0;
  } else {
    Whk[18]++;
  }
  Whk[17] = 0.0;
  //  [12-07 폭 초기화] Wh(19) = 마지막 W 갱신 뒤 프레임 수 (Wh(18) = 이번
  //  프레임 갱신 표시)
  if (Whk[18] >= 100.0) {
    W = 3.0;
    Whk[18] = 0.0;
  }
  //    WReset(100) 프레임 넘게 갱신 없으면 W = Wnom(3.5 m)
  Wk = std::fmin(S.kL + 1.0, 99.0);
  nWk = std::fmin(S.kR + 1.0, 99.0);
  if (vOn) {
    Wk = 0.0;
  }
  if (havePred) {
    nWk = 0.0;
  }
  //  (12-06 v2) 마지막 실측 뒤 프레임 수
  dx = 0.0;
  if (res.L.v && !vOn && !havePred) {
    dx = S.bN + 1.0;
  }
  //  (12-06 v2) 두 선 모두 실측 아님(예측·가상) 연속 프레임 수
  if (dx > 5.0) {
    res.L.v = false;
    res.L.p[0] = 0.0;
    res.L.p[1] = 0.0;
    res.L.p[2] = 0.0;
    res.L.p[3] = 0.0;
    res.L.xr[0] = 0.0;
    res.L.xr[1] = 0.0;
    res.L.conf = 0.0;
    res.L.id = 0.0;
    res.R.v = false;
    res.R.p[0] = 0.0;
    res.R.p[1] = 0.0;
    res.R.p[2] = 0.0;
    res.R.p[3] = 0.0;
    res.R.xr[0] = 0.0;
    res.R.xr[1] = 0.0;
    res.R.conf = 0.0;
    res.R.id = 0.0;
    srcL = 0.0;
    srcR = 0.0;
    dx = 0.0;
  }
  //    BothMax(5프레임 = 1 s) 넘으면 차선 없음
  pC = S.mL;
  gR = S.mR;
  if ((srcL == 1.0) || (srcL == 2.0)) {
    pC = res.L;
  }
  if ((srcR == 1.0) || (srcR == 2.0)) {
    gR = res.R;
  }
  //  마지막 실측 선 기억 (가상선·예측·유지 선은 제외, 차선이 끊겨도 남음)
  if ((srcL == 3.0) || ((srcL == 4.0) && fL0)) {
    havePred = true;
  } else {
    havePred = false;
  }
  if ((srcR == 3.0) || ((srcR == 4.0) && fR0)) {
    vOn = true;
  } else {
    vOn = false;
  }
  //  (12-06 수정 2) 가상선(3)이면 표시, 실측(1·2)이 들어오면 지움,
  //  예측·유지(4)는 이어감
  if (!res.L.v) {
    S0_(S);
    S.W = W;
    S.mL = pC;
    S.mR = gR;
    S.nF = nF;
    S.cL = cL1;
    S.cR = cR1;
    S.kL = Wk;
    S.kR = nWk;
    std::copy(&Whk[0], &Whk[20], &S.Wh[0]);
    S.nW = nW;
  } else {
    S.v = true;
    S.L = res.L;
    S.R = res.R;
    S.W = W;
    S.coast = coast;
    S.conf = conf;
    S.vL = (srcL == 3.0);
    S.vR = (srcR == 3.0);
    S.hL = 0.0;
    S.hR = 0.0;
    S.gL = g0L;
    S.gR = g0R;
    S.mL = pC;
    S.mR = gR;
    S.nF++;
    S.cL = cL1;
    S.cR = cR1;
    S.fL = havePred;
    S.fR = vOn;
    S.kL = Wk;
    S.kR = nWk;
    std::copy(&Whk[0], &Whk[20], &S.Wh[0]);
    S.nW = nW;
    S.bN = dx;
  }
  res.srcL = srcL;
  res.srcR = srcR;
  res.W = W;
}

//
// 가상선 조건: 가상선 a0 가 마지막 실측 선 R 보다 VGate(10%) 넘게 다르면 R 을
// 그대로 씀 → src 4(유지, 출력 2)
//
// Arguments    : struct_T &V
//                const struct_T &R
//                boolean_T on
// Return Type  : double
//
static double vgate_(struct_T &V, const struct_T &R, boolean_T on)
{
  double src;
  src = 3.0;
  if (on && R.v && (std::abs(V.p[0] - R.p[0]) > 0.1 * std::abs(R.p[0]))) {
    V = R;
    src = 4.0;
  }
  return src;
}

//
// Arguments    : double &W
//                double Wm
//                double Wh[20]
//                double &nW
// Return Type  : void
//
static void wupd_(double &W, double Wm, double Wh[20], double &nW)
{
  double run;
  //  [시험 12-07] X = 4.5 m 에서 선 각도(도)
  run = Wh[19] + 1.0;
  Wh[19]++;
  Wh[0] = Wh[1];
  Wh[1] = Wh[2];
  Wh[2] = Wh[3];
  Wh[3] = Wh[4];
  Wh[4] = Wm;
  if (run >= 5.0) {
    W = coder::c_mean(&Wh[0]);
    nW = std::fmax(nW, 5.0);
    Wh[17] = 1.0;
  }
  //  Wh(18) = 1: 이번 프레임에 W 갱신 (폭 초기화 카운터용)
}

//
// LANE_STD_CORE  차선 STD(상태 머신) — Simulink/C 코드 생성용 코어.
// lane_std_beta2 (선정 + LinConf + 실시간 MinRun) 를 고정 크기·문자열/Map/cell
// 없이 다시 쓴 것.
//
//    한 프레임이 들어올 때마다 한 번 호출(샘플 시간 = 프레임 간격). 상태는
//    persistent 로 유지. INPUT : frameIn    프레임 순번 (1×1)
//            nCand      이 프레임의 후보 차선 개수 (0~8)
//            candP      8×4  후보 다항식 [a0 a1 a2 a3] (Y = a0 + a1 X + a2 X² +
//            a3 X³, X 전방 · Y 좌측, m). nCand 행까지만 사용 candXr     8×2
//            후보 X 범위 [xmin xmax] candConf   8×1  후보 신뢰도 dtIn 프레임
//            간격(초). NaN 또는 ≤0 이면 1/FPS(0.2 s) speed      자차 속도(m/s).
//            NaN 이면 1.0 yaw        헤딩(도, 좌회전 +). 직전 호출과의 차이를
//            프레임 사이 회전량으로 씀. NaN 이면 변화 0
//    OUTPUT: valid      출력이 유효한가 (MinRun 때문에 처음 2번 호출 동안은
//    false)
//            frame      출력 프레임 순번 (입력보다 2프레임 앞선 프레임: 확정이
//            늦음) srcL/srcR  1 실제 검출(measured/fused) · 2 추정(predicted) ·
//            0 그 외(virtual·없음) tl/tr      왼쪽/오른쪽 차선 다항식 [a0 a1 a2
//            a3] (없으면 NaN) W          차로 폭 (m)
//    a0 변화 제한(11-25 추가): 후보에서 잡은 선의 a0 가 기존 선보다 A0Gate(20%)
//    넘게 바뀌면 오감지로 보고 기존 선 유지(출력 src 2), 최대 A0HoldMax 프레임
//    연속 예측 유지(11-25 변경): 후보가 하나도 없으면 이전 차선을 그대로 최대
//    10프레임(2 s) 유지 가상선(11-25 단순화): 한쪽 소실 시 반대쪽 선 모양
//    그대로 + a0 만 이전 차로 폭만큼 이동 가상선 조건(11-25): 가상선 a0 가 그쪽
//    마지막 실측 선(mL·mR)보다 10% 넘게 다르면 그 실측 선 유지, 처음 50프레임
//    제외 실측 선 변화 제한(11-25 변경): a0 가 직전 선과 1 m 이상 다르면 직전
//    선 유지(최대 5프레임 = 1 s), 1 s 넘게 계속되면 새 선 인정 a0 범위
//    검사(11-25): 실측 선 a0 가 왼쪽 0~4 m · 오른쪽 −4~0 m 밖이면 1 s 대기(이전
//    선 → 가상선 → 없음), 1 s 넘게 계속되면 인정 12-06 수정(라인 셀렉션 오류,
//    원본 ../00_백업_원본/m파일/lane_std_core.m):
//      수정 2: 직전 선이 가상선에서 이어진 것(실측 근거 없음)이면 신뢰도 ≥ 0.25
//      · 길이 ≥ 3 m 실측 후보는 a0 변화 제한(0.5 m) 없이 받음 (2502~2535 오른쪽
//      가짜 −1.3 m 고착) 수정 3: 신뢰도 < 0.15 또는 길이 < 2 m 후보는 버림
//      (짧고 약한 조각을 실측 H 로 받아 C0 가 튀던 것)
//    12-06 v2 (피드백 2, 수정1 위에 추가, 수정1 파일 ../00_백업/m파일_수정1):
//      두 선 모두 실측 아님(예측·가상) 상태는 최대 5프레임(1 s), 넘으면 차선
//      없음 방안 4: 실측 뒤 5프레임 안에 놓친 쪽은 가상선 대신 자기 선 예측
//      유지 · a0 유지 횟수 초기화 안 함 · 가상선 a0 이동 프레임당 0.1 m 방안 5:
//      차로 폭 = 양쪽 믿을 만한 실측의 최근 20개 중앙값 · 방안 6: 짝 선 폭이
//      학습 폭과 0.6 m 넘게 다르면 짝으로 안 씀 평행: 한쪽이 옛 선·유지 선(내부
//      src 4)이고 반대쪽이 실측이면 a0 만 남기고 기울기·곡률은 반대쪽 실측 선을
//      따름 (12-06, 77.6~79 s 피드백) 옛 선 제한: 가상선 대신 마지막 실측 선을
//      쓰는 규칙(vgate_)은 그 쪽 실측 뒤 1 s(OldMax 5프레임) 안일 때만, 단
//      가상선이 차 중심 1.2 m 안쪽이고 옛 선이 바깥이면 옛 선 (12-06) 방안
//      7(곡선·10 m)은 넣었다가 되돌림 (12-06, 사용자 지시) →
//      00_백업/수정2_방안7포함
//    제한(문서): 선정 방식은 nearest + AxisSingle + 가상선 prev 로 고정. 프레임
//    번호가 끊기면 대기 중이던 프레임(최대 2개)은 출력 없이 버리고 초기화.
//    12-07 변경 (바탕화면 시험판 lane_std_trial.m 을 그대로 옮김, 실차·GitHub
//    미반영):
//      (1) 후보 우선: A0Abs·RangeMax = 1e6 (a0 변화 제한·a0 범위 검사 사실상
//      끔) (2) 평행 규칙(src 4 가 반대쪽 모양 따름) 끔 (3) 차로 폭 W: 양쪽 실측
//      5프레임 이상 연속이면 최근 5프레임 평균 (4) 짝 조건: 간격
//      상한(WidthMax)·기억 폭 차이(WTol) 삭제, 하한 2.0 m 유지 (5) 가상선 =
//      반대편 선의 완전한 평행 이동 (a0 = 반대편 a0 ± W, a1~a3 = 반대편), VRate
//      끔 (6) 약한 후보: 신뢰도 < 0.25 (WeakConf) 또는 길이 < 2.5 m (WeakSpan)
//      버림 (7) 좌우 평행 검사: 둘 다 실측인데 X = 4.5 m 각도 차 > 15도
//      (ParAng) 면 더 달라진 쪽을 가상선으로 (8) 출력 제한: |a0| > 2.75 m
//      (OutMax) 선은 출력 안 함 (9) 가상선에서 이어진 선은 추정 유지(src 4)여도
//      가상선(점선)으로 둠 (10) 폭 초기화: W 가 100프레임(WReset, 20 s) 넘게
//      갱신되지 않으면 초기값 Wnom 으로 되돌림. Wnom 3.5 → 3.0 m (12-07, 시작
//      폭도 같음)
//    12-08 변경 (분석_20261208 보강안 2~5, 교수님 지시로 1번 '후보 2차 제한' 은
//    제외):
//      (11) 카메라 피치 2.4 → 0.6도 (lane_cand) · (12) WeakConf 0.25 → 0.2
//      (13) 추적 게이트: 직전 실측 자기 선 예측과 평균 0.3 m(TGate) 안이면 약한
//      후보(신뢰도 ≥ 0.12, 길이 ≥ 1.5 m)도 받음 (14) X = 3 m 각도 12도(MaxAng)
//      넘는 후보 버림(추적 선 포함) · 차 밑 |Y(3 m)| < 0.9 m(MinOff) 후보
//      버림(추적 선 제외)
//    12-08 v2 (적용영상 검토 4-4 의 1~3, v1 백업
//    ../00_백업/20261208_v1_보강2-5):
//      (15) 가상선 하한: |a0| < 0.9 m(VMin) 또는 반대편이면 반대편 실측 선과
//      대칭 위치로 (16) 각도 > 8도(AngSoft) 후보는 직전 자기 선과 각도 차 ≤
//      8도(AngDiff) 일 때만 · (17) 유지 선도 각도 12도 검사(HoldAng) — 16·17 은
//      시험 후 끔 (설정값으로 켬)
//    위의 11-25 · 12-06 설명 중 (1)~(9) 와 다른 값은 옛 문구. 상세:
//    ~/Desktop/state_node_셀렉션_로직_정리.txt 8절
//
// Arguments    : double frameIn
//                double nCand
//                const double candP[32]
//                const double candXr[16]
//                const double candConf[8]
//                double dtIn
//                double speed
//                double yaw
//                boolean_T *valid
//                double *frame
//                double *srcL
//                double *srcR
//                double tl[4]
//                double tr[4]
//                double *W
// Return Type  : void
//
void lane_std_core(double frameIn, double nCand, const double candP[32],
                   const double candXr[16], const double candConf[8],
                   double dtIn, double speed, double yaw, boolean_T *valid,
                   double *frame, double *srcL, double *srcR, double tl[4],
                   double tr[4], double *W)
{
  static const e_struct_T r1{
      0.0, // srcL
      0.0, // srcR
      {
          false,                // v
          {0.0, 0.0, 0.0, 0.0}, // p
          {0.0, 0.0},           // xr
          0.0,                  // conf
          0.0                   // id
      },                        // L
      {
          false,                // v
          {0.0, 0.0, 0.0, 0.0}, // p
          {0.0, 0.0},           // xr
          0.0,                  // conf
          0.0                   // id
      },                        // R
      3.0                       // W
  };
  static const struct_T r{
      false,                // v
      {0.0, 0.0, 0.0, 0.0}, // p
      {0.0, 0.0},           // xr
      0.0,                  // conf
      0.0                   // id
  };
  struct_T cands[8];
  struct_T pL;
  double Wk;
  double dpsi;
  double dt;
  double last;
  double vEgo;
  int nC;
  if (!isInitialized_lane_std_core) {
    lane_std_core_initialize();
  }
  *valid = false;
  *frame = rtNaN;
  *srcL = 0.0;
  *srcR = 0.0;
  tl[0] = rtNaN;
  tr[0] = rtNaN;
  tl[1] = rtNaN;
  tr[1] = rtNaN;
  tl[2] = rtNaN;
  tr[2] = rtNaN;
  tl[3] = rtNaN;
  tr[3] = rtNaN;
  *W = rtNaN;
  //  ---- 입력 정리 ----
  nC = 0;
  if (!std::isinf(nCand) && !std::isnan(nCand)) {
    nC = static_cast<int>(std::fmin(std::fmax(std::floor(nCand), 0.0), 8.0));
  }
  for (int i{0}; i < 8; i++) {
    cands[i] = r;
  }
  if (nC - 1 >= 0) {
    pL.v = true;
  }
  for (int i{0}; i < nC; i++) {
    pL.conf = candConf[i];
    pL.id = static_cast<double>(i) + 1.0;
    pL.p[0] = candP[i];
    pL.p[1] = candP[i + 8];
    pL.p[2] = candP[i + 16];
    pL.p[3] = candP[i + 24];
    pL.xr[0] = candXr[i];
    pL.xr[1] = candXr[i + 8];
    cands[i] = pL;
  }
  dt = 0.2;
  if (!std::isinf(dtIn) && !std::isnan(dtIn) && (dtIn > 0.0)) {
    dt = dtIn;
  }
  vEgo = 1.0;
  if (!std::isinf(speed) && !std::isnan(speed)) {
    vEgo = speed;
  }
  dpsi = 0.0;
  if (!std::isinf(yaw) && !std::isnan(yaw)) {
    if (!std::isinf(yawPrev) && !std::isnan(yawPrev)) {
      //  내부 src: 0 없음 1 measured 2 fused 3 virtual 4 predicted
      dpsi = (coder::b_mod((yaw - yawPrev) + 180.0) - 180.0) *
             3.141592653589793 / 180.0;
    }
    yawPrev = yaw;
  }
  //  ---- 프레임 번호가 끊기면 대기 프레임 버리고 초기화 ----
  last = rtMinusInf;
  if (lv.qn > 0.0) {
    last = lv.Q[static_cast<int>(lv.qn) - 1].frame;
  } else if (!std::isinf(lv.prevFr) && !std::isnan(lv.prevFr)) {
    last = lv.prevFr;
  }
  if (!std::isinf(last) && !std::isnan(last) &&
      (std::isnan(frameIn) || (frameIn - last != 1.0))) {
    lv.qn = 0.0;
    lv.hn = 0.0;
    Wk = lv.Sc.W;
    S0_(lv.Sc);
    lv.Sc.W = Wk;
  }
  //  ---- 대기열에 넣기 ----
  lv.qn++;
  for (int i{0}; i < 8; i++) {
    lv.Q[static_cast<int>(lv.qn) - 1].C[i] = cands[i];
  }
  lv.Q[static_cast<int>(lv.qn) - 1].nC = nC;
  lv.Q[static_cast<int>(lv.qn) - 1].frame = frameIn;
  lv.Q[static_cast<int>(lv.qn) - 1].dt = dt;
  lv.Q[static_cast<int>(lv.qn) - 1].v = vEgo;
  lv.Q[static_cast<int>(lv.qn) - 1].dpsi = dpsi;
  //  ---- 앞으로 MinRun-1 프레임을 볼 수 있으면 맨 앞 프레임 확정 ----
  if (lv.qn >= 1.0) {
    b_struct_T S1;
    e_struct_T R[3];
    double frames[3];
    double pf;
    int b_i;
    boolean_T realL[3];
    boolean_T realR[3];
    pf = lv.prevFr;
    R[0] = r1;
    realL[0] = false;
    realR[0] = false;
    frames[0] = 0.0;
    R[1] = r1;
    R[2] = r1;
    S1 = lv.Sc;
    b_i = static_cast<int>(lv.qn);
    for (int c_i{0}; c_i < b_i; c_i++) {
      double pR_p[4];
      double xr[2];
      int m0;
      boolean_T pR_v;
      //  확정 상태에서 대기열 가(假)계산
      //  ================================================================ 한
      //  프레임: 후보 → LinConf → (제외) → 선정
      for (int i{0}; i < 8; i++) {
        cands[i] = r;
      }
      m0 = 0;
      //  (12-06 수정 3) 짧거나(WeakSpan 미만) 신뢰도 낮은(WeakConf 미만) 후보는
      //  실측(H)으로 받지 않도록 버림
      pL = r;
      pR_v = false;
      pR_p[0] = 0.0;
      pR_p[1] = 0.0;
      pR_p[2] = 0.0;
      pR_p[3] = 0.0;
      xr[0] = 0.0;
      xr[1] = 0.0;
      //  (12-08) 추적 게이트: 직전 프레임 자기 선(HoldOwnN 프레임 안에 실측된
      //  것)을 자차 운동만큼 옮긴 예측
      if (lv.Sc.v && (!std::isinf(pf) && !std::isnan(pf)) &&
          (lv.Q[c_i].frame - pf == 1.0)) {
        last = lv.Q[c_i].v * lv.Q[c_i].dt;
        vEgo = lv.Q[c_i].dpsi;
        dt = vEgo / 2.0;
        dpsi = last * std::cos(dt);
        dt = last * std::sin(dt);
        if (lv.Sc.L.v && !lv.Sc.vL && (lv.Sc.kL < 5.0)) {
          pL.v = move_(lv.Sc.L.p, lv.Sc.L.xr, lv.Sc.L.conf, dpsi, dt, vEgo,
                       pL.p, pL.xr, pL.conf, pL.id);
        }
        if (lv.Sc.R.v && !lv.Sc.vR && (lv.Sc.kR < 5.0)) {
          pR_v = move_(lv.Sc.R.p, lv.Sc.R.xr, lv.Sc.R.conf, dpsi, dt, vEgo,
                       pR_p, xr, last, Wk);
        }
      }
      nC = static_cast<int>(lv.Q[c_i].nC);
      for (int q{0}; q < nC; q++) {
        boolean_T strong;
        boolean_T trk;
        last = lv.Q[c_i].C[q].xr[1] - lv.Q[c_i].C[q].xr[0];
        dt = lv.Q[c_i].C[q].conf;
        if ((dt >= 0.2) && (last >= 2.5)) {
          strong = true;
        } else {
          strong = false;
        }
        trk = false;
        //  (12-08) 약한 후보라도 신뢰도 ≥ TGConf · 길이 ≥ TGSpan 이고 예측 선과
        //  평균 TGate m 안이면 받음
        if ((dt >= 0.12) && (last >= 1.5)) {
          double b_X[12];
          double y[12];
          double d;
          double d1;
          double d2;
          double d3;
          double dL;
          last = std::fmax(lv.Q[c_i].C[q].xr[0], pL.xr[0]);
          dt = std::fmin(lv.Q[c_i].C[q].xr[1], pL.xr[1]);
          if (dt - last >= 1.5) {
            coder::b_linspace(last, dt, b_X);
            //  ================================================================
            //  곡선 도우미
            Wk = lv.Q[c_i].C[q].p[0];
            dt = lv.Q[c_i].C[q].p[1];
            vEgo = lv.Q[c_i].C[q].p[2];
            dpsi = lv.Q[c_i].C[q].p[3];
            d = pL.p[0];
            d1 = pL.p[1];
            d2 = pL.p[2];
            d3 = pL.p[3];
            for (int i{0}; i < 12; i++) {
              last = b_X[i];
              last = (Wk + last * (dt + last * (vEgo + last * dpsi))) -
                     (d + last * (d1 + last * (d2 + last * d3)));
              b_X[i] = last;
              y[i] = std::abs(last);
            }
            dL = coder::mean(y);
          } else {
            dL = rtNaN;
          }
          last = std::fmax(lv.Q[c_i].C[q].xr[0], xr[0]);
          dt = std::fmin(lv.Q[c_i].C[q].xr[1], xr[1]);
          if (dt - last >= 1.5) {
            coder::b_linspace(last, dt, b_X);
            //  ================================================================
            //  곡선 도우미
            Wk = lv.Q[c_i].C[q].p[0];
            dt = lv.Q[c_i].C[q].p[1];
            vEgo = lv.Q[c_i].C[q].p[2];
            dpsi = lv.Q[c_i].C[q].p[3];
            d = pR_p[0];
            d1 = pR_p[1];
            d2 = pR_p[2];
            d3 = pR_p[3];
            for (int i{0}; i < 12; i++) {
              last = b_X[i];
              last = (Wk + last * (dt + last * (vEgo + last * dpsi))) -
                     (d + last * (d1 + last * (d2 + last * d3)));
              b_X[i] = last;
              y[i] = std::abs(last);
            }
            last = coder::mean(y);
          } else {
            last = rtNaN;
          }
          if ((pL.v && !std::isnan(dL) && (dL < 0.3)) ||
              (pR_v && !std::isnan(last) && (last < 0.3))) {
            trk = true;
          }
        }
        //  ================================================================
        //  곡선 도우미
        last = lv.Q[c_i].C[q].p[1];
        dt = lv.Q[c_i].C[q].p[2];
        Wk = lv.Q[c_i].C[q].p[3];
        if (std::abs(57.29577951308232 *
                     std::atan((last + 6.0 * dt) + 27.0 * Wk)) > 12.0) {
          strong = false;
          trk = false;
        }
        //  (12-08) X = 3 m 에서 진행 방향과 MaxAng 도 넘게 꺾인 후보는 버림
        //  (추적 선 포함: 마름모·가로선·회전 중 오검출)
        if (!trk && (std::abs(lv.Q[c_i].C[q].p[0] +
                              3.0 * (last + 3.0 * (dt + 3.0 * Wk))) < 0.9)) {
          strong = false;
        }
        //  (12-08) 차 밑(X = 3 m 에서 |Y| < MinOff) 후보는 버림 (추적 선은
        //  예외)
        if (strong || trk) {
          m0++;
          cands[m0 - 1] = lv.Q[c_i].C[q];
        }
      }
      for (int i{0}; i < m0; i++) {
        //  LinConf: 신뢰도 낮은 후보는 곡률을 버리고 직선으로 다시 피팅
        if ((cands[i].conf < 0.35) && ((std::abs(cands[i].p[2]) > 0.0) ||
                                       (std::abs(cands[i].p[3]) > 0.0))) {
          double X[20];
          double b_cands[20];
          coder::c_linspace(cands[i].xr[0], cands[i].xr[1], X);
          //  ================================================================
          //  곡선 도우미
          last = cands[i].p[0];
          Wk = cands[i].p[1];
          dt = cands[i].p[2];
          vEgo = cands[i].p[3];
          for (int q{0}; q < 20; q++) {
            dpsi = X[q];
            b_cands[q] = last + dpsi * (Wk + dpsi * (dt + dpsi * vEgo));
          }
          coder::polyfit(X, b_cands, xr);
          cands[i].p[0] = xr[1];
          cands[i].p[1] = xr[0];
          cands[i].p[2] = 0.0;
          cands[i].p[3] = 0.0;
        }
      }
      select_(cands, static_cast<double>(m0), lv.Q[c_i].frame, lv.Sc, pf,
              lv.Q[c_i].dt, lv.Q[c_i].v, lv.Q[c_i].dpsi, R[c_i]);
      pf = lv.Q[c_i].frame;
      frames[c_i] = pf;
      if (c_i == 0) {
        S1 = lv.Sc;
      }
      if ((R[c_i].srcL == 1.0) || (R[c_i].srcL == 2.0)) {
        realL[c_i] = true;
      } else {
        realL[c_i] = false;
      }
      if ((R[c_i].srcR == 1.0) || (R[c_i].srcR == 2.0)) {
        realR[c_i] = true;
      } else {
        realR[c_i] = false;
      }
    }
    //  ================================================================ 실시간
    //  MinRun (live_MinRun_ 와 같음)
    lv.Sc = S1;
    lv.prevFr = frames[0];
    if (lv.hn < 8.0) {
      lv.hn++;
    } else {
      for (int i{0}; i < 7; i++) {
        lv.hf[i] = lv.hf[i + 1];
      }
      for (int i{0}; i < 2; i++) {
        for (int q{0}; q < 7; q++) {
          nC = q + (i << 3);
          lv.hr[nC] = lv.hr[nC + 1];
        }
      }
    }
    lv.hf[static_cast<int>(lv.hn) - 1] = frames[0];
    lv.hr[static_cast<int>(lv.hn) - 1] = realL[0];
    lv.hr[static_cast<int>(lv.hn) + 7] = realR[0];
    nC = static_cast<int>(lv.qn - 1.0);
    for (int i{0}; i < nC; i++) {
      lv.Q[i] = lv.Q[i + 1];
    }
    lv.qn--;
    //  ---- 출력 ----
    *valid = true;
    *frame = frames[0];
    if ((R[0].srcL == 1.0) || (R[0].srcL == 2.0)) {
      *srcL = 1.0;
    } else if (R[0].srcL == 4.0) {
      *srcL = 2.0;
    }
    if ((R[0].srcR == 1.0) || (R[0].srcR == 2.0)) {
      *srcR = 1.0;
    } else if (R[0].srcR == 4.0) {
      *srcR = 2.0;
    }
    *W = R[0].W;
    if (R[0].L.v) {
      tl[0] = R[0].L.p[0];
      tl[1] = R[0].L.p[1];
      tl[2] = R[0].L.p[2];
      tl[3] = R[0].L.p[3];
    }
    if (R[0].R.v) {
      tr[0] = R[0].R.p[0];
      tr[1] = R[0].R.p[1];
      tr[2] = R[0].R.p[2];
      tr[3] = R[0].R.p[3];
    }
    if (std::abs(tl[0]) > 2.75) {
      tl[0] = rtNaN;
      tl[1] = rtNaN;
      tl[2] = rtNaN;
      tl[3] = rtNaN;
      *srcL = 0.0;
    }
    //  [시험 12-07] 출력 제한: |a0| > OutMax(2.75 m) 선은 출력 안 함 (내부 추적
    //  상태는 그대로)
    if (std::abs(tr[0]) > 2.75) {
      tr[0] = rtNaN;
      tr[1] = rtNaN;
      tr[2] = rtNaN;
      tr[3] = rtNaN;
      *srcR = 0.0;
    }
  }
}

//
// Arguments    : void
// Return Type  : void
//
void lane_std_core_init()
{
  static const c_struct_T r{
      {{
           false,                // v
           {0.0, 0.0, 0.0, 0.0}, // p
           {0.0, 0.0},           // xr
           0.0,                  // conf
           0.0                   // id
       },
       {
           false,                // v
           {0.0, 0.0, 0.0, 0.0}, // p
           {0.0, 0.0},           // xr
           0.0,                  // conf
           0.0                   // id
       },
       {
           false,                // v
           {0.0, 0.0, 0.0, 0.0}, // p
           {0.0, 0.0},           // xr
           0.0,                  // conf
           0.0                   // id
       },
       {
           false,                // v
           {0.0, 0.0, 0.0, 0.0}, // p
           {0.0, 0.0},           // xr
           0.0,                  // conf
           0.0                   // id
       },
       {
           false,                // v
           {0.0, 0.0, 0.0, 0.0}, // p
           {0.0, 0.0},           // xr
           0.0,                  // conf
           0.0                   // id
       },
       {
           false,                // v
           {0.0, 0.0, 0.0, 0.0}, // p
           {0.0, 0.0},           // xr
           0.0,                  // conf
           0.0                   // id
       },
       {
           false,                // v
           {0.0, 0.0, 0.0, 0.0}, // p
           {0.0, 0.0},           // xr
           0.0,                  // conf
           0.0                   // id
       },
       {
           false,                // v
           {0.0, 0.0, 0.0, 0.0}, // p
           {0.0, 0.0},           // xr
           0.0,                  // conf
           0.0                   // id
       }},                       // C
      0.0,                       // nC
      0.0,                       // frame
      0.2,                       // dt
      1.0,                       // v
      0.0                        // dpsi
  };
  S0_(lv.Sc);
  lv.prevFr = rtMinusInf;
  lv.qn = 0.0;
  lv.Q[0] = r;
  lv.Q[1] = r;
  lv.Q[2] = r;
  lv.hn = 0.0;
  std::memset(&lv.hf[0], 0, 8U * sizeof(double));
  for (int i{0}; i < 16; i++) {
    lv.hr[i] = false;
  }
  yawPrev = rtNaN;
}

//
// File trailer for lane_std_core.cpp
//
// [EOF]
//
