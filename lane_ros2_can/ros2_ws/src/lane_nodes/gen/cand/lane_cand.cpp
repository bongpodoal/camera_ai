//
// Academic License - for use in teaching, academic research, and meeting
// course requirements at degree granting institutions only.  Not for
// government, commercial, or other organizational use.
// File: lane_cand.cpp
//
// MATLAB Coder version            : 26.1
// C/C++ source code generated on  : 2026-11-16 15:15:14
//

// Include Files
#include "lane_cand.h"
#include <cmath>
#include "any1.h"
#include "lane_cand_data.h"
#include "lane_cand_initialize.h"
#include "minOrMax.h"
#include "mldivide.h"
#include "mod.h"
#include "nnz.h"
#include "rt_nonfinite.h"
#include "sort.h"
#include <algorithm>
#include <cmath>
#include <cstring>

// Variable Definitions
static boolean_T U_not_empty;
// 2026-11-29 카메라 높이·피치를 파라미터로 (손으로 추가, MATLAB 생성 아님). 기본 = 1.2 m · 2.4° 상수 그대로 (예전과 같은 비트)
static double g_cam_cp = 0.9991228300988584;   // cos(피치)
static double g_cam_sp = 0.04187565372919962;  // sin(피치)
static double g_cam_zc0 = 0.05025078447503954; // 높이 × sin(피치)
static double g_cam_v0 = 1.198947396118630;    // 높이 × cos(피치)
void lane_cand_set_camera(double h_m, double pitch_deg)
{
  if (h_m == 1.2 && pitch_deg == 2.4) {
    g_cam_cp = 0.9991228300988584; g_cam_sp = 0.04187565372919962;
    g_cam_zc0 = 0.05025078447503954; g_cam_v0 = 1.198947396118630;
  } else {
    const double p = pitch_deg * 3.14159265358979323846 / 180.0;
    g_cam_cp = std::cos(p); g_cam_sp = std::sin(p);
    g_cam_zc0 = h_m * g_cam_sp; g_cam_v0 = h_m * g_cam_cp;
  }
  U_not_empty = false;   // 다음 프레임에 대응표 다시 계산
}

// Function Declarations
static void bev_(const double prob[258048], double bevP[70133]);

static double rt_powd_snf(double u0, double u1);

