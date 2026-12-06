//
// Academic License - for use in teaching, academic research, and meeting
// course requirements at degree granting institutions only.  Not for
// government, commercial, or other organizational use.
// File: lane_cand.cpp
//
// MATLAB Coder version            : 26.2
// C/C++ source code generated on  : 06-Dec-2026 21:22:39
//

// Include Files
#include "lane_cand.h"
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
#include <emmintrin.h>

// Variable Definitions
static boolean_T U_not_empty;
// 2026-11-29 카메라 높이·피치를 파라미터로 (손으로 추가, MATLAB 생성 아님 — 2026-12-06 patch_cand_camera.py 로 다시 넣음). 기본 = 1.2 m · 2.4°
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

static double points_(const double bevP[70133], double pts[1024],
                      double pw[512]);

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
      zc = X * g_cam_cp + g_cam_zc0;   // 카메라 높이·피치 = lane_cand_set_camera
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
        if (zc <= 384.0) {
          double du;
          double v0;
          int bevP_tmp;
          u0 = static_cast<int>(std::fmin(std::floor(X), 671.0));
          v0 = std::fmin(std::floor(zc), 383.0);
          du = X - static_cast<double>(u0);
          X = zc - v0;
          bevP_tmp = 384 * (u0 - 1);
          u0 *= 384;
          bevP[i] =
              std::round(
                  65535.0 *
                  ((1.0 - X) *
                       ((1.0 - du) * P[(static_cast<int>(v0) + bevP_tmp) - 1] +
                        du * P[(static_cast<int>(v0) + u0) - 1]) +
                   X * ((1.0 - du) *
                            P[(static_cast<int>(v0 + 1.0) + bevP_tmp) - 1] +
                        du * P[(static_cast<int>(v0 + 1.0) + u0) - 1]))) /
              65535.0;
        }
      }
    }
  }
}

