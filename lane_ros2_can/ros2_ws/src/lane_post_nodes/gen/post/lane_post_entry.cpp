//
// Academic License - for use in teaching, academic research, and meeting
// course requirements at degree granting institutions only.  Not for
// government, commercial, or other organizational use.
// File: lane_post_entry.cpp
//
// MATLAB Coder version            : 26.1
// C/C++ source code generated on  : 26-Nov-2026 22:59:22
//

// Include Files
#include "lane_post_entry.h"
#include "allOrAny.h"
#include "lane_filter_step_cg.h"
#include "lane_post_entry_data.h"
#include "lane_post_entry_initialize.h"
#include "lane_post_entry_internal_types.h"
#include "lane_post_entry_types.h"
#include "mldivide.h"
#include "rt_nonfinite.h"
#include <cmath>
#include <cstring>
#include <emmintrin.h>

// Type Definitions
struct b_struct_T {
  double lastC[4];
  double age;
  boolean_T have;
  double prevPath[4];
  boolean_T prevOk;
  double noneAge;
  boolean_T fb;
};

struct c_struct_T {
  struct_T lane;
  b_struct_T path;
};

struct d_struct_T {
  double ShapePastVisible[3];
};

struct e_struct_T {
  double SlewX[3];
};

struct f_struct_T {
  d_struct_T lane;
  e_struct_T path;
};

// Variable Definitions
static boolean_T S_not_empty;

static boolean_T nBothX_not_empty;

// Function Declarations
static double rt_powd_snf(double u0, double u1);