// Function Definitions
//
// Arguments    : const double prob[258048]
//                double bevP[70133]
// Return Type  : void
//
static void bev_(const double prob[258048], double bevP[70133])
{
  static double P[258048];
  static double U[70133];
  static double V[70133];
  double X;
  double zc;
  int u0;
  //  ================================================================ ① BEV
  //  변환
  if (!U_not_empty) {
    //  지면 격자 → 원본 픽셀 대응표 (처음 한 번만)
    U_not_empty = true;
    for (int r{0}; r < 233; r++) {
      X = 7.0 - ((static_cast<double>(r) + 1.0) - 1.0) * 0.02;
      zc = X * g_cam_cp + g_cam_zc0;   // 카메라 높이·피치 = lane_cand_set_camera (기본 1.2 m · 2.4°)
      for (int c{0}; c < 301; c++) {
        u0 = r + 233 * c;
        U[u0] =
            516.9537 *
                (-(3.0 - ((static_cast<double>(c) + 1.0) - 1.0) * 0.02) / zc) +
            331.5627;
        V[u0] =
            516.8018 * ((-X * g_cam_sp + g_cam_v0) / zc) +
            191.5408;
      }
    }
  }
  for (int r{0}; r < 258048; r++) {
    P[r] = std::round(prob[r] * 65535.0) / 65535.0;
  }
  std::memset(&bevP[0], 0, 70133U * sizeof(double));
  //  저장 영상(16비트)과 같은 양자화 (경계 0.5 판정을 기준 결과와 맞추기 위함)
  for (int r{0}; r < 233; r++) {
    for (int c{0}; c < 301; c++) {
      int i;
      i = r + 233 * c;
      X = U[i];
      if ((X >= 1.0) && (X <= 672.0)) {
        zc = V[i];
        if ((zc >= 1.0) && (zc <= 384.0)) {
          double du;
          int bevP_tmp;
          int v0;
          u0 = static_cast<int>(std::fmin(std::floor(X), 671.0));
          v0 = static_cast<int>(std::fmin(std::floor(zc), 383.0));
          du = X - static_cast<double>(u0);
          X = zc - static_cast<double>(v0);
          bevP_tmp = v0 + 384 * (u0 - 1);
          u0 = v0 + 384 * u0;
          bevP[i] = std::round(65535.0 *
                               ((1.0 - X) * ((1.0 - du) * P[bevP_tmp - 1] +
                                             du * P[u0 - 1]) +
                                X * ((1.0 - du) * P[bevP_tmp] + du * P[u0]))) /
                    65535.0;
        }
      }
    }
  }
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
// Arguments    : void
// Return Type  : void
//
void bev__init()
{
  U_not_empty = false;
}

//
// LANE_CAND  차선 후보 생성기 (LaneCand) — 차선 확률맵 → BEV → 후보 점 → 순차
// RANSAC 다중 차선 → 후보 다항식. (lane_bev_transform + lane_bev_fit 을
// Simulink/C 코드 생성용으로 통합, 1개 m파일)
//    출력(후보 다항식 8개)은 그대로 스테이트머신(LaneSTD, lane_std_sl)의 입력이
//    된다.   차량 좌표: X 전방, Y 좌측 (m).  Y = a0 + a1 X + a2 X² + a3 X³ 이
//    파일 하나에 모든 단계가 들어 있다. 첫 인자 stage 로 단계를 고른다
//    (Simulink 의 각 블록이 단계 하나씩 부름):
//      [nCand, candP, candXr, candConf] = lane_cand('run', prob, frame)   %
//      전체 한 번에 (MATLAB 에서 바로 쓰기 / 검증용). 단계 'bev'→'points'→(차선
//      8번: 'ransac'→'fit'→'validate')→'collect' 와 같은 결과 bevP =
//      lane_cand('bev', prob)                                     % ① BEV 변환:
//      확률맵(384×672) → 지면 격자(233×301, X 2.35~7 m · Y ±3 m · 0.02 m/px)
//      [pts, pw, nPts] = lane_cand('points', bevP)                        % ②
//      후보 점: 확률 > 0.5 인 행별 선분 중심(도색 폭 0.03~0.45 m), 행 간격 0.08
//      m, 최대 512개 [best, ok] = lane_cand('ransac', k, pts, pw, nPts, left,
//      alive, frame)   % ③-a 순차 RANSAC k번째 차선: 400회 탐색 + 재적합 2회로
//      인라이어 집합 [ii, cf, xr, n] = lane_cand('fit', pts, best, ok) % ③-b 점
//      간격 1.5 m 초과 조각 정리(MaxGap) → 3차 피팅, 길이 1.8 m 미만은
//      직선(ShortSpan) [lane, leftNext] = lane_cand('validate', pts, pw, ii,
//      cf, xr, n, left, ok)   % ③-c 검증(길이·점 수·기울기·곡률·잔차) + 인정된
//      차선 주변 0.5 m 점 제거(Suppress) [nCand, candP, candXr, candConf] =
//      lane_cand('collect', lane1, ..., lane8)   % ④ 왼쪽(Y 큰 것)→오른쪽
//      순으로 정렬해 후보 목록 만들기 lane_cand('run', '002502_prob.png') %
//      (MATLAB 전용) 확률맵 PNG 파일 이름만 줘도 됨: 현재 폴더 → 이 파일 폴더 →
//      프로젝트 루트(및 lane_mask/)에서 찾고, 프레임 번호는 이름에서 읽음
//    주의: 난수는 (프레임 번호, 차선 번호)로 시드하는 고정 생성기라 프레임마다
//    결과가 정해져 있다 (MATLAB randperm 과 같은 난수열은 아님 → 같은
//    차선이라도 인라이어 경계의 아주 작은 차이가 날 수 있음). 설정은 맨 아래
//    cfg_() 상수. 입력 확률맵은 모델 출력(0~1). 신경망 추론은 이 파일에
//    포함하지 않음.
//
// Arguments    : const double varargin_1[258048]
//                double varargin_2
//                double *varargout_1
//                double varargout_2[32]
//                double varargout_3[16]
//                double varargout_4[8]
// Return Type  : void
//
void lane_cand(const double varargin_1[258048], double varargin_2,
               double *varargout_1, double varargout_2[32],
               double varargout_3[16], double varargout_4[8])
{
  static double bevP[70133];
  double pts[1024];
  double m[512];
  double pw[512];
  double L[72];
  double b_L[72];
  double y3[8];
  double X;
  double wm;
  int alive;
  int b_s;
  int c;
  int nPts;
  int ni;
  signed char best_tmp[512];
  signed char left[512];
  boolean_T bestI[512];
  boolean_T inl[512];
  boolean_T used[8];
  boolean_T exitg1;
  if (!isInitialized_lane_cand) {
    lane_cand_initialize();
  }
  //  ================================================================ 전체 한
  //  번에
  bev_(varargin_1, bevP);
  //  ================================================================ ② 후보 점
  std::memset(&pts[0], 0, 1024U * sizeof(double));
  std::memset(&pw[0], 0, 512U * sizeof(double));
  nPts = -1;
  for (int i{0}; i < 59; i++) {
    ni = i << 2;
    X = 7.0 - ((static_cast<double>(ni) + 1.0) - 1.0) * 0.02;
    if (!(X < 2.4)) {
      c = 0;
      while (c + 1 <= 301) {
        if (bevP[ni + 233 * c] > 0.5) {
          b_s = c + 1;
          while ((c + 1 <= 301) && (bevP[ni + 233 * c] > 0.5)) {
            c++;
          }
          alive = c - b_s;
          wm = (static_cast<double>(alive) + 1.0) * 0.02;
          //  연속 구간 s..t 와 실제 폭(m)
          if ((wm >= 0.03) && (wm <= 0.45) && (nPts + 1 < 512)) {
            wm = 0.0;
            for (int j{0}; j <= alive; j++) {
              wm += bevP[ni + 233 * ((b_s + j) - 1)];
            }
            nPts++;
            pts[nPts] = X;
            pts[nPts + 512] =
                3.0 - (static_cast<double>(b_s + c) / 2.0 - 1.0) * 0.02;
            pw[nPts] = wm / (static_cast<double>(alive) + 1.0);
          }
        } else {
          c++;
        }
      }
    }
  }
  std::memset(&left[0], 1, 512U * sizeof(signed char));
  alive = 1;
  for (int k{0}; k < 8; k++) {
    double dv[2048];
    double b_X[512];
    double list[512];
    double y[512];
    double b_c[4];
    double s[4];
    double d;
    double d1;
    double d2;
    double hi;
    double lo;
    int ok;
    boolean_T vm[512];
    boolean_T dup;
    //  ================================================================ ③-a
    //  순차 RANSAC (k번째 차선의 인라이어 집합)
    std::memset(&best_tmp[0], 0, 512U * sizeof(signed char));
    ok = 0;
    if (alive > 0) {
      double Y[512];
      alive = 0;
      for (int i{0}; i < 512; i++) {
        list[i] = 1.0;
        b_X[i] = 0.0;
        Y[i] = 0.0;
      }
      //  아직 안 쓴 점만 앞에서부터 모음 (뒤쪽은 자리 채움)
      for (int i{0}; i <= nPts; i++) {
        if (left[i] > 0) {
          alive++;
          list[alive - 1] = static_cast<double>(i) + 1.0;
          b_X[alive - 1] = pts[i];
          Y[alive - 1] = pts[i + 512];
        }
      }
      if (alive >= 12) {
        c = 0;
        for (int i{0}; i < 512; i++) {
          vm[i] = (alive >= i + 1);
          bestI[i] = false;
        }
        lo = coder::b_mod((varargin_2 * 2.654435761E+9 +
                           (static_cast<double>(k) + 1.0) * 40503.0) +
                          12345.0);
        s[0] = 0.0;
        s[1] = 0.0;
        s[2] = 0.0;
        s[3] = 0.0;
        for (int it{0}; it < 400; it++) {
          double xs[4];
          short xs_tmp[4];
          for (int i{0}; i < 4; i++) {
            //  서로 다른 점 4개 뽑기
            dup = true;
            while (dup) {
              lo = coder::b_mod(1.664525E+6 * lo + 1.013904223E+9);
              s[i] =
                  std::floor(lo / 4.294967296E+9 * static_cast<double>(alive)) +
                  1.0;
              dup = false;
              for (int j{0}; j < i; j++) {
                dup = ((s[j] == s[i]) || dup);
              }
            }
            short xs_tmp_tmp;
            xs_tmp_tmp = static_cast<short>(s[i]);
            xs_tmp[i] = xs_tmp_tmp;
            xs[i] = b_X[xs_tmp_tmp - 1];
          }
          if (!(coder::internal::maximum(xs) - coder::internal::minimum(xs) <
                1.0)) {
            boolean_T bv[4];
            b_c[0] = Y[xs_tmp[0] - 1];
            varargout_3[0] = rt_powd_snf(xs[0], 3.0);
            wm = b_X[xs_tmp[0] - 1];
            varargout_3[4] = wm * wm;
            varargout_3[8] = xs[0];
            varargout_3[12] = 1.0;
            b_c[1] = Y[xs_tmp[1] - 1];
            varargout_3[1] = rt_powd_snf(xs[1], 3.0);
            wm = b_X[xs_tmp[1] - 1];
            varargout_3[5] = wm * wm;
            varargout_3[9] = xs[1];
            varargout_3[13] = 1.0;
            b_c[2] = Y[xs_tmp[2] - 1];
            varargout_3[2] = rt_powd_snf(xs[2], 3.0);
            wm = b_X[xs_tmp[2] - 1];
            varargout_3[6] = wm * wm;
            varargout_3[10] = xs[2];
            varargout_3[14] = 1.0;
            b_c[3] = Y[xs_tmp[3] - 1];
            varargout_3[3] = rt_powd_snf(xs[3], 3.0);
            wm = b_X[xs_tmp[3] - 1];
            varargout_3[7] = wm * wm;
            varargout_3[11] = xs[3];
            varargout_3[15] = 1.0;
            coder::mldivide(varargout_3, b_c);
            bv[0] = (std::isinf(b_c[0]) || std::isnan(b_c[0]));
            bv[1] = (std::isinf(b_c[1]) || std::isnan(b_c[1]));
            bv[2] = (std::isinf(b_c[2]) || std::isnan(b_c[2]));
            bv[3] = (std::isinf(b_c[3]) || std::isnan(b_c[3]));
            if (!coder::any(bv)) {
              wm = b_c[0];
              X = b_c[1];
              d = b_c[2];
              d1 = b_c[3];
              for (int i{0}; i < 512; i++) {
                d2 = b_X[i];
                inl[i] = ((std::abs((((wm * d2 + X) * d2 + d) * d2 + d1) -
                                    Y[i]) < 0.12) &&
                          vm[i]);
              }
              ni = coder::intnnz(inl);
              if (ni > c) {
                c = ni;
                std::copy(&inl[0], &inl[512], &bestI[0]);
              }
            }
          }
        }
        if (c >= 12) {
          b_s = 0;
          exitg1 = false;
          while (!exitg1 && (b_s < 2)) {
            //  재적합: 인라이어로 다시 맞추고 인라이어 다시 고르기
            for (int i{0}; i < 512; i++) {
              m[i] = bestI[i];
              wm = b_X[i];
              dv[i] = rt_powd_snf(wm, 3.0);
              dv[i + 512] = wm * wm;
              dv[i + 1024] = wm;
              dv[i + 1536] = 1.0;
            }
            for (int i{0}; i < 4; i++) {
              for (int j{0}; j < 512; j++) {
                c = j + (i << 9);
                dv[c] *= m[j];
              }
            }
            for (int i{0}; i < 512; i++) {
              y[i] = Y[i] * m[i];
            }
            coder::mldivide(dv, y, b_c);
            wm = b_c[0];
            X = b_c[1];
            d = b_c[2];
            d1 = b_c[3];
            for (int i{0}; i < 512; i++) {
              d2 = b_X[i];
              bestI[i] = ((std::abs((((wm * d2 + X) * d2 + d) * d2 + d1) -
                                    Y[i]) < 0.12) &&
                          vm[i]);
            }
            if (coder::intnnz(bestI) < 5) {
              exitg1 = true;
            } else {
              b_s++;
            }
          }
          for (int i{0}; i < alive; i++) {
            if (bestI[i]) {
              best_tmp[static_cast<int>(list[i]) - 1] = 1;
            }
          }
          ok = 1;
        }
      }
    }
    alive = ok;
    //  ================================================================ ③-b
    //  조각 정리(MaxGap) + 3차 피팅 (ShortSpan 미만은 직선)
    s[0] = 0.0;
    s[1] = 0.0;
    s[2] = 0.0;
    s[3] = 0.0;
    lo = 0.0;
    hi = 0.0;
    b_s = 0;
    if (ok > 0) {
      int iidx[512];
      for (int i{0}; i < 512; i++) {
        m[i] = pts[i];
        if (best_tmp[i] <= 0) {
          m[i] = rtInf;
        }
      }
      coder::internal::sort(m, iidx);
      //  고른 점의 X 를 오름차순으로 (앞 m개가 유효)
      for (int i{0}; i < 512; i++) {
        list[i] = iidx[i];
        vm[i] = (best_tmp[i] > 0);
        b_X[i] = 0.0;
      }
      c = coder::intnnz(vm);
      b_X[0] = 1.0;
      ni = c - 1;
      for (int i{0}; i < ni; i++) {
        b_X[i + 1] = b_X[i] + static_cast<double>(m[i + 1] - m[i] > 1.5);
      }
      wm = b_X[c - 1];
      if (wm > 1.0) {
        unsigned int mk;
        //  점 사이 간격이 MaxGap 을 넘는 곳에서 조각내고, 가장 큰 조각과 점 5개
        //  이상 조각만 남김
        std::memset(&m[0], 0, 512U * sizeof(double));
        for (int i{0}; i < c; i++) {
          ni = static_cast<int>(b_X[i]) - 1;
          m[ni]++;
        }
        mk = 1U;
        ni = static_cast<int>(wm - 1.0);
        for (int i{0}; i < ni; i++) {
          if (m[i + 1] > m[static_cast<int>(mk) - 1]) {
            mk = static_cast<unsigned int>(i) + 2U;
          }
        }
        std::memset(&best_tmp[0], 0, 512U * sizeof(signed char));
        for (int i{0}; i < c; i++) {
          wm = b_X[i];
          if ((wm == mk) || (m[static_cast<int>(wm) - 1] >= 5.0)) {
            best_tmp[static_cast<int>(list[i]) - 1] = 1;
          }
        }
      }
      lo = rtInf;
      hi = rtMinusInf;
      for (int i{0}; i < 512; i++) {
        ni = (best_tmp[i] > 0);
        m[i] = ni;
        if (ni > 0) {
          wm = pts[i];
          lo = std::fmin(lo, wm);
          hi = std::fmax(hi, wm);
        }
      }
      b_s = coder::b_intnnz(m);
      if (hi - lo < 1.8) {
        double b_pts[1024];
        for (int i{0}; i < 512; i++) {
          b_pts[i] = pts[i];
          b_pts[i + 512] = 1.0;
        }
        for (int i{0}; i < 2; i++) {
          for (int j{0}; j < 512; j++) {
            c = j + (i << 9);
            b_pts[c] *= m[j];
          }
        }
        for (int i{0}; i < 512; i++) {
          y[i] = pts[i + 512] * m[i];
        }
        double c_c[2];
        coder::b_mldivide(b_pts, y, c_c);
        s[0] = c_c[1];
        s[1] = c_c[0];
        s[2] = 0.0;
        s[3] = 0.0;
        //  직선 (a0 = 절편, a1 = 기울기)
      } else {
        for (int i{0}; i < 512; i++) {
          wm = pts[i];
          dv[i] = rt_powd_snf(wm, 3.0);
          dv[i + 512] = wm * wm;
          dv[i + 1024] = wm;
          dv[i + 1536] = 1.0;
        }
        for (int i{0}; i < 4; i++) {
          for (int j{0}; j < 512; j++) {
            c = j + (i << 9);
            dv[c] *= m[j];
          }
        }
        for (int i{0}; i < 512; i++) {
          y[i] = pts[i + 512] * m[i];
        }
        coder::mldivide(dv, y, b_c);
        s[0] = b_c[3];
        s[1] = b_c[2];
        s[2] = b_c[1];
        s[3] = b_c[0];
      }
    }
    //  ================================================================ ③-c
    //  검증 + 주변 점 제거
    for (int i{0}; i < 9; i++) {
      L[k + (i << 3)] = 0.0;
    }
    if (ok > 0) {
      //  이 선에 쓴 점은 다음 차선 후보에서 제외 (검증 통과 여부와 무관)
      X = s[3];
      d = s[2];
      d1 = s[1];
      d2 = s[0];
      for (int i{0}; i < 512; i++) {
        dup = (best_tmp[i] > 0);
        vm[i] = dup;
        if (dup) {
          left[i] = 0;
        }
        wm = pts[i];
        wm = (((X * wm + d) * wm + d1) * wm + d2) - pts[i + 512];
        list[i] = wm;
        wm *= static_cast<double>(dup);
        y[i] = wm * wm;
      }
      X = hi - lo;
      if ((X >= 1.0) && (b_s >= 12) && (std::abs(s[1]) < 0.8) &&
          (std::abs(s[2]) < 0.15)) {
        wm = y[0];
        for (int i{0}; i < 511; i++) {
          wm += y[i + 1];
        }
        if (std::sqrt(wm / static_cast<double>(b_s)) < 0.12) {
          for (int i{0}; i < 512; i++) {
            m[i] = pw[i] * static_cast<double>(vm[i]);
          }
          wm = m[0];
          for (int i{0}; i < 511; i++) {
            wm += m[i + 1];
          }
          L[k] = 1.0;
          L[k + 8] = s[0];
          L[k + 16] = s[1];
          L[k + 24] = s[2];
          L[k + 32] = s[3];
          L[k + 40] = lo;
          L[k + 48] = hi;
          L[k + 56] = wm / static_cast<double>(b_s) * std::fmin(1.0, X / 8.0);
          L[k + 64] = b_s;
          for (int i{0}; i < 512; i++) {
            wm = pts[i];
            if ((std::abs(list[i]) < 0.5) && (wm >= lo - 1.0) &&
                (wm <= hi + 1.0)) {
              left[i] = 0;
            }
          }
        }
      }
    }
  }
  //  ================================================================ ④
  //  정렬해서 후보 목록으로
  for (int i{0}; i < 9; i++) {
    ni = i << 3;
    b_L[ni] = L[ni];
    b_L[ni + 1] = L[ni + 1];
    b_L[ni + 2] = L[ni + 2];
    b_L[ni + 3] = L[ni + 3];
    b_L[ni + 4] = L[ni + 4];
    b_L[ni + 5] = L[ni + 5];
    b_L[ni + 6] = L[ni + 6];
    b_L[ni + 7] = L[ni + 7];
  }
  b_s = -1;
  std::memset(&varargout_2[0], 0, 32U * sizeof(double));
  std::memset(&varargout_3[0], 0, 16U * sizeof(double));
  //  선의 Y(X=3) (왼쪽일수록 큼)
  for (int i{0}; i < 8; i++) {
    varargout_4[i] = 0.0;
    y3[i] = rtMinusInf;
    if (b_L[i] > 0.0) {
      y3[i] = ((b_L[i + 32] * 3.0 + b_L[i + 24]) * 3.0 + b_L[i + 16]) * 3.0 +
              b_L[i + 8];
    }
    used[i] = false;
  }
  ni = 0;
  exitg1 = false;
  while (!exitg1 && (ni < 8)) {
    c = -1;
    wm = rtMinusInf;
    for (int i{0}; i < 8; i++) {
      if ((b_L[i] > 0.0) && !used[i] && (y3[i] > wm)) {
        wm = y3[i];
        c = i;
      }
    }
    if (c + 1 == 0) {
      exitg1 = true;
    } else {
      used[c] = true;
      b_s++;
      varargout_2[b_s] = b_L[c + 8];
      varargout_2[b_s + 8] = b_L[c + 16];
      varargout_2[b_s + 16] = b_L[c + 24];
      varargout_2[b_s + 24] = b_L[c + 32];
      varargout_3[b_s] = b_L[c + 40];
      varargout_3[b_s + 8] = b_L[c + 48];
      varargout_4[b_s] = b_L[c + 56];
      ni++;
    }
  }
  *varargout_1 = b_s + 1;
}

//
// File trailer for lane_cand.cpp
//
// [EOF]
//