//
// Arguments    : const double bevP[70133]
//                double pts[1024]
//                double pw[512]
// Return Type  : double
//
static double points_(const double bevP[70133], double pts[1024],
                      double pw[512])
{
  double nPts;
  //  ================================================================ ② 후보 점
  std::memset(&pts[0], 0, 1024U * sizeof(double));
  std::memset(&pw[0], 0, 512U * sizeof(double));
  nPts = 0.0;
  for (int r{0}; r < 59; r++) {
    double X;
    int b_r;
    b_r = r << 2;
    X = 7.0 - ((static_cast<double>(b_r) + 1.0) - 1.0) * 0.02;
    if (!(X < 2.4)) {
      int c;
      c = 0;
      int exitg1;
      do {
        exitg1 = 0;
        if (c + 1 <= 301) {
          if (bevP[b_r + 233 * c] > 0.5) {
            double wm;
            int s;
            int wm_tmp;
            s = c + 1;
            while ((c + 1 <= 301) && (bevP[b_r + 233 * c] > 0.5)) {
              c++;
            }
            wm_tmp = c - s;
            wm = (static_cast<double>(wm_tmp) + 1.0) * 0.02;
            //  연속 구간 s..t 와 실제 폭(m)
            if ((wm >= 0.03) && (wm <= 0.45) && (nPts < 512.0)) {
              double Yn;
              boolean_T guard1;
              wm = 0.0;
              for (int j{0}; j <= wm_tmp; j++) {
                wm += bevP[b_r + 233 * ((s + j) - 1)];
              }
              Yn = 3.0 - (static_cast<double>(s + c) / 2.0 - 1.0) * 0.02;
              guard1 = false;
              if (nPts > 0.0) {
                s = static_cast<int>(nPts);
                if (pts[s - 1] == X) {
                  double d;
                  d = pts[s + 511];
                  if (std::abs(Yn - d) < 0.35) {
                    //  (12-06 수정 1) 같은 행에서 바로 옆(Merge 안) 선분 = 한
                    //  선이 두 줄로 잡힌 것 (연석 위·아래 모서리)
                    if (std::abs(Yn) > std::abs(d)) {
                      pts[s + 511] = Yn;
                      pw[s - 1] = wm / (static_cast<double>(wm_tmp) + 1.0);
                    }
                    //    → 점 하나만: 차량 축에서 먼 쪽 (가까이서 남는 줄과
                    //    이어지게)
                  } else {
                    guard1 = true;
                  }
                } else {
                  guard1 = true;
                }
              } else {
                guard1 = true;
              }
              if (guard1) {
                nPts++;
                s = static_cast<int>(nPts);
                pts[s - 1] = X;
                pts[s + 511] = Yn;
                pw[s - 1] = wm / (static_cast<double>(wm_tmp) + 1.0);
              }
            }
          } else {
            c++;
          }
        } else {
          exitg1 = 1;
        }
      } while (exitg1 == 0);
    }
  }
  return nPts;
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
//    차선이라도 인라이어 경계의 아주 작은 차이가 날 수 있음). 2026-12-06 수정 1
//    (라인 셀렉션 오류): 연석이 두 줄(위·아래 모서리, 약 0.2 m 간격)로 잡히면
//    RANSAC·3차 피팅이 두 줄을 섞어 기울기·곡률 검사에서 떨어져 후보가 안
//    나왔음
//      → ② 후보 점에서 같은 행의 Merge(0.35 m) 안 두 선분은 점 하나(차량 축에서
//      먼 쪽)로, ③-c 3차가 검사에서 떨어지면 직선으로 다시 검사. 원본은
//      ../00_백업_원본/m파일/lane_cand.m
//    2026-12-06: cfg H 0.98 → 1.2 (실차 생성 코드를 만들 때 값과 같게. 0.98 로
//    생성하면 MATLAB Coder 가 영상 세로 범위 검사를 지워서 1.1 m 실행 때 범위
//    밖을 읽음).
//      실제 높이·피치는 생성 C++ 의 lane_cand_set_camera 로 정함
//      (02_생성코드/patch_cand_camera.py)
//    설정은 맨 아래 cfg_() 상수. 입력 확률맵은 모델 출력(0~1). 신경망 추론은 이
//    파일에 포함하지 않음.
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
  double b_X[2048];
  double b_pts[1024];
  double pts[1024];
  double Y[512];
  double b_m[512];
  double left[512];
  double list[512];
  double pw[512];
  double y[512];
  double L[72];
  double b_L[72];
  double y3[8];
  double dv[2];
  double bv;
  double nPts;
  int alive;
  int m;
  int n;
  int ni;
  signed char best_tmp[512];
  boolean_T bestI[512];
  boolean_T inl[512];
  boolean_T used[8];
  if (!isInitialized_lane_cand) {
    lane_cand_initialize();
  }
  //  ================================================================ 전체 한
  //  번에
  bev_(varargin_1, bevP);
  nPts = points_(bevP, pts, pw);
  for (int i{0}; i < 512; i++) {
    left[i] = 1.0;
  }
  alive = 1;
  for (int k{0}; k < 8; k++) {
    __m128d r;
    double X[512];
    double c[4];
    double s[4];
    double b_c[2];
    double d;
    double d1;
    double d2;
    double d3;
    double hi;
    double lo;
    int ok;
    boolean_T vm[512];
    boolean_T valid;
    //  ================================================================ ③-a
    //  순차 RANSAC (k번째 차선의 인라이어 집합)
    std::memset(&best_tmp[0], 0, 512U * sizeof(signed char));
    ok = 0;
    if (alive > 0) {
      alive = 0;
      for (int i{0}; i < 512; i++) {
        list[i] = 1.0;
        X[i] = 0.0;
        Y[i] = 0.0;
      }
      //  아직 안 쓴 점만 앞에서부터 모음 (뒤쪽은 자리 채움)
      n = static_cast<int>(nPts);
      for (int i{0}; i < n; i++) {
        if (left[i] > 0.0) {
          alive++;
          list[alive - 1] = static_cast<double>(i) + 1.0;
          X[alive - 1] = pts[i];
          Y[alive - 1] = pts[i + 512];
        }
      }
      if (alive >= 12) {
        m = 0;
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
          for (int i{0}; i < 4; i++) {
            //  서로 다른 점 4개 뽑기
            valid = true;
            while (valid) {
              lo = coder::b_mod(1.664525E+6 * lo + 1.013904223E+9);
              s[i] =
                  std::floor(lo / 4.294967296E+9 * static_cast<double>(alive)) +
                  1.0;
              valid = false;
              for (int z{0}; z < i; z++) {
                valid = ((s[z] == s[i]) || valid);
              }
            }
            xs[i] = X[static_cast<int>(s[i]) - 1];
          }
          if (!(coder::internal::maximum(xs) - coder::internal::minimum(xs) <
                1.0)) {
            boolean_T b_bv[4];
            c[0] = Y[static_cast<int>(s[0]) - 1];
            varargout_3[0] = rt_powd_snf(xs[0], 3.0);
            bv = X[static_cast<short>(s[0]) - 1];
            varargout_3[4] = bv * bv;
            varargout_3[8] = xs[0];
            varargout_3[12] = 1.0;
            c[1] = Y[static_cast<int>(s[1]) - 1];
            varargout_3[1] = rt_powd_snf(xs[1], 3.0);
            bv = X[static_cast<short>(s[1]) - 1];
            varargout_3[5] = bv * bv;
            varargout_3[9] = xs[1];
            varargout_3[13] = 1.0;
            c[2] = Y[static_cast<int>(s[2]) - 1];
            varargout_3[2] = rt_powd_snf(xs[2], 3.0);
            bv = X[static_cast<short>(s[2]) - 1];
            varargout_3[6] = bv * bv;
            varargout_3[10] = xs[2];
            varargout_3[14] = 1.0;
            c[3] = Y[static_cast<int>(s[3]) - 1];
            varargout_3[3] = rt_powd_snf(xs[3], 3.0);
            bv = X[static_cast<short>(s[3]) - 1];
            varargout_3[7] = bv * bv;
            varargout_3[11] = xs[3];
            varargout_3[15] = 1.0;
            coder::mldivide(varargout_3, c);
            b_bv[0] = (std::isinf(c[0]) || std::isnan(c[0]));
            b_bv[1] = (std::isinf(c[1]) || std::isnan(c[1]));
            b_bv[2] = (std::isinf(c[2]) || std::isnan(c[2]));
            b_bv[3] = (std::isinf(c[3]) || std::isnan(c[3]));
            if (!coder::any(b_bv)) {
              bv = c[0];
              d = c[1];
              d3 = c[2];
              d1 = c[3];
              for (int i{0}; i < 512; i++) {
                d2 = X[i];
                inl[i] = ((std::abs((((bv * d2 + d) * d2 + d3) * d2 + d1) -
                                    Y[i]) < 0.12) &&
                          vm[i]);
              }
              ni = coder::intnnz(inl);
              if (ni > m) {
                m = ni;
                std::copy(&inl[0], &inl[512], &bestI[0]);
              }
            }
          }
        }
        if (m >= 12) {
          n = 0;
          while (n < 2) {
            //  재적합: 인라이어로 다시 맞추고 인라이어 다시 고르기
            for (int i{0}; i < 512; i++) {
              b_m[i] = bestI[i];
              bv = X[i];
              b_X[i] = rt_powd_snf(bv, 3.0);
              b_X[i + 512] = bv * bv;
              b_X[i + 1024] = bv;
              b_X[i + 1536] = 1.0;
            }
            for (int i{0}; i < 4; i++) {
              for (int z{0}; z <= 510; z += 2) {
                m = z + (i << 9);
                _mm_storeu_pd(&b_X[m], _mm_mul_pd(_mm_loadu_pd(&b_X[m]),
                                                  _mm_loadu_pd(&b_m[z])));
              }
            }
            for (int i{0}; i <= 510; i += 2) {
              _mm_storeu_pd(&y[i], _mm_mul_pd(_mm_loadu_pd(&Y[i]),
                                              _mm_loadu_pd(&b_m[i])));
            }
            coder::mldivide(b_X, y, c);
            bv = c[0];
            d = c[1];
            d3 = c[2];
            d1 = c[3];
            for (int i{0}; i < 512; i++) {
              d2 = X[i];
              bestI[i] = ((std::abs((((bv * d2 + d) * d2 + d3) * d2 + d1) -
                                    Y[i]) < 0.12) &&
                          vm[i]);
            }
            if (coder::intnnz(bestI) < 5) {
              break;
            } else {
              n++;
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
    n = 0;
    if (ok > 0) {
      int iidx[512];
      for (int i{0}; i < 512; i++) {
        list[i] = pts[i];
        if (best_tmp[i] <= 0) {
          list[i] = rtInf;
        }
      }
      coder::internal::sort(list, iidx);
      //  고른 점의 X 를 오름차순으로 (앞 m개가 유효)
      for (int i{0}; i < 512; i++) {
        X[i] = iidx[i];
        vm[i] = (best_tmp[i] > 0);
        Y[i] = 0.0;
      }
      m = coder::intnnz(vm);
      Y[0] = 1.0;
      n = m - 1;
      for (int i{0}; i < n; i++) {
        Y[i + 1] = Y[i] + static_cast<double>(list[i + 1] - list[i] > 1.5);
      }
      bv = Y[m - 1];
      if (bv > 1.0) {
        unsigned int mk;
        //  점 사이 간격이 MaxGap 을 넘는 곳에서 조각내고, 가장 큰 조각과 점 5개
        //  이상 조각만 남김
        std::memset(&list[0], 0, 512U * sizeof(double));
        for (int i{0}; i < m; i++) {
          n = static_cast<int>(Y[i]) - 1;
          list[n]++;
        }
        mk = 1U;
        ni = static_cast<int>(bv - 1.0);
        for (int i{0}; i < ni; i++) {
          if (list[i + 1] > list[static_cast<int>(mk) - 1]) {
            mk = static_cast<unsigned int>(i) + 2U;
          }
        }
        std::memset(&best_tmp[0], 0, 512U * sizeof(signed char));
        for (int i{0}; i < m; i++) {
          bv = Y[i];
          if ((bv == mk) || (list[static_cast<int>(bv) - 1] >= 5.0)) {
            best_tmp[static_cast<int>(X[i]) - 1] = 1;
          }
        }
      }
      lo = rtInf;
      hi = rtMinusInf;
      for (int i{0}; i < 512; i++) {
        n = (best_tmp[i] > 0);
        list[i] = n;
        if (n > 0) {
          bv = pts[i];
          lo = std::fmin(lo, bv);
          hi = std::fmax(hi, bv);
        }
      }
      n = coder::b_intnnz(list);
      if (hi - lo < 1.8) {
        for (int i{0}; i < 512; i++) {
          b_pts[i] = pts[i];
          b_pts[i + 512] = 1.0;
        }
        for (int i{0}; i < 2; i++) {
          for (int z{0}; z <= 510; z += 2) {
            m = z + (i << 9);
            _mm_storeu_pd(&b_pts[m], _mm_mul_pd(_mm_loadu_pd(&b_pts[m]),
                                                _mm_loadu_pd(&list[z])));
          }
        }
        for (int i{0}; i <= 510; i += 2) {
          _mm_storeu_pd(&y[i], _mm_mul_pd(_mm_loadu_pd(&pts[i + 512]),
                                          _mm_loadu_pd(&list[i])));
        }
        coder::b_mldivide(b_pts, y, b_c);
        s[0] = b_c[1];
        s[1] = b_c[0];
        s[2] = 0.0;
        s[3] = 0.0;
        //  직선 (a0 = 절편, a1 = 기울기)
      } else {
        for (int i{0}; i <= 510; i += 2) {
          r = _mm_loadu_pd(&pts[i]);
          dv[0] = rt_powd_snf(pts[i], 3.0);
          dv[1] = rt_powd_snf(pts[i + 1], 3.0);
          _mm_storeu_pd(&b_X[i], _mm_loadu_pd(&dv[0]));
          _mm_storeu_pd(&b_X[i + 512], _mm_mul_pd(r, r));
          _mm_storeu_pd(&b_X[i + 1024], r);
          _mm_storeu_pd(&b_X[i + 1536], _mm_set1_pd(1.0));
        }
        for (int i{0}; i < 4; i++) {
          for (int z{0}; z <= 510; z += 2) {
            m = z + (i << 9);
            _mm_storeu_pd(&b_X[m], _mm_mul_pd(_mm_loadu_pd(&b_X[m]),
                                              _mm_loadu_pd(&list[z])));
          }
        }
        for (int i{0}; i <= 510; i += 2) {
          _mm_storeu_pd(&y[i], _mm_mul_pd(_mm_loadu_pd(&pts[i + 512]),
                                          _mm_loadu_pd(&list[i])));
        }
        coder::mldivide(b_X, y, c);
        s[0] = c[3];
        s[1] = c[2];
        s[2] = c[1];
        s[3] = c[0];
      }
    }
    //  ================================================================ ③-c
    //  검증 + 주변 점 제거
    for (int i{0}; i < 9; i++) {
      L[k + (i << 3)] = 0.0;
    }
    if (ok > 0) {
      //  이 선에 쓴 점은 다음 차선 후보에서 제외 (검증 통과 여부와 무관)
      d = s[3];
      d1 = s[2];
      d2 = s[1];
      d3 = s[0];
      for (int i{0}; i < 512; i++) {
        valid = (best_tmp[i] > 0);
        vm[i] = valid;
        if (valid) {
          left[i] = 0.0;
        }
        bv = pts[i];
        bv = ((d * bv + d1) * bv + d2) * bv + d3;
        list[i] = bv;
        bv = (bv - pts[i + 512]) * static_cast<double>(valid);
        y[i] = bv * bv;
      }
      d3 = hi - lo;
      if ((d3 >= 1.0) && (n >= 12) && (std::abs(s[1]) < 0.8) &&
          (std::abs(s[2]) < 0.15)) {
        bv = y[0];
        for (int i{0}; i < 511; i++) {
          bv += y[i + 1];
        }
        if (std::sqrt(bv / static_cast<double>(n)) < 0.12) {
          valid = true;
        } else {
          valid = false;
        }
      } else {
        valid = false;
      }
      if (!valid && (d3 >= 1.0) && (n >= 12) && (s[2] != 0.0)) {
        //  (12-06 수정 1) 3차가 기울기·곡률·잔차 검사에서 떨어지면 직선으로
        //  다시 맞춰 한 번 더 검사
        for (int i{0}; i < 512; i++) {
          b_m[i] = vm[i];
          b_pts[i] = pts[i];
          b_pts[i + 512] = 1.0;
        }
        for (int i{0}; i < 2; i++) {
          for (int z{0}; z <= 510; z += 2) {
            ni = z + (i << 9);
            _mm_storeu_pd(&b_pts[ni], _mm_mul_pd(_mm_loadu_pd(&b_pts[ni]),
                                                 _mm_loadu_pd(&b_m[z])));
          }
        }
        for (int i{0}; i <= 510; i += 2) {
          _mm_storeu_pd(&y[i], _mm_mul_pd(_mm_loadu_pd(&pts[i + 512]),
                                          _mm_loadu_pd(&b_m[i])));
        }
        coder::b_mldivide(b_pts, y, b_c);
        s[0] = b_c[1];
        s[1] = b_c[0];
        s[2] = 0.0;
        s[3] = 0.0;
        //    (3~7 m 짧은 구간의 3차는 조금만 휘어도 X=0 쪽 기울기가 커짐)
        bv = b_c[0];
        d = b_c[1];
        for (int i{0}; i <= 510; i += 2) {
          r = _mm_add_pd(_mm_mul_pd(_mm_set1_pd(bv), _mm_loadu_pd(&pts[i])),
                         _mm_set1_pd(d));
          _mm_storeu_pd(&list[i], r);
          r = _mm_mul_pd(_mm_sub_pd(r, _mm_loadu_pd(&pts[i + 512])),
                         _mm_loadu_pd(&b_m[i]));
          _mm_storeu_pd(&b_m[i], r);
          _mm_storeu_pd(&y[i], _mm_mul_pd(r, r));
        }
        if (std::abs(b_c[0]) < 0.8) {
          bv = y[0];
          for (int i{0}; i < 511; i++) {
            bv += y[i + 1];
          }
          if (std::sqrt(bv / static_cast<double>(n)) < 0.12) {
            valid = true;
          } else {
            valid = false;
          }
        } else {
          valid = false;
        }
      }
      if (valid) {
        for (int i{0}; i < 512; i++) {
          b_m[i] = pw[i] * static_cast<double>(vm[i]);
        }
        bv = b_m[0];
        for (int i{0}; i < 511; i++) {
          bv += b_m[i + 1];
        }
        L[k] = 1.0;
        L[k + 8] = s[0];
        L[k + 16] = s[1];
        L[k + 24] = s[2];
        L[k + 32] = s[3];
        L[k + 40] = lo;
        L[k + 48] = hi;
        L[k + 56] = bv / static_cast<double>(n) * std::fmin(1.0, d3 / 8.0);
        L[k + 64] = n;
        for (int i{0}; i < 512; i++) {
          bv = list[i] - pts[i + 512];
          list[i] = bv;
          d = pts[i];
          if ((std::abs(bv) < 0.5) && (d >= lo - 1.0) && (d <= hi + 1.0)) {
            left[i] = 0.0;
          }
        }
      }
    }
  }
  //  ================================================================ ④
  //  정렬해서 후보 목록으로
  for (int i{0}; i < 9; i++) {
    n = i << 3;
    b_L[n] = L[n];
    b_L[n + 1] = L[n + 1];
    b_L[n + 2] = L[n + 2];
    b_L[n + 3] = L[n + 3];
    b_L[n + 4] = L[n + 4];
    b_L[n + 5] = L[n + 5];
    b_L[n + 6] = L[n + 6];
    b_L[n + 7] = L[n + 7];
  }
  m = -1;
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
  n = 0;
  while (n < 8) {
    ni = -1;
    bv = rtMinusInf;
    for (int i{0}; i < 8; i++) {
      if ((b_L[i] > 0.0) && !used[i] && (y3[i] > bv)) {
        bv = y3[i];
        ni = i;
      }
    }
    if (ni + 1 == 0) {
      break;
    } else {
      used[ni] = true;
      m++;
      varargout_2[m] = b_L[ni + 8];
      varargout_2[m + 8] = b_L[ni + 16];
      varargout_2[m + 16] = b_L[ni + 24];
      varargout_2[m + 24] = b_L[ni + 32];
      varargout_3[m] = b_L[ni + 40];
      varargout_3[m + 8] = b_L[ni + 48];
      varargout_4[m] = b_L[ni + 56];
      n++;
    }
  }
  *varargout_1 = m + 1;
}

//
// File trailer for lane_cand.cpp
//
// [EOF]
//
