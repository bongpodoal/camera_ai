//
// Academic License - for use in teaching, academic research, and meeting
// course requirements at degree granting institutions only.  Not for
// government, commercial, or other organizational use.
// File: lane_filter_step_cg.cpp
//
// MATLAB Coder version            : 26.1
// C/C++ source code generated on  : 26-Nov-2026 22:59:22
//

// Include Files
#include "lane_filter_step_cg.h"
#include "allOrAny.h"
#include "lane_post_entry_internal_types.h"
#include "median.h"
#include "rt_nonfinite.h"
#include <algorithm>
#include <cmath>

// Function Declarations
static double blend_cg(double xp, double prevSt, double v, double dt,
                       double cur, double ty, double &a);

// Function Definitions
//
// 가중 평균: x = a*(과거 + v*dt) + (1-a)*현재.  prevSt: 1 H, 2 L, 3 V_H, 4 V_L,
// 0 lost/처음
//
// Arguments    : double xp
//                double prevSt
//                double v
//                double dt
//                double cur
//                double ty
//                double &a
// Return Type  : double
//
static double blend_cg(double xp, double prevSt, double v, double dt,
                       double cur, double ty, double &a)
{
  double x;
  a = rtNaN;
  if (prevSt == 0.0) {
    //  lost 뒤 / 처음: H, V_H 만 받아들임
    x = rtNaN;
    if ((ty == 1.0) || (ty == 3.0)) {
      x = cur;
    }
  } else {
    x = xp + v * dt;
    if ((ty == 1.0) || (ty == 3.0)) {
      if ((prevSt == 1.0) || (prevSt == 3.0)) {
        a = 0.4;
      } else {
        a = 0.3;
      }
    } else if ((ty == 2.0) || (ty == 4.0)) {
      a = 0.6;
    } else {
      a = 1.0;
    }
    if (!(a == 1.0)) {
      x = a * x + (1.0 - a) * cur;
    }
  }
  return x;
}