// Function Definitions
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
// LANE_POST_ENTRY  MATLAB Coder 진입점. 프레임 하나의 T7 출력 -> 좌/우 차선
// C0~C3 후처리 -> 중앙선 -> 진행 경로 (+ 종합 상태 status).
//    lane_post_step_cg 와 같은 계산이지만, 상태(S)와 설정(P)을 함수
//    안(persistent)에 두어 호출 쪽이 상태를 들고 다니지 않아도 된다. 인자는
//    모두 double 스칼라 또는 1x4 배열(reset 만 logical)이고 출력은 고정 크기
//    구조체라서, C/C++ 로 만들었을 때 인터페이스가 단순하다. Coder 가 지원하는
//    문법만 쓴다: persistent 변수, 고정 크기 struct, if/for, 기존 *_cg 함수
//    호출. (table·string·cell·containers.Map·파일 입출력·동적 필드 이름 없음)
//
//  입력 (T7 출력 변수명과 같은 이름)
//    frame  프레임 번호                 dtIn  실제 프레임 간격(초, 모르면 NaN
//    -> 프레임 번호 차이 / FPS) srcL, srcR  T7 차선 출처 코드: 1 실제
//    검출(measured/fused) · 2 추정(predicted) · 0 그 외(virtual·없음) tl, tr
//    1x4  T7 왼쪽/오른쪽 [C0 C1 C2 C3] (없으면 NaN)       W  T7 차로 폭(m,
//    없으면 NaN) speed (m/s), yaw (rad/s)  자차 운동(없으면 NaN) reset  true 면
//    상태를 처음 값으로 되돌리고 이번 프레임부터 시작 (처음 호출 때도 자동
//    초기화)
//  출력 out  lane_post_step_cg 의 out 과 같은 필드 (left, right, statusL/R,
//  scoreL/R, dt, center, centerState, centerScore, centerValid,
//            path, pathRaw, pathState, pathAge, pathXMax, pathValid, pathCat,
//            slewed, c0lim) + status
//    status  종합 상태 (2026-11-26 추가). 생성 코드에서 문자열을 쓰지 않으려고
//    숫자 코드로 낸다 -> ROS2 노드가 글자로 바꿔 발행.
//            1 "Good"   : 왼쪽·오른쪽 상태가 모두 H 또는 L
//            2 "Normal" : 한쪽이라도 가상 차선(V_H 또는 V_L)
//            3 "Bad"    : 왼쪽·오른쪽이 모두 X 인 프레임이 3프레임 이상 연속
//            (연속 = 이 함수를 부른 프레임 순서대로) 2 "Normal" : 그 밖 (한쪽만
//            X, 또는 양쪽 X 가 아직 1~2프레임째) (statusL/R 코드: 0 X · 1 H · 2
//            L · 3 V_H · 4 V_L)
//
// Arguments    : double frame
//                double dtIn
//                double srcL
//                double srcR
//                const double tl[4]
//                const double tr[4]
//                double W
//                double speed
//                double yaw
//                boolean_T reset
//                struct0_T *out
// Return Type  : void
//
void lane_post_entry(double frame, double dtIn, double srcL, double srcR,
                     const double tl[4], const double tr[4], double W, double,
                     double, boolean_T reset, struct0_T *out)
{
  static c_struct_T S;
  static f_struct_T P;
  static double t0_lane_sS[6]{0.0, 0.0, 0.0, 0.0, 0.0, 0.0};
  static double nBothX;
  __m128d r;
  __m128d r1;
  __m128d r2;
  g_struct_T expl_temp;
  double d[4];
  double b_y0;
  double dt;
  double m;
  double po_pathAge;
  double po_pathXMax;
  double sc;
  int tmp_size[2];
  int po_c0lim;
  int po_pathCat;
  int po_slewed;
  int pst;
  int pv;
  int t0_lane_sS_tmp;
  signed char indicesForNan[12]{0, 0, 1, 0, 2, 0, 0, 1, 1, 1, 2, 1};
  boolean_T tmp_data[4];
  boolean_T b;
  boolean_T hl;
  boolean_T vL;
  boolean_T vR;
  if (!isInitialized_lane_post_entry) {
    lane_post_entry_initialize();
  }
  for (int j{0}; j < 6; j++) {
    t0_lane_sS_tmp = j << 1;
    t0_lane_sS[indicesForNan[t0_lane_sS_tmp + 1] +
               (indicesForNan[t0_lane_sS_tmp] << 1)] = rtNaN;
  }
  if (!S_not_empty || reset) {
    S.lane.xo[0] = rtNaN;
    S.lane.st[0] = 0.0;
    S.lane.sig[0] = 0.0;
    S.lane.rawPrev[0] = 3.0;
    S.lane.measPrev[0] = rtNaN;
    S.lane.xo[1] = rtNaN;
    S.lane.st[1] = 0.0;
    S.lane.sig[1] = 0.0;
    S.lane.rawPrev[1] = 3.0;
    S.lane.measPrev[1] = rtNaN;
    S.lane.v = 0.0;
    std::memset(&S.lane.Wh[0], 0, 20U * sizeof(double));
    S.lane.nW = 0.0;
    S.lane.seen = false;
    S.lane.fPrev = rtNaN;
    S.lane.rc[0] = 0.0;
    S.lane.cand[0] = rtNaN;
    S.lane.rej[0] = 0.0;
    S.lane.u[0] = 0.0;
    S.lane.vr[0] = 0.0;
    S.lane.rc[1] = 0.0;
    S.lane.cand[1] = rtNaN;
    S.lane.rej[1] = 0.0;
    S.lane.u[1] = 0.0;
    S.lane.vr[1] = 0.0;
    for (int j{0}; j < 6; j++) {
      S.lane.sS[j] = t0_lane_sS[j];
    }
    S.lane.sF = rtNaN;
    S.lane.sHold = 0.0;
    S.lane.sSt[0] = 0.0;
    S.lane.sUn[0] = rtInf;
    S.lane.sRc[0] = 0.0;
    S.lane.sSt[1] = 0.0;
    S.lane.sUn[1] = rtInf;
    S.lane.sRc[1] = 0.0;
    S.path.lastC[0] = rtNaN;
    S.path.lastC[1] = rtNaN;
    S.path.lastC[2] = rtNaN;
    S.path.lastC[3] = rtNaN;
    S.path.age = 0.0;
    S.path.have = false;
    S.path.prevPath[0] = rtNaN;
    S.path.prevPath[1] = rtNaN;
    S.path.prevPath[2] = rtNaN;
    S.path.prevPath[3] = rtNaN;
    S.path.prevOk = false;
    S.path.noneAge = 0.0;
    S.path.fb = false;
    S_not_empty = true;
    P.lane.ShapePastVisible[0] = 0.4;
    P.path.SlewX[0] = 3.5;
    P.lane.ShapePastVisible[1] = 0.7;
    P.path.SlewX[1] = 5.0;
    P.lane.ShapePastVisible[2] = 0.8;
    P.path.SlewX[2] = 7.0;
  }
  if (!nBothX_not_empty || reset) {
    nBothX = 0.0;
    nBothX_not_empty = true;
  }
  //  LANE_POST_STEP_CG  MATLAB Coder 통합 진입점. 프레임 하나의 T7 결과 ->
  //  좌/우 차선 C0~C3 후처리 -> 중앙선 -> 진행 경로.
  //    lane_filter_step_cg(좌/우 차선 후처리) -> lane_path_step_cg(중앙선 +
  //    진행 경로, 내부에서 lane_center_step_cg 호출)를 이어 붙인 것.
  //    표(table)·문자열·cell·containers.Map·파일 입출력을 쓰지 않고, 모든
  //    구조체 필드는 double/logical 고정 크기 배열이다.
  //  입력
  //    S  : lane_post_init_cg() 가 만든 상태 (호출마다 반환값을 다시 넣는다)
  //    in : 구조체 (모든 필드 double) -- T7 출력 변수명과 같은 이름
  //           frame  프레임 번호                      dtIn  실제 프레임
  //           간격(초, 모르면 NaN -> 프레임 번호 차이 / FPS) srcL, srcR  T7
  //           차선 출처 코드: 1 실제 검출(measured/fused) · 2 추정(predicted) ·
  //           0 그 외(virtual·없음) tl, tr  1x4  T7 왼쪽/오른쪽 [C0 C1 C2 C3]
  //           (없으면 NaN)        W  T7 차로 폭(m, 없으면 NaN) speed (m/s), yaw
  //           (rad/s)  자차 운동(없으면 NaN, 자차 운동 보정을 켰을 때만 사용)
  //    P  : lane_post_params_cg() 설정
  //  출력 out (구조체)
  //    left, right      1x4 최종 좌/우 차선 [C0 C1 C2 C3] (lost 면 NaN)
  //    statusL, statusR  상태 코드(0 X · 1 H · 2 L · 3 V_H · 4 V_L) scoreL,
  //    scoreR   차선 점수 0~10 (0 = lost)                           dt  이번
  //    프레임 간격(초) center           1x4 중앙선 [C0 C1 C2 C3] centerState  0
  //    lost · 1 both · 2 left_only · 3 right_only centerScore      중앙선 점수
  //    = min(좌, 우)                            centerValid  1 = H/H 이고 점수
  //    10 path             1x4 최종 진행 경로 [C0 C1 C2 C3] (없으면 NaN,
  //    직진이면 모두 0)    pathRaw  1x4 속도·시작점 제한 전 경로 pathState 0
  //    없음 · 1 유효 · 2 유지 · 3 직진 보정 · 4 H 차선 확정      pathAge  유지
  //    경과(초)       pathXMax  경로 유효 최대 X(m) pathValid        1 = 유효
  //    규칙(R2) 만족                               pathCat  1 H/H · 2 V_H · 3
  //    V_L · 4 L · 5 H 확정 · 0 유효 아님 slewed, c0lim    1 = 속도 제한 /
  //    시작점(C0) 제한이 걸림
  lane_filter_step_cg(S.lane, frame, dtIn, srcL, srcR, tl, tr, W,
                      P.lane.ShapePastVisible, expl_temp);
  //  LANE_PATH_STEP_CG  MATLAB Coder 진입점. 좌우 최종 차선(C0~C3, 점수,
  //  상태)에서 진행 경로를 만든다 = 유효한 중앙선, 유효하지 않으면 직전 유효
  //  중앙선을 P.HoldSec(2초) 동안 유지.
  //    중앙선 규칙(lane_center_step_cg): 단순 평균, 점수 min.  유효(11-15 확정
  //    R2) = 좌우 모두 상태가 {H, V_H, V_L} (P.AllowH/VH/VL/L 로 바꿈; 점수
  //    조건은 쓰지 않음).   자차 운동 보정은 기본 꺼짐 (입력 in.speed, in.yaw
  //    만 열어 둠).
  //  입력 in (모두 double): left, right (1x4 최종 [C0 C1 C2 C3], lost 면 NaN) ·
  //  scoreL, scoreR · W(T7 차로 폭) · statusL, statusR (0 X,1 H,2 L,3 V_H,4
  //  V_L)
  //                         dt (이전 프레임과의 간격 초, 모르면 NaN -> 1/FPS) ·
  //                         speed (m/s, 없으면 NaN) · yaw (rad/s, 없으면 NaN)
  //  출력 out: path 1x4 (진행 경로 [C0 C1 C2 C3], 없으면 NaN) · pathState (0
  //  없음, 1 유효, 2 유지, 3 직진 보정, 4 H 차선 확정) · pathAge (마지막 유효
  //  후 경과 초) · pathXMax (경로가 유효한 X 최댓값 m)
  //            pathRaw 1x4 (시작점·속도 제한 전 경로) · c0lim (1 = 시작점(C0)
  //            제한이 걸림) · slewed (1 = 속도 제한이 걸림) center 1x4 ·
  //            centerState (0 lost,1 both,2 left_only,3 right_only) ·
  //            centerScore · centerValid(H/H, 점수 10 기준) · pathValid(이
  //            함수의 유효 규칙) · pathCat (유효 범주: 1 H/H, 2 V_H 포함, 3 V_L
  //            포함, 4 L 포함, 5 H 차선 확정(직진 보정 후), 0 유효 아님)
  dt = expl_temp.dt;
  if (std::isnan(expl_temp.dt)) {
    dt = 0.2;
  }
  m = expl_temp.scoreL;
  b_y0 = expl_temp.scoreR;
  //  LANE_CENTER_STEP_CG  MATLAB Coder 진입점 함수. 최종 좌우 차선(C0~C3,
  //  점수)에서 진행 경로 추종용 중앙선을 만든다 (확정 설정: 단순 평균, 점수
  //  min, 유효 범위 3.5~7 m).
  //    lane_center.m 의 'avg' 와 같은 규칙. 상태가 필요 없는 프레임 단위
  //    함수(이전 프레임 정보를 쓰지 않음).
  //  입력 (모두 double)
  //    left, right : 1x4 최종 [C0 C1 C2 C3] (lost 면 4개 모두 NaN)      scoreL,
  //    scoreR : 차선 점수 0~10 (lost = 0)      W : T7 차로 폭(m) statusL,
  //    statusR : 왼쪽·오른쪽 상태 코드 (0 X, 1 H, 2 L, 3 V_H, 4 V_L)  -> 유효
  //    판단에 사용
  //  출력 out (구조체)
  //    center  1x4  중앙선 [C0 C1 C2 C3]  (양쪽 lost 면 NaN)
  //    state   0 lost · 1 both(양쪽 유효) · 2 left_only(왼쪽만) · 3
  //    right_only(오른쪽만) score   중앙선 점수 = min(왼쪽 점수, 오른쪽 점수).
  //    lost 차선의 점수는 0 이므로 한쪽만 유효한 프레임은 중앙선이 있어도 0 ->
  //    유무는 state 로 구분 xmin, xmax  중앙선을 쓰는 유효 X 범위(m): 3.5, 7
  //    valid   1 = 진행 경로로 사용 가능 (중앙선 점수 10 이고 좌우 모두 H), 0 =
  //    사용 안 함 (확정 규칙 11-14)
  tmp_size[1] = 4;
  tmp_data[0] = std::isnan(expl_temp.left[0]);
  tmp_data[1] = std::isnan(expl_temp.left[1]);
  tmp_data[2] = std::isnan(expl_temp.left[2]);
  tmp_data[3] = std::isnan(expl_temp.left[3]);
  vL = !coder::internal::vectorAny(tmp_data, tmp_size);
  tmp_size[1] = 4;
  tmp_data[0] = std::isnan(expl_temp.right[0]);
  out->center[0] = rtNaN;
  tmp_data[1] = std::isnan(expl_temp.right[1]);
  out->center[1] = rtNaN;
  tmp_data[2] = std::isnan(expl_temp.right[2]);
  out->center[2] = rtNaN;
  tmp_data[3] = std::isnan(expl_temp.right[3]);
  out->center[3] = rtNaN;
  vR = !coder::internal::vectorAny(tmp_data, tmp_size);
  t0_lane_sS_tmp = 0;
  if (vL && vR) {
    r = _mm_loadu_pd(&expl_temp.left[0]);
    r1 = _mm_loadu_pd(&expl_temp.right[0]);
    r2 = _mm_set1_pd(2.0);
    _mm_storeu_pd(&out->center[0], _mm_div_pd(_mm_add_pd(r, r1), r2));
    r = _mm_loadu_pd(&expl_temp.left[2]);
    r1 = _mm_loadu_pd(&expl_temp.right[2]);
    _mm_storeu_pd(&out->center[2], _mm_div_pd(_mm_add_pd(r, r1), r2));
    t0_lane_sS_tmp = 1;
  } else if (vL) {
    out->center[1] = expl_temp.left[1];
    out->center[2] = expl_temp.left[2];
    out->center[3] = expl_temp.left[3];
    out->center[0] = expl_temp.left[0] - W / 2.0;
    t0_lane_sS_tmp = 2;
  } else {
    if (vR) {
      out->center[1] = expl_temp.right[1];
      out->center[2] = expl_temp.right[2];
      out->center[3] = expl_temp.right[3];
      out->center[0] = expl_temp.right[0] + W / 2.0;
      t0_lane_sS_tmp = 3;
    }
    m = 0.0;
  }
  if (!vR) {
    b_y0 = 0.0;
  }
  sc = std::fmin(m, b_y0);
  if ((sc == 10.0) && (expl_temp.statusL == 1.0) &&
      (expl_temp.statusR == 1.0)) {
    b = true;
  } else {
    b = false;
  }
  out->path[0] = rtNaN;
  out->path[1] = rtNaN;
  out->path[2] = rtNaN;
  out->path[3] = rtNaN;
  pst = 0;
  po_pathXMax = rtNaN;
  po_pathAge = 0.0;
  pv = 0;
  po_pathCat = 0;
  if ((t0_lane_sS_tmp == 1) &&
      ((expl_temp.statusL == 1.0) || (expl_temp.statusL == 3.0) ||
       (expl_temp.statusL == 4.0)) &&
      ((expl_temp.statusR == 1.0) || (expl_temp.statusR == 3.0) ||
       (expl_temp.statusR == 4.0))) {
    //  상태 코드(0 X,1 H,2 L,3 V_H,4 V_L)가 유효로 인정되는 집합에 있는가
    //  상태 코드(0 X,1 H,2 L,3 V_H,4 V_L)가 유효로 인정되는 집합에 있는가
    pv = 1;
    po_pathCat = 1;
    if ((expl_temp.statusL == 3.0) || (expl_temp.statusR == 3.0)) {
      po_pathCat = 2;
    }
    if ((expl_temp.statusL == 4.0) || (expl_temp.statusR == 4.0)) {
      po_pathCat = 3;
    }
    if ((expl_temp.statusL == 2.0) || (expl_temp.statusR == 2.0)) {
      po_pathCat = 4;
    }
  }
  if ((expl_temp.statusL == 1.0) && vL) {
    hl = true;
  } else {
    hl = false;
  }
  //  직진 보정용: 왼쪽/오른쪽 차선이 실제 검출(H)인가
  if ((expl_temp.statusR == 1.0) && vR) {
    vL = true;
  } else {
    vL = false;
  }
  if (pv == 1) {
    pst = 1;
    po_pathXMax = 7.0;
    out->path[0] = out->center[0];
    S.path.lastC[0] = out->center[0];
    out->path[1] = out->center[1];
    S.path.lastC[1] = out->center[1];
    out->path[2] = out->center[2];
    S.path.lastC[2] = out->center[2];
    out->path[3] = out->center[3];
    S.path.lastC[3] = out->center[3];
    S.path.have = true;
    S.path.age = 0.0;
    S.path.noneAge = 0.0;
    S.path.fb = false;
  } else {
    boolean_T guard1;
    guard1 = false;
    if (S.path.have) {
      S.path.age += dt;
      po_pathAge = S.path.age;
      if (S.path.age <= 2.000000001) {
        po_pathXMax = 7.0;
        tmp_size[1] = 4;
        out->path[0] = S.path.lastC[0];
        tmp_data[0] = std::isnan(S.path.lastC[0]);
        out->path[1] = S.path.lastC[1];
        tmp_data[1] = std::isnan(S.path.lastC[1]);
        out->path[2] = S.path.lastC[2];
        tmp_data[2] = std::isnan(S.path.lastC[2]);
        out->path[3] = S.path.lastC[3];
        tmp_data[3] = std::isnan(S.path.lastC[3]);
        if (!coder::internal::vectorAny(tmp_data, tmp_size)) {
          pst = 2;
          S.path.noneAge = 0.0;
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
      //  유효 경로도 유지 경로도 없음
      S.path.noneAge += dt;
      if (S.path.fb || (S.path.noneAge >= 4.999999999)) {
        S.path.fb = true;
        //  직진 보정 모드: 유효 경로(R2)가 다시 나올 때까지
        po_pathAge = 0.0;
        po_pathXMax = 7.0;
        if (hl || vL) {
          //  한쪽 이상이 H -> 그 차선으로 경로 확정 (양쪽 H 면 평균, 한쪽만이면
          //  그 차선 ± W/2)
          if (hl && vL) {
            r = _mm_loadu_pd(&expl_temp.left[0]);
            r1 = _mm_loadu_pd(&expl_temp.right[0]);
            r2 = _mm_set1_pd(2.0);
            _mm_storeu_pd(&out->path[0], _mm_div_pd(_mm_add_pd(r, r1), r2));
            r = _mm_loadu_pd(&expl_temp.left[2]);
            r1 = _mm_loadu_pd(&expl_temp.right[2]);
            _mm_storeu_pd(&out->path[2], _mm_div_pd(_mm_add_pd(r, r1), r2));
          } else if (hl) {
            out->path[1] = expl_temp.left[1];
            out->path[2] = expl_temp.left[2];
            out->path[3] = expl_temp.left[3];
            out->path[0] = expl_temp.left[0] - W / 2.0;
          } else {
            out->path[1] = expl_temp.right[1];
            out->path[2] = expl_temp.right[2];
            out->path[3] = expl_temp.right[3];
            out->path[0] = expl_temp.right[0] + W / 2.0;
          }
          pst = 4;
          po_pathCat = 5;
          S.path.lastC[0] = out->path[0];
          S.path.lastC[1] = out->path[1];
          S.path.lastC[2] = out->path[2];
          S.path.lastC[3] = out->path[3];
          S.path.have = true;
          S.path.age = 0.0;
        } else {
          //  그 외에는 직진: Y = 0 (차량 중앙)
          out->path[0] = 0.0;
          out->path[1] = 0.0;
          out->path[2] = 0.0;
          out->path[3] = 0.0;
          pst = 3;
        }
      }
    }
  }
  out->pathRaw[0] = out->path[0];
  out->pathRaw[1] = out->path[1];
  out->pathRaw[2] = out->path[2];
  out->pathRaw[3] = out->path[3];
  po_slewed = 0;
  po_c0lim = 0;
  if (pst > 0) {
    //  시작점(C0) 제한: C0 변화 속도와 크기를 제한하고, X = SlewX(3.5, 5, 7
    //  m)에서는 원래 경로를 지나도록 C1~C3 를 다시 맞춤
    b_y0 = out->path[0];
    if (S.path.prevOk) {
      m = 0.25 * dt;
      b_y0 = std::fmin(std::fmax(out->path[0], S.path.prevPath[0] - m),
                       S.path.prevPath[0] + m);
    }
    b_y0 = std::fmin(std::fmax(b_y0, -1.75), 1.75);
    if (std::abs(b_y0 - out->path[0]) > 1.0E-12) {
      double dv[9];
      double c123[3];
      double yt_tmp[3];
      double b_d;
      m = P.path.SlewX[0] * P.path.SlewX[0];
      b_d = rt_powd_snf(P.path.SlewX[0], 3.0);
      dv[0] = P.path.SlewX[0];
      dv[3] = m;
      dv[6] = b_d;
      b_d = (((out->path[0] + P.path.SlewX[0] * out->path[1]) +
              out->path[2] * m) +
             out->path[3] * b_d) -
            b_y0;
      yt_tmp[0] = b_d;
      m = P.path.SlewX[1] * P.path.SlewX[1];
      b_d = rt_powd_snf(P.path.SlewX[1], 3.0);
      dv[1] = P.path.SlewX[1];
      dv[4] = m;
      dv[7] = b_d;
      b_d = (((out->path[0] + out->path[1] * P.path.SlewX[1]) +
              out->path[2] * m) +
             out->path[3] * b_d) -
            b_y0;
      yt_tmp[1] = b_d;
      m = P.path.SlewX[2] * P.path.SlewX[2];
      b_d = rt_powd_snf(P.path.SlewX[2], 3.0);
      dv[2] = P.path.SlewX[2];
      dv[5] = m;
      dv[8] = b_d;
      b_d = (((out->path[0] + out->path[1] * P.path.SlewX[2]) +
              out->path[2] * m) +
             out->path[3] * b_d) -
            b_y0;
      yt_tmp[2] = b_d;
      coder::mldivide(dv, yt_tmp, c123);
      out->path[0] = b_y0;
      out->path[1] = c123[0];
      out->path[2] = c123[1];
      out->path[3] = c123[2];
      po_c0lim = 1;
    }
  }
  //  속도 제한: 직전 프레임에 경로가 있었으면 연속 프레임 사이 변화를
  //  SlewRate*dt 로 제한
  if ((pst > 0) && S.path.prevOk) {
    r = _mm_loadu_pd(&out->path[0]);
    r1 = _mm_loadu_pd(&S.path.prevPath[0]);
    _mm_storeu_pd(&d[0], _mm_sub_pd(r, r1));
    r = _mm_loadu_pd(&out->path[2]);
    r1 = _mm_loadu_pd(&S.path.prevPath[2]);
    _mm_storeu_pd(&d[2], _mm_sub_pd(r, r1));
    m = std::fmax(
        std::fmax(
            std::fmax(0.0,
                      std::abs(((d[0] + P.path.SlewX[0] * d[1]) +
                                d[2] * (P.path.SlewX[0] * P.path.SlewX[0])) +
                               d[3] * rt_powd_snf(P.path.SlewX[0], 3.0))),
            std::abs(((d[0] + d[1] * P.path.SlewX[1]) +
                      d[2] * (P.path.SlewX[1] * P.path.SlewX[1])) +
                     d[3] * rt_powd_snf(P.path.SlewX[1], 3.0))),
        std::abs(((d[0] + d[1] * P.path.SlewX[2]) +
                  d[2] * (P.path.SlewX[2] * P.path.SlewX[2])) +
                 d[3] * rt_powd_snf(P.path.SlewX[2], 3.0)));
    if (m > dt) {
      r = _mm_loadu_pd(&d[0]);
      r1 = _mm_loadu_pd(&S.path.prevPath[0]);
      r2 = _mm_set1_pd(dt / m);
      _mm_storeu_pd(&out->path[0], _mm_add_pd(r1, _mm_mul_pd(r, r2)));
      r = _mm_loadu_pd(&d[2]);
      r1 = _mm_loadu_pd(&S.path.prevPath[2]);
      _mm_storeu_pd(&out->path[2], _mm_add_pd(r1, _mm_mul_pd(r, r2)));
      po_slewed = 1;
    }
  }
  if (pst > 0) {
    S.path.prevPath[0] = out->path[0];
    S.path.prevPath[1] = out->path[1];
    S.path.prevPath[2] = out->path[2];
    S.path.prevPath[3] = out->path[3];
    S.path.prevOk = true;
  } else {
    S.path.prevOk = false;
  }
  //  ---- 종합 상태 status
  if ((expl_temp.statusL == 0.0) && (expl_temp.statusR == 0.0)) {
    nBothX++;
  } else {
    nBothX = 0.0;
  }
  //  양쪽 X 연속 프레임 수
  if (((expl_temp.statusL == 1.0) || (expl_temp.statusL == 2.0)) &&
      ((expl_temp.statusR == 1.0) || (expl_temp.statusR == 2.0))) {
    out->status = 1.0;
    //  Good
  } else if ((expl_temp.statusL == 3.0) || (expl_temp.statusL == 4.0) ||
             (expl_temp.statusR == 3.0) || (expl_temp.statusR == 4.0)) {
    out->status = 2.0;
    //  Normal (가상 차선 있음)
  } else if (nBothX >= 3.0) {
    out->status = 3.0;
    //  Bad
  } else {
    out->status = 2.0;
    //  Normal (그 밖)
  }
  out->left[0] = expl_temp.left[0];
  out->right[0] = expl_temp.right[0];
  out->left[1] = expl_temp.left[1];
  out->right[1] = expl_temp.right[1];
  out->left[2] = expl_temp.left[2];
  out->right[2] = expl_temp.right[2];
  out->left[3] = expl_temp.left[3];
  out->right[3] = expl_temp.right[3];
  out->statusL = expl_temp.statusL;
  out->statusR = expl_temp.statusR;
  out->scoreL = expl_temp.scoreL;
  out->scoreR = expl_temp.scoreR;
  out->dt = expl_temp.dt;
  out->centerState = t0_lane_sS_tmp;
  out->centerScore = sc;
  out->centerValid = b;
  out->pathState = pst;
  out->pathAge = po_pathAge;
  out->pathXMax = po_pathXMax;
  out->pathValid = pv;
  out->pathCat = po_pathCat;
  out->slewed = po_slewed;
  out->c0lim = po_c0lim;
}

//
// Arguments    : void
// Return Type  : void
//
void lane_post_entry_init()
{
  nBothX_not_empty = false;
  S_not_empty = false;
}

//
// File trailer for lane_post_entry.cpp
//
// [EOF]
//
