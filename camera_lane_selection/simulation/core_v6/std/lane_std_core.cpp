//
// Academic License - for use in teaching, academic research, and meeting
// course requirements at degree granting institutions only.  Not for
// government, commercial, or other organizational use.
// File: lane_std_core.cpp
//
// MATLAB Coder version            : 26.1
// C/C++ source code generated on  : 2026-11-26 20:36:32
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
  struct_T C[8];
  double nC;
  double frame;
  double dt;
  double v;
  double dpsi;
};

struct c_struct_T {
  boolean_T v;
  struct_T L;
  struct_T R;
  double W;
  double coast;
  double conf;
  boolean_T vL;
  boolean_T vR;
  double gL;
  double gR;
  struct_T mL;
  struct_T mR;
  double nF;
  double cL;
  double cR;
};

struct d_struct_T {
  c_struct_T Sc;
  double prevFr;
  double qn;
  b_struct_T Q[3];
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
static void S0_(c_struct_T &S);

static double a0gate_(struct_T &F, double &src, boolean_T P_v,
                      const double P_p[4], const double P_xr[2], double P_conf,
                      double n0);

static void frame_(const struct_T cands[8], double nC, double f, c_struct_T &S,
                   double prevFr, double dt, double vEgo, double dpsi,
                   e_struct_T &res);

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


// ==== 시뮬레이터 시험 (2026-12-03): 차선 번호 바뀜 검사 ====
// 고른 선이 직전 프레임 L1·R1 중 어느 선과 같은 선인지, 후보가 보이는 X 범위에서 평균 거리로 판단 (곡선·외삽 영향 적음).
// 고치는 조건 (셋 다): ① 반대쪽 직전 선에 더 가까움 ② 그 거리 ≤ IdGate(0.6 m, fuse_ 와 같은 기준) ③ C0 부호가 고친 쪽과 맞음
//   L 로 고른 선이 직전 R 과 같은 선 → R 로 (같이 고른 R 쪽 선은 직전 R 에 더 먼 쪽이면 버림 = 바깥 선·연석)
//   R 로 고른 선이 직전 L 과 같은 선 → L 로.  비게 된 쪽은 기존 가상선·유지 로직이 채움
static int g_idcheck = 1;
static int g_idfix = 0;
static double g_idfixN = 0.0;
static double iddist_(const struct_T &c, const struct_T &q)
{
  double m = 0.0;
  for (int k = 0; k < 10; k++) {
    double x = c.xr[0] + (c.xr[1] - c.xr[0]) * k / 9.0;
    m += std::abs((c.p[0] + x * (c.p[1] + x * (c.p[2] + x * c.p[3]))) - (q.p[0] + x * (q.p[1] + x * (q.p[2] + x * q.p[3]))));
  }
  return m / 10.0;
}
static void idcheck_(const struct_T C[8], const c_struct_T &S, double &aL, double &aR)
{
  const double IdGate = 0.6;
  if (!(S.v && S.L.v && S.R.v)) return;
  if (!(S.L.p[0] - S.R.p[0] >= 2.0)) return;            // 직전 차로가 정상(폭 2 m 이상)일 때만
  int fix = 0;
  if (aL > 0.0) {
    const struct_T &c = C[static_cast<int>(aL) - 1];
    double dL = iddist_(c, S.L), dR = iddist_(c, S.R);
    if ((dR < dL) && (dR <= IdGate) && (c.p[0] < 0.0)) {     // 실제로는 오른쪽 선
      if (!((aR > 0.0) && (iddist_(C[static_cast<int>(aR) - 1], S.R) < dR))) aR = aL;
      aL = 0.0; fix = 1;
    }
  }
  if (!fix && (aR > 0.0)) {
    const struct_T &c = C[static_cast<int>(aR) - 1];
    double dL = iddist_(c, S.L), dR = iddist_(c, S.R);
    if ((dL < dR) && (dL <= IdGate) && (c.p[0] > 0.0)) {     // 실제로는 왼쪽 선
      if (!((aL > 0.0) && (iddist_(C[static_cast<int>(aL) - 1], S.L) < dL))) aL = aR;
      aR = 0.0; fix = 2;
    }
  }
  if (fix) { g_idfix = fix; g_idfixN++; }
}
extern "C" __attribute__((visibility("default"))) void std_set_idcheck(int on) { g_idcheck = on; }
extern "C" __attribute__((visibility("default"))) int std_get_idfix() { return g_idfix; }
extern "C" __attribute__((visibility("default"))) double std_get_idfixN() { return g_idfixN; }

// Function Definitions
//
// Arguments    : c_struct_T &S
// Return Type  : void
//
static void S0_(c_struct_T &S)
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
  S.W = 3.5;
  S.coast = 0.0;
  S.conf = 0.0;
  S.vL = false;
  S.vR = false;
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
// Return Type  : double
//
static double a0gate_(struct_T &F, double &src, boolean_T P_v,
                      const double P_p[4], const double P_xr[2], double P_conf,
                      double n0)
{
  double n;
  n = 0.0;
  if (P_v && (std::abs(F.p[0] - P_p[0]) >= 0.5) && (n0 < 10.0)) {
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
// Arguments    : const struct_T cands[8]
//                double nC
//                double f
//                c_struct_T &S
//                double prevFr
//                double dt
//                double vEgo
//                double dpsi
//                e_struct_T &res
// Return Type  : void
//
static void frame_(const struct_T cands[8], double nC, double f, c_struct_T &S,
                   double prevFr, double dt, double vEgo, double dpsi,
                   e_struct_T &res)
{
  struct_T Cl[8];
  struct_T b_expl_temp;
  struct_T expl_temp;
  struct_T gR;
  struct_T pC;
  double b_X[12];
  double b_c[4];
  double c[2];
  double W;
  double Wk;
  double coast;
  double d;
  double d1;
  double d2;
  double dx;
  double dy;
  double fr;
  double g0L;
  double g0R;
  double gL0;
  double gR0;
  double iL;
  double iR;
  double nF;
  double pL_conf;
  double pR_conf;
  double srcL;
  double srcR;
  int i;
  boolean_T havePred;
  boolean_T pL_v;
  boolean_T pR_v;
  boolean_T vOn;
  //  ================================================================ 한
  //  프레임: 후보 → LinConf → (제외) → 선정
  std::copy(&cands[0], &cands[8], &Cl[0]);
  i = static_cast<int>(nC);
  for (int q{0}; q < i; q++) {
    //  LinConf: 신뢰도 낮은 후보는 곡률을 버리고 직선으로 다시 피팅
    if ((Cl[q].conf < 0.35) &&
        ((std::abs(Cl[q].p[2]) > 0.0) || (std::abs(Cl[q].p[3]) > 0.0))) {
      double X[20];
      double b_Cl[20];
      coder::linspace(Cl[q].xr[0], Cl[q].xr[1], X);
      //  ================================================================ 곡선
      //  도우미
      Wk = Cl[q].p[0];
      dy = Cl[q].p[1];
      dx = Cl[q].p[2];
      g0L = Cl[q].p[3];
      for (int i1{0}; i1 < 20; i1++) {
        fr = X[i1];
        b_Cl[i1] = Wk + fr * (dy + fr * (dx + fr * g0L));
      }
      coder::polyfit(X, b_Cl, c);
      Cl[q].p[0] = c[1];
      Cl[q].p[1] = c[0];
      Cl[q].p[2] = 0.0;
      Cl[q].p[3] = 0.0;
    }
  }
  //  ================================================================ 한 프레임
  //  선정 (select_ 와 같음: nearest · AxisSingle · virtual 'prev')
  if (std::isnan(f) || (f - prevFr != 1.0)) {
    Wk = S.W;
    S0_(S);
    S.W = Wk;
  }
  //  번호가 끊겨도 마지막 차로 폭은 기억 (11-26)
  Wk = vEgo * dt;
  dy = dpsi / 2.0;
  dx = Wk * std::cos(dy);
  dy = Wk * std::sin(dy);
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
  pC.v = false;
  pC.p[0] = 0.0;
  pC.p[1] = 0.0;
  pC.p[2] = 0.0;
  pC.p[3] = 0.0;
  havePred = false;
  if (S.v) {
    pL_v = move_(S.L.p, S.L.xr, S.L.conf, dx, dy, dpsi, expl_temp.p,
                 expl_temp.xr, pL_conf, Wk);
    pR_v = move_(S.R.p, S.R.xr, S.R.conf, dx, dy, dpsi, b_expl_temp.p,
                 b_expl_temp.xr, pR_conf, Wk);
    if (pL_v && pR_v) {
      boolean_T guard1;
      Wk = std::fmax(expl_temp.xr[0], b_expl_temp.xr[0]);
      dy = std::fmin(expl_temp.xr[1], b_expl_temp.xr[1]);
      havePred = (dy - Wk >= 1.5);
      std::memset(&b_X[0], 0, 12U * sizeof(double));
      if (havePred) {
        coder::c_linspace(Wk, dy, b_X);
      }
      Wk = b_X[0];
      dy = b_X[11];
      guard1 = false;
      if (!havePred) {
        //  겹치는 구간이 짧으면 더 긴 선의 범위를 씀
        if (expl_temp.xr[1] - expl_temp.xr[0] >=
            b_expl_temp.xr[1] - b_expl_temp.xr[0]) {
          c[0] = expl_temp.xr[0];
          c[1] = expl_temp.xr[1];
        } else {
          c[0] = b_expl_temp.xr[0];
          c[1] = b_expl_temp.xr[1];
        }
        if (!(c[1] - c[0] < 1.5)) {
          Wk = c[0];
          dy = c[1];
          guard1 = true;
        }
      } else {
        guard1 = true;
      }
      if (guard1) {
        double c_X[30];
        double c_expl_temp[30];
        coder::b_linspace(Wk, dy, c_X);
        pC.v = true;
        //  ================================================================
        //  곡선 도우미
        Wk = expl_temp.p[0];
        fr = expl_temp.p[1];
        dy = expl_temp.p[2];
        dx = expl_temp.p[3];
        g0L = b_expl_temp.p[0];
        g0R = b_expl_temp.p[1];
        d = b_expl_temp.p[2];
        d1 = b_expl_temp.p[3];
        for (int q{0}; q < 30; q++) {
          d2 = c_X[q];
          c_expl_temp[q] = ((Wk + d2 * (fr + d2 * (dy + d2 * dx))) +
                            (g0L + d2 * (g0R + d2 * (d + d2 * d1)))) /
                           2.0;
        }
        coder::b_polyfit(c_X, c_expl_temp, b_c);
        pC.p[0] = b_c[3];
        pC.p[1] = b_c[2];
        pC.p[2] = b_c[1];
        pC.p[3] = b_c[0];
      }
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
  b_c[0] = 0.0;
  b_c[1] = 0.0;
  b_c[2] = 0.0;
  b_c[3] = 0.0;
  if (havePred) {
    b_c[0] = pC.p[0];
    b_c[1] = pC.p[1];
    b_c[2] = pC.p[2];
    b_c[3] = pC.p[3];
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
  dx = 0.0;
  coast = 0.0;
  g0L = 0.0;
  g0R = 0.0;
  if (S.v) {
    g0L = S.gL;
    g0R = S.gR;
  }
  gL0 = 0.0;
  gR0 = 0.0;
  //  a0 변화 제한으로 기존 선을 유지한 연속 프레임 수
  nF = S.nF + 1.0;
  vOn = (S.nF + 1.0 > 50.0);
  //  가상선 조건: 처음 GateWarm 프레임은 검사 안 함
  //  ==== 시뮬레이터 시험 (2026-12-03): 선정 결과를 먼저 (aL, aR) 로 모은 뒤 차선 번호 바뀜 검사 ====
  {
    double aL = 0.0, aR = 0.0, jA = 0.0, sideA = 0.0;
    boolean_T fromNear = false;
    iR = pick_nearest_(Cl, nC, b_c, havePred, iL);       // 반환 = 왼쪽 번호, iL = 오른쪽 번호 (생성 코드 이름 그대로)
    if (iR > 0.0) {
      aL = iR; aR = iL; fromNear = true;
    } else {
      double kA = pick_axis_(Cl, nC, jA, sideA);
      if (jA > 0.0) {
        if (sideA > 0.0) { aL = kA; aR = jA; } else { aL = jA; aR = kA; }
      } else if (kA > 0.0) {
        if (sideA > 0.0) { aL = kA; } else { aR = kA; }
      }
    }
    g_idfix = 0;
    if (g_idcheck) {
      idcheck_(Cl, S, aL, aR);
    }
    if ((aL > 0.0) && (aR > 0.0)) {
      res.L = Cl[static_cast<int>(aL) - 1];
      Wk = fuse_(res.L, pC.v, pC.p, pC.xr);
      res.R = Cl[static_cast<int>(aR) - 1];
      fr = fuse_(res.R, gR.v, gR.p, gR.xr);
      srcL = Wk + 1.0;
      gL0 = a0gate_(res.L, srcL, pL_v, expl_temp.p, expl_temp.xr, pL_conf, g0L);
      srcR = fr + 1.0;
      gR0 = a0gate_(res.R, srcR, pR_v, b_expl_temp.p, b_expl_temp.xr, pR_conf, g0R);
      Wk = std::fmax(res.L.xr[0], res.R.xr[0]);
      dy = std::fmin(res.L.xr[1], res.R.xr[1]);
      if (dy - Wk >= 1.5) {
        coder::c_linspace(Wk, dy, b_X);
        if (((srcL == 1.0) || (srcL == 2.0)) && ((srcR == 1.0) || (srcR == 2.0))) {
          for (int q{0}; q < 12; q++) {
            fr = b_X[q];
            b_X[q] = (res.L.p[0] + fr * (res.L.p[1] + fr * (res.L.p[2] + fr * res.L.p[3]))) -
                     (res.R.p[0] + fr * (res.R.p[1] + fr * (res.R.p[2] + fr * res.R.p[3])));
          }
          Wk = coder::b_mean(b_X);
          if (fromNear || ((Wk >= 2.5) && (Wk <= 5.0))) {   // 원래: nearest 쌍은 제한 없음 · 축 기준 쌍은 2.5~5 m
            if (!S.v) { W = Wk; } else { W = 0.8 * S.W + 0.2 * Wk; }
          }
        }
      }
      dx = (Cl[static_cast<int>(aL) - 1].conf + Cl[static_cast<int>(aR) - 1].conf) / 2.0;
    } else if (aL > 0.0) {
      res.L = Cl[static_cast<int>(aL) - 1];
      Wk = fuse_(res.L, pC.v, pC.p, pC.xr);
      srcL = Wk + 1.0;
      gL0 = a0gate_(res.L, srcL, pL_v, expl_temp.p, expl_temp.xr, pL_conf, g0L);
      res.R = res.L;
      res.R.p[0] = res.L.p[0] - S.W;
      res.R.id = 0.0;
      srcR = 3.0;
      if (vOn && S.mR.v && (std::abs(res.R.p[0] - S.mR.p[0]) > 0.1 * std::abs(S.mR.p[0]))) {
        res.R = S.mR;
        srcR = 4.0;
      }
      dx = Cl[static_cast<int>(aL) - 1].conf;
    } else if (aR > 0.0) {
      res.R = Cl[static_cast<int>(aR) - 1];
      Wk = fuse_(res.R, gR.v, gR.p, gR.xr);
      srcR = Wk + 1.0;
      gR0 = a0gate_(res.R, srcR, pR_v, b_expl_temp.p, b_expl_temp.xr, pR_conf, g0R);
      res.L = res.R;
      res.L.p[0] = res.R.p[0] + S.W;
      res.L.id = 0.0;
      srcL = 3.0;
      if (vOn && S.mL.v && (std::abs(res.L.p[0] - S.mL.p[0]) > 0.1 * std::abs(S.mL.p[0]))) {
        res.L = S.mL;
        srcL = 4.0;
      }
      dx = Cl[static_cast<int>(aR) - 1].conf;
    } else if (havePred && (S.coast < 25.0)) {
      res.L = S.L;
      res.R = S.R;
      srcL = 4.0;
      srcR = 4.0;
      coast = S.coast + 1.0;
      dx = S.conf * 0.7;
    }
  }
  //  출력이 없어 상태가 비워져도 범위 밖 연속 수는 이어감
  expl_temp.id = 0.0;
  expl_temp.conf = pL_conf;
  expl_temp.v = pL_v;
  b_expl_temp.id = 0.0;
  b_expl_temp.conf = pR_conf;
  b_expl_temp.v = pR_v;
  g0L = range_(res.L, res.R, srcL, srcR, expl_temp, b_expl_temp, S.cL, S.cR,
               S.W, Wk);
  //  a0 범위 검사(11-25)
  pC = S.mL;
  gR = S.mR;
  if ((srcL == 1.0) || (srcL == 2.0)) {
    pC = res.L;
  }
  if ((srcR == 1.0) || (srcR == 2.0)) {
    gR = res.R;
  }
  //  마지막 실측 선 기억 (가상선·예측·유지 선은 제외, 차선이 끊겨도 남음)
  if (!res.L.v) {
    S0_(S);
    S.W = W;
    S.mL = pC;
    S.mR = gR;
    S.nF = nF;
    S.cL = g0L;
    S.cR = Wk;
  } else {
    S.v = true;
    S.L = res.L;
    S.R = res.R;
    S.W = W;
    S.coast = coast;
    S.conf = dx;
    S.vL = (srcL == 3.0);
    S.vR = (srcR == 3.0);
    S.gL = gL0;
    S.gR = gR0;
    S.mL = pC;
    S.mR = gR;
    S.nF++;
    S.cL = g0L;
    S.cR = Wk;
  }
  res.srcL = srcL;
  res.srcR = srcR;
  res.W = W;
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
      coder::c_linspace(std::fmax(M.xr[0], P_xr[0]),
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
      d = coder::b_mean(y);
    } else {
      d = rtNaN;
    }
    if (!std::isnan(d) && !(d > 0.6)) {
      double a[30];
      double b_X[30];
      d = std::fmin(0.95, std::fmax(0.3, 0.7 * (M.conf + 0.5)));
      coder::b_linspace(M.xr[0], M.xr[1], b_X);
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
  coder::b_linspace(l0_xr[0], l0_xr[1], X);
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
          if ((d >= 2.0) && (d <= 5.0) && (d < bd)) {
            bd = d;
            b = static_cast<unsigned int>(i) + 1U;
          }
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
    unsigned int a;
    int b_i;
    for (int i{0}; i < 8; i++) {
      rel[i] = rtNaN;
    }
    b_i = static_cast<int>(n);
    a = 0U;
    best = rtInf;
    for (int i{0}; i < b_i; i++) {
      double X[10];
      double d2;
      double d3;
      double d4;
      double d5;
      coder::d_linspace(C[i].xr[0], C[i].xr[1], X);
      //  ================================================================ 곡선
      //  도우미
      d = C[i].p[0];
      b_d = C[i].p[1];
      d1 = C[i].p[2];
      bd = C[i].p[3];
      d2 = path_p[0];
      d3 = path_p[1];
      d4 = path_p[2];
      d5 = path_p[3];
      for (int i1{0}; i1 < 10; i1++) {
        double d6;
        d6 = X[i1];
        d6 = (d + d6 * (b_d + d6 * (d1 + d6 * bd))) -
             (d2 + d6 * (d3 + d6 * (d4 + d6 * d5)));
        X[i1] = d6;
      }
      d = coder::mean(X);
      rel[i] = d;
      if (havePred && !(std::abs(d) <= 5.0)) {
        d = rtNaN;
        rel[i] = rtNaN;
      }
      if (!std::isnan(d)) {
        d = std::abs(d);
        if ((d <= 5.0) && (d < best)) {
          best = d;
          a = static_cast<unsigned int>(i) + 1U;
        }
      }
    }
    if (a != 0U) {
      unsigned int b;
      b = 0U;
      bd = rtInf;
      for (int i{0}; i < b_i; i++) {
        d = rel[i];
        if (!std::isnan(d)) {
          d1 = rel[static_cast<int>(a) - 1];
          if (std::isnan(d)) {
            d = rtNaN;
          } else if (d < 0.0) {
            d = -1.0;
          } else {
            d = (d > 0.0);
          }
          if (std::isnan(d1)) {
            b_d = rtNaN;
          } else if (d1 < 0.0) {
            b_d = -1.0;
          } else {
            b_d = (d1 > 0.0);
          }
          if (d == -b_d) {
            d = std::abs(rel[i] - d1);
            if ((d >= 2.0) && (d <= 5.0) && (d < bd)) {
              bd = d;
              b = static_cast<unsigned int>(i) + 1U;
            }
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
  if (((sL == 1.0) || (sL == 2.0)) && (!(FL.p[0] > 0.0) || !(FL.p[0] < 3.0))) {
    wR = true;
  } else {
    wR = false;
  }
  //    RangeHold 프레임 동안 대기: 이전 선 유지 → 없으면 반대쪽 정상 실측에서
  //    가상선 → 그것도 없으면 출력 없음.
  if (((sR == 1.0) || (sR == 2.0)) && (!(FR.p[0] < 0.0) || !(FR.p[0] > -3.0))) {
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
//    선 → 가상선 → 없음), 1 s 넘게 계속되면 인정 제한(문서): 선정 방식은
//    nearest + AxisSingle + 가상선 prev 로 고정. 프레임 번호가 끊기면 대기
//    중이던 프레임(최대 2개)은 출력 없이 버리고 초기화.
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
      3.5                       // W
  };
  static const struct_T r{
      false,                // v
      {0.0, 0.0, 0.0, 0.0}, // p
      {0.0, 0.0},           // xr
      0.0,                  // conf
      0.0                   // id
  };
  struct_T cands[8];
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
  for (int i{0}; i < nC; i++) {
    cands[i].v = true;
    cands[i].p[0] = candP[i];
    cands[i].p[1] = candP[i + 8];
    cands[i].p[2] = candP[i + 16];
    cands[i].p[3] = candP[i + 24];
    cands[i].xr[0] = candXr[i];
    cands[i].xr[1] = candXr[i + 8];
    cands[i].conf = candConf[i];
    cands[i].id = static_cast<double>(i) + 1.0;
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
    last = lv.Sc.W;
    S0_(lv.Sc);
    lv.Sc.W = last;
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
    c_struct_T S1;
    e_struct_T R[3];
    double frames[3];
    boolean_T realL[3];
    boolean_T realR[3];
    last = lv.prevFr;
    R[0] = r1;
    realL[0] = false;
    realR[0] = false;
    frames[0] = 0.0;
    R[1] = r1;
    R[2] = r1;
    S1 = lv.Sc;
    nC = static_cast<int>(lv.qn);
    for (int i{0}; i < nC; i++) {
      //  확정 상태에서 대기열 가(假)계산
      frame_(lv.Q[i].C, lv.Q[i].nC, lv.Q[i].frame, lv.Sc, last, lv.Q[i].dt,
             lv.Q[i].v, lv.Q[i].dpsi, R[i]);
      last = lv.Q[i].frame;
      frames[i] = last;
      if (i == 0) {
        S1 = lv.Sc;
      }
      if ((R[i].srcL == 1.0) || (R[i].srcL == 2.0)) {
        realL[i] = true;
      } else {
        realL[i] = false;
      }
      if ((R[i].srcR == 1.0) || (R[i].srcR == 2.0)) {
        realR[i] = true;
      } else {
        realR[i] = false;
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
        for (int b_i{0}; b_i < 7; b_i++) {
          nC = b_i + (i << 3);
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
  }
}

//
// Arguments    : void
// Return Type  : void
//
void lane_std_core_init()
{
  static const b_struct_T r{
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