//
// LANE_FILTER_STEP_CG  MATLAB Coder 진입점 함수. 프레임 하나의 T7 결과를 받아
// 최종 C0~C3 후처리(lane_filter 'step' + c0_filter_w 'step')를 수행한다.
//    기존 lane_filter.m / c0_filter_w.m 을 수정하지 않고, 같은 규칙을 Coder 가
//    지원하는 문법(숫자 코드·고정 크기 배열·구조체 상태)으로 옮겼다.
//    표(table)·문자열·inputParser·파일 입출력은 쓰지 않는다. 길이 기반
//    MinLen(짧은 H 제외)은 프레임 단위에서 지원되지 않으므로 포함하지 않는다.
//
//  입력
//    S   : lane_filter_init_cg() 가 만든 상태 (호출마다 반환값을 다시 넣는다)
//    in  : 구조체 (모든 필드 double)
//            frame  프레임 번호
//            dtIn   실제 프레임 간격(초). 모르면 NaN (그러면 (frame - 이전
//            frame)/FPS) srcL, srcR  T7 차선 출처 코드: 1 = measured/fused(실제
//            검출) · 2 = predicted(T7 추정, coast) · 0 = 그 외(virtual·없음)
//            tl, tr  1x4  T7 의 왼쪽/오른쪽 차선 [a0 a1 a2 a3] (없으면 NaN)
//            W      T7 이 쓴 차로 폭 (없으면 NaN)
//    P   : lane_filter_params_cg() 설정
//  출력
//    S   : 갱신된 상태
//    out : left, right (1x4 최종 [C0 C1 C2 C3], lost 면 NaN) · statusL/R 상태
//    코드(0 X,1 H,2 L,3 V_H,4 V_L) · curL/R 현재 값 종류(0 none,1 H,2 L,3 V_H,4
//    V_L)
//          shapeState · shapePastW · dt · scoreL/R(차선 점수 0~10, 0 = lost) ·
//          v · W
//
// Arguments    : struct_T &S
//                double in_frame
//                double in_dtIn
//                double in_srcL
//                double in_srcR
//                const double in_tl[4]
//                const double in_tr[4]
//                double in_W
//                const double P_ShapePastVisible[3]
//                g_struct_T &out
// Return Type  : void
//
void lane_filter_step_cg(struct_T &S, double in_frame, double in_dtIn,
                         double in_srcL, double in_srcR, const double in_tl[4],
                         const double in_tr[4], double in_W,
                         const double P_ShapePastVisible[3], g_struct_T &out)
{
  double S_data[20];
  double own[6];
  double sh[6];
  double cu[3];
  double m0[2];
  double r[2];
  double rawPrev[2];
  double sig[2];
  double ty[2];
  double xo[2];
  double Wuse;
  double dt;
  double dv;
  double nW;
  double sHold;
  double sdt;
  double v;
  double wv;
  int S_size[2];
  int sgn;
  signed char newSt[2];
  signed char order[2];
  boolean_T tmp_data[4];
  boolean_T isReal[2];
  boolean_T b;
  boolean_T guard1;
  boolean_T seen;
  boolean_T vis;
  boolean_T wasVis;
  m0[0] = in_tl[0];
  m0[1] = in_tr[0];
  //  ============================================================ C0 필터
  //  (c0_filter_w 의 step_)
  r[0] = 3.0;
  if (in_srcL == 1.0) {
    r[0] = 1.0;
  } else if ((in_srcL == 2.0) && !std::isnan(in_tl[0])) {
    r[0] = 2.0;
  } else {
    m0[0] = rtNaN;
  }
  xo[0] = S.xo[0];
  sig[0] = S.sig[0];
  rawPrev[0] = S.rawPrev[0];
  r[1] = 3.0;
  if (in_srcR == 1.0) {
    r[1] = 1.0;
  } else if ((in_srcR == 2.0) && !std::isnan(in_tr[0])) {
    r[1] = 2.0;
  } else {
    m0[1] = rtNaN;
  }
  xo[1] = S.xo[1];
  sig[1] = S.sig[1];
  rawPrev[1] = S.rawPrev[1];
  v = S.v;
  nW = S.nW;
  seen = S.seen;
  dt = 0.2;
  vis = std::isnan(S.fPrev);
  if (!vis) {
    dt = (in_frame - S.fPrev) / 5.0;
  }
  b = !std::isnan(in_dtIn);
  if (b) {
    dt = in_dtIn;
  }
  if (vis || (dt <= 0.0) || (dt > 1.0)) {
    //  처음 / 번호 역행 / 프레임이 너무 많이 건너뜀 -> 처음부터
    v = 0.0;
    nW = 0.0;
    seen = false;
    xo[0] = rtNaN;
    S.st[0] = 0.0;
    sig[0] = 0.0;
    rawPrev[0] = 3.0;
    S.measPrev[0] = rtNaN;
    S.rc[0] = 0.0;
    S.cand[0] = rtNaN;
    S.rej[0] = 0.0;
    S.vr[0] = 0.0;
    xo[1] = rtNaN;
    S.st[1] = 0.0;
    sig[1] = 0.0;
    rawPrev[1] = 3.0;
    S.measPrev[1] = rtNaN;
    S.rc[1] = 0.0;
    S.cand[1] = rtNaN;
    S.rej[1] = 0.0;
    S.vr[1] = 0.0;
    dt = 0.2;
  }
  //  이상값 방어: 예상값에서 OutGate 넘게 벗어난 H 의 첫 프레임을 거절(가상
  //  취급)
  for (int s{0}; s < 2; s++) {
    sgn = static_cast<int>(r[s]);
    if (sgn == 1) {
      wv = S.st[s];
      if ((wv != 0.0) && !std::isnan(xo[s]) && ((wv == 1.0) || (wv == 3.0))) {
        dv = m0[s];
        if (std::abs(dv - (xo[s] + v * dt)) > 1.0) {
          wv = S.cand[s];
          guard1 = false;
          if (!std::isnan(wv) && (std::abs(dv - wv) < 0.5)) {
            guard1 = true;
          } else {
            wv = S.rej[s];
            if (wv >= 2.0) {
              guard1 = true;
            } else {
              sgn = 3;
              r[s] = 3.0;
              S.cand[s] = dv;
              wv++;
              S.rej[s] = wv;
              //  거절 (뒤 코드에서 r 이 3 이므로 H 로 취급되지 않음)
            }
          }
          if (guard1) {
            S.cand[s] = rtNaN;
            S.rej[s] = 0.0;
          }
        } else {
          S.cand[s] = rtNaN;
          S.rej[s] = 0.0;
        }
      }
    }
    isReal[s] = ((rawPrev[s] == 1.0) && (sgn == 1));
  }
  Wuse = 3.5;
  if (nW > 0.0) {
    sgn = static_cast<int>(nW);
    S_size[1] = static_cast<int>(nW);
    if (sgn - 1 >= 0) {
      std::copy(&S.Wh[0], &S.Wh[sgn], &S_data[0]);
    }
    Wuse = coder::median(S_data, S_size);
  }
  if (!std::isnan(in_W)) {
    Wuse = in_W;
  }
  rawPrev[0] = rtNaN;
  order[0] = 0;
  ty[0] = 0.0;
  S.xo[0] = rtNaN;
  rawPrev[1] = rtNaN;
  order[1] = 0;
  ty[1] = 0.0;
  S.xo[1] = rtNaN;
  //  자기 H 차선 먼저
  if (r[0] == 1.0) {
    rawPrev[0] = m0[0];
    ty[0] = 1.0;
    S.xo[0] = blend_cg(xo[0], S.st[0], v, dt, m0[0], 1.0, wv);
  }
  //  자기 H 차선 먼저
  if (r[1] == 1.0) {
    rawPrev[1] = m0[1];
    ty[1] = 1.0;
    S.xo[1] = blend_cg(xo[1], S.st[1], v, dt, m0[1], 1.0, wv);
  }
  for (int s{0}; s < 2; s++) {
    //  나머지: V_H > 자기 L > V_L > 없음
    if (r[s] != 1.0) {
      sgn = 1;
      if (s + 1 == 2) {
        sgn = -1;
      }
      if ((isReal[1 - s] || (!seen && (r[1 - s] == 1.0))) &&
          !std::isnan(S.xo[1 - s])) {
        rawPrev[s] = S.xo[1 - s] + static_cast<double>(sgn) * Wuse;
        ty[s] = 3.0;
      } else if (r[s] == 2.0) {
        rawPrev[s] = m0[s];
        ty[s] = 2.0;
      } else if ((r[1 - s] == 1.0) && !std::isnan(S.xo[1 - s])) {
        rawPrev[s] = S.xo[1 - s] + static_cast<double>(sgn) * Wuse;
        ty[s] = 4.0;
      }
      S.xo[s] = blend_cg(xo[s], S.st[s], v, dt, rawPrev[s], ty[s], wv);
    }
    rawPrev[s] = sig[s];
  }
  if (std::isnan(S.xo[0])) {
    sgn = 0;
    newSt[0] = 0;
  } else {
    //  lost / 처음 뒤 첫 유효 프레임
    //  현재 값 종류 -> 상태 코드: 1 H, 2 L, 3 V_H, 그 외(V_L, 없음) 4
    if (ty[0] == 1.0) {
      sgn = 1;
    } else if (ty[0] == 2.0) {
      sgn = 2;
    } else if (ty[0] == 3.0) {
      sgn = 3;
    } else {
      sgn = 4;
    }
    newSt[0] = static_cast<signed char>(sgn);
    if (S.st[0] == 0.0) {
      wv = 0.0;
      rawPrev[0] = 0.0;
    } else if (ty[0] == 1.0) {
      wv = 0.0;
      rawPrev[0] = 0.0;
    } else if (ty[0] == 3.0) {
      //  V_H: ΣΔt 를 쌓지 않음 (VHBudget > 0 이면 최대 그 값까지)
      wv = std::fmax(sig[0], 0.0);
      rawPrev[0] = wv;
    } else {
      wv = sig[0] + dt;
      rawPrev[0] = wv;
    }
    if (wv > 4.0) {
      S.xo[0] = rtNaN;
      sgn = 0;
      newSt[0] = 0;
    }
  }
  //  점수 = 10 - 10*ΣΔt/MaxHold 의 올림, 0 = lost
  S.u[0] = 0.0;
  if (sgn != 0) {
    S.u[0] = std::fmax(10.0 * (1.0 - rawPrev[0] / 4.0), 0.001);
  }
  if (std::isnan(S.xo[1])) {
    sgn = 0;
    newSt[1] = 0;
  } else {
    //  lost / 처음 뒤 첫 유효 프레임
    //  현재 값 종류 -> 상태 코드: 1 H, 2 L, 3 V_H, 그 외(V_L, 없음) 4
    if (ty[1] == 1.0) {
      sgn = 1;
    } else if (ty[1] == 2.0) {
      sgn = 2;
    } else if (ty[1] == 3.0) {
      sgn = 3;
    } else {
      sgn = 4;
    }
    newSt[1] = static_cast<signed char>(sgn);
    if (S.st[1] == 0.0) {
      wv = 0.0;
      rawPrev[1] = 0.0;
    } else if (ty[1] == 1.0) {
      wv = 0.0;
      rawPrev[1] = 0.0;
    } else if (ty[1] == 3.0) {
      //  V_H: ΣΔt 를 쌓지 않음 (VHBudget > 0 이면 최대 그 값까지)
      wv = std::fmax(sig[1], 0.0);
      rawPrev[1] = wv;
    } else {
      wv = sig[1] + dt;
      rawPrev[1] = wv;
    }
    if (wv > 4.0) {
      S.xo[1] = rtNaN;
      sgn = 0;
      newSt[1] = 0;
    }
  }
  //  점수 = 10 - 10*ΣΔt/MaxHold 의 올림, 0 = lost
  S.u[1] = 0.0;
  if (sgn != 0) {
    S.u[1] = std::fmax(10.0 * (1.0 - rawPrev[1] / 4.0), 0.001);
  }
  if (isReal[0] && isReal[1] && !std::isnan(S.xo[0]) && !std::isnan(S.xo[1])) {
    //  W 갱신: 좌우 모두 연속 H (최근 20개 보관)
    wv = S.xo[0] - S.xo[1];
    if (nW < 20.0) {
      nW++;
      S.Wh[static_cast<int>(nW) - 1] = wv;
    } else {
      for (int s{0}; s < 19; s++) {
        S.Wh[s] = S.Wh[s + 1];
      }
      S.Wh[19] = wv;
    }
    seen = true;
  }
  if (isReal[0] || isReal[1]) {
    //  v 갱신. 한 스텝에 Gate 넘게 튄 차선은 뺌
    wv = 0.0;
    sgn = 0;
    if (isReal[0]) {
      dv = m0[0] - S.measPrev[0];
      if (std::abs(dv) <= 0.6) {
        wv = dv / dt;
        sgn = 1;
      }
    }
    if (isReal[1]) {
      dv = m0[1] - S.measPrev[1];
      if (std::abs(dv) <= 0.6) {
        wv += dv / dt;
        sgn++;
      }
    }
    if (sgn > 0) {
      v = wv / static_cast<double>(sgn);
    }
    v = std::fmax(-0.5, std::fmin(0.5, v));
  }
  if (!isReal[0] && !isReal[1]) {
    v *= std::exp(-dt);
  }
  if ((newSt[0] == 0) && (newSt[1] == 0)) {
    nW = 0.0;
    seen = false;
  }
  //  양쪽 lost -> W 3.5 m 로 복귀
  for (int s{0}; s < 2; s++) {
    //  회복 남은 프레임 수
    sgn = newSt[s];
    if ((sgn == 1) || (sgn == 3)) {
      vis = true;
    } else {
      vis = false;
    }
    wv = S.st[s];
    if ((wv == 1.0) || (wv == 3.0)) {
      wasVis = true;
    } else {
      wasVis = false;
    }
    if (vis && !wasVis) {
      S.rc[s] = 0.0;
    } else if (!vis) {
      S.rc[s] = 0.0;
    }
    S.st[s] = sgn;
    S.sig[s] = rawPrev[s];
    S.rawPrev[s] = r[s];
    S.measPrev[s] = m0[s];
  }
  S.fPrev = in_frame;
  S.v = v;
  S.nW = nW;
  S.seen = seen;
  //  ============================================================ C1~C3 모양
  //  필터 (lane_filter 의 sep_step_, 차선별 독립)
  own[0] = in_tl[1];
  own[1] = in_tr[1];
  own[2] = in_tl[2];
  own[3] = in_tr[2];
  own[4] = in_tl[3];
  own[5] = in_tr[3];
  xo[0] = S.sSt[0];
  sig[0] = S.sUn[0];
  m0[0] = S.sRc[0];
  xo[1] = S.sSt[1];
  sig[1] = S.sUn[1];
  m0[1] = S.sRc[1];
  sHold = S.sHold;
  sdt = rtNaN;
  vis = std::isnan(S.sF);
  if (!vis) {
    sdt = (in_frame - S.sF) / 5.0;
  }
  if (b) {
    sdt = in_dtIn;
  }
  if (vis || (sdt <= 0.0) || (sdt > 1.0)) {
    for (int s{0}; s < 6; s++) {
      S.sS[s] = rtNaN;
    }
    sHold = 0.0;
    xo[0] = 0.0;
    sig[0] = rtInf;
    m0[0] = 0.0;
    xo[1] = 0.0;
    sig[1] = rtInf;
    m0[1] = 0.0;
  }
  for (int s{0}; s < 6; s++) {
    sh[s] = rtNaN;
  }
  sgn = -1;
  //  자기 H 차선 먼저, 나머지(가상)는 반대쪽 새 모양을 가져옴
  r[0] = ty[0];
  if (ty[0] == 1.0) {
    sgn = 0;
    order[0] = 1;
  }
  r[1] = ty[1];
  if (ty[1] == 1.0) {
    sgn++;
    order[sgn] = 2;
  }
  if (ty[0] != 1.0) {
    sgn++;
    order[sgn] = 1;
  }
  if (ty[1] != 1.0) {
    sgn++;
    order[sgn] = 2;
  }
  for (int s{0}; s < 2; s++) {
    double t;
    signed char i;
    i = order[s];
    cu[0] = rtNaN;
    cu[1] = rtNaN;
    cu[2] = rtNaN;
    t = r[i - 1];
    if ((t == 1.0) || (t == 2.0)) {
      cu[0] = own[i - 1];
      cu[1] = own[i + 1];
      cu[2] = own[i + 3];
    } else if ((t == 3.0) || (t == 4.0)) {
      S_size[1] = 3;
      wv = sh[2 - i];
      tmp_data[0] = std::isnan(wv);
      dv = sh[4 - i];
      tmp_data[1] = std::isnan(dv);
      nW = sh[6 - i];
      tmp_data[2] = std::isnan(nW);
      if (!coder::internal::vectorAny(tmp_data, S_size)) {
        cu[0] = wv;
        cu[1] = dv;
        cu[2] = nW;
      } else {
        t = 0.0;
      }
    } else {
      t = 0.0;
    }
    if ((t == 3.0) || (t == 4.0)) {
      S_size[1] = 3;
      tmp_data[0] = std::isnan(sh[2 - i]);
      tmp_data[1] = std::isnan(sh[4 - i]);
      tmp_data[2] = std::isnan(sh[6 - i]);
      if (!coder::internal::vectorAny(tmp_data, S_size)) {
        wv = ty[2 - i];
        if ((wv == 1.0) || (wv == 2.0)) {
          S_size[1] = 3;
          wv = own[2 - i];
          tmp_data[0] = std::isnan(wv);
          dv = own[4 - i];
          tmp_data[1] = std::isnan(dv);
          tmp_data[2] = std::isnan(own[6 - i]);
          if (!coder::internal::vectorAny(tmp_data, S_size)) {
            cu[0] = wv;
            cu[1] = dv;
            cu[2] = own[6 - i];
            //  반대쪽의 필터 결과가 아니라 T7 원래 모양을 한 번만 섞음
          }
        }
      }
    }
    if (((t == 3.0) || (t == 4.0)) && (sig[i - 1] < 0.0)) {
      S_size[1] = 3;
      tmp_data[0] = std::isnan(S.sS[i - 1]);
      tmp_data[1] = std::isnan(S.sS[i + 1]);
      tmp_data[2] = std::isnan(S.sS[i + 3]);
      if (!coder::internal::vectorAny(tmp_data, S_size)) {
        cu[0] = rtNaN;
        cu[1] = rtNaN;
        cu[2] = rtNaN;
        t = 0.0;
      }
    }
    S_size[1] = 3;
    tmp_data[0] = std::isnan(cu[0]);
    tmp_data[1] = std::isnan(cu[1]);
    tmp_data[2] = std::isnan(cu[2]);
    if (coder::internal::vectorAny(tmp_data, S_size)) {
      cu[0] = rtNaN;
      cu[1] = rtNaN;
      cu[2] = rtNaN;
      t = 0.0;
    }
    r[i - 1] = t;
    wv = xo[i - 1];
    if (wv == 0.0) {
      if ((t == 1.0) || (t == 3.0)) {
        sh[i - 1] = cu[0];
        sh[i + 1] = cu[1];
        sh[i + 3] = cu[2];
      }
    } else {
      for (int k{0}; k < 3; k++) {
        if ((t == 1.0) || (t == 3.0)) {
          if ((wv == 1.0) || (wv == 3.0)) {
            dv = P_ShapePastVisible[k];
          } else {
            dv = 0.3;
          }
        } else if ((t == 2.0) || (t == 4.0)) {
          dv = 0.6;
        } else {
          dv = 1.0;
        }
        if (dv == 1.0) {
          sgn = (i + (k << 1)) - 1;
          sh[sgn] = S.sS[sgn];
        } else {
          sgn = (i + (k << 1)) - 1;
          sh[sgn] = dv * S.sS[sgn] + (1.0 - dv) * cu[k];
        }
      }
    }
  }
  for (int s{0}; s < 2; s++) {
    if (ty[s] == 1.0) {
      sig[s] = 0.0;
    } else if (!std::isnan(sdt)) {
      sig[s] += sdt;
    }
    guard1 = false;
    if (newSt[s] == 0) {
      guard1 = true;
    } else {
      S_size[1] = 3;
      tmp_data[0] = std::isnan(sh[s]);
      tmp_data[1] = std::isnan(sh[s + 2]);
      tmp_data[2] = std::isnan(sh[s + 4]);
      if (coder::internal::vectorAny(tmp_data, S_size)) {
        guard1 = true;
      } else {
        wv = r[s];
        //  현재 값 종류 -> 상태 코드: 1 H, 2 L, 3 V_H, 그 외(V_L, 없음) 4
        if (wv == 1.0) {
          sgn = 1;
        } else if (wv == 2.0) {
          sgn = 2;
        } else if (wv == 3.0) {
          sgn = 3;
        } else {
          sgn = 4;
        }
        rawPrev[s] = sgn;
      }
    }
    if (guard1) {
      sh[s] = rtNaN;
      sh[s + 2] = rtNaN;
      sh[s + 4] = rtNaN;
      sgn = 0;
      rawPrev[s] = 0.0;
    }
    if ((sgn == 1) || (sgn == 3)) {
      vis = true;
    } else {
      vis = false;
    }
    wv = xo[s];
    if ((wv == 1.0) || (wv == 3.0)) {
      wasVis = true;
    } else {
      wasVis = false;
    }
    if (vis && !wasVis) {
      m0[s] = 0.0;
    } else if (!vis) {
      m0[s] = 0.0;
    }
  }
  if ((r[0] == 0.0) && (r[1] == 0.0) &&
      ((rawPrev[0] > 0.0) || (rawPrev[1] > 0.0))) {
    S.sHold = sHold + 1.0;
  } else {
    S.sHold = 0.0;
  }
  for (int s{0}; s < 6; s++) {
    S.sS[s] = sh[s];
  }
  S.sF = in_frame;
  S.sSt[0] = rawPrev[0];
  S.sUn[0] = sig[0];
  S.sRc[0] = m0[0];
  S.sSt[1] = rawPrev[1];
  S.sUn[1] = sig[1];
  S.sRc[1] = m0[1];
  if ((rawPrev[0] == 1.0) || (rawPrev[1] == 1.0) ||
      ((rawPrev[0] > 0.0) || (rawPrev[1] > 0.0))) {
  }
  //  ============================================================ 출력
  cu[0] = sh[0];
  wv = sh[1];
  cu[1] = sh[2];
  dv = sh[3];
  cu[2] = sh[4];
  nW = sh[5];
  if (std::isnan(S.xo[0])) {
    cu[0] = rtNaN;
    cu[1] = rtNaN;
    cu[2] = rtNaN;
  }
  if (std::isnan(S.xo[1])) {
    wv = rtNaN;
    dv = rtNaN;
    nW = rtNaN;
  }
  out.left[0] = S.xo[0];
  out.right[0] = S.xo[1];
  out.left[1] = cu[0];
  out.right[1] = wv;
  out.left[2] = cu[1];
  out.right[2] = dv;
  out.left[3] = cu[2];
  out.right[3] = nW;
  out.statusL = newSt[0];
  out.statusR = newSt[1];
  out.dt = dt;
  out.scoreL = std::ceil(S.u[0] - 1.0E-9);
  out.scoreR = std::ceil(S.u[1] - 1.0E-9);
}

//
// File trailer for lane_filter_step_cg.cpp
//
// [EOF]
//
