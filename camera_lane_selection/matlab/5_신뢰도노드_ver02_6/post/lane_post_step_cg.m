function [S, out] = lane_post_step_cg(S, in, P)
%#codegen
% LANE_POST_STEP_CG  MATLAB Coder 통합 진입점. 프레임 하나의 T7 결과 -> 좌/우 차선 C0~C3 후처리 -> 중앙선 -> 진행 경로.
%   lane_filter_step_cg(좌/우 차선 후처리) -> lane_path_step_cg(중앙선 + 진행 경로, 내부에서 lane_center_step_cg 호출)를 이어 붙인 것.
%   표(table)·문자열·cell·containers.Map·파일 입출력을 쓰지 않고, 모든 구조체 필드는 double/logical 고정 크기 배열이다.
%
% 입력
%   S  : lane_post_init_cg() 가 만든 상태 (호출마다 반환값을 다시 넣는다)
%   in : 구조체 (모든 필드 double) -- T7 출력 변수명과 같은 이름
%          frame  프레임 번호                      dtIn  실제 프레임 간격(초, 모르면 NaN -> 프레임 번호 차이 / FPS)
%          srcL, srcR  T7 차선 출처 코드: 1 실제 검출(measured/fused) · 2 추정(predicted) · 0 그 외(virtual·없음)
%          tl, tr  1x4  T7 왼쪽/오른쪽 [C0 C1 C2 C3] (없으면 NaN)        W  T7 차로 폭(m, 없으면 NaN)
%          road   직선 0 · 곡선 1 (보일 때 과거 비중을 고름)
%          speed (m/s), yaw (rad/s)  자차 운동(없으면 NaN, 자차 운동 보정을 켰을 때만 사용)
%   P  : lane_post_params_cg() 설정
% 출력 out (구조체)
%   left, right      1x4 최종 좌/우 차선 [C0 C1 C2 C3] (lost 면 NaN)     statusL, statusR  상태 코드(0 X · 1 H · 2 L · 3 V_H · 4 V_L)
%   scoreL, scoreR   차선 점수 0~10 (0 = lost)                           dt  이번 프레임 간격(초)
%   center           1x4 중앙선 [C0 C1 C2 C3]                            centerState  0 lost · 1 both · 2 left_only · 3 right_only
%   centerScore      중앙선 점수 = min(좌, 우)                            centerValid  1 = H/H 이고 점수 10
%   path             1x4 최종 진행 경로 [C0 C1 C2 C3] (없으면 NaN, 직진이면 모두 0)    pathRaw  1x4 속도·시작점 제한 전 경로
%   pathState        0 없음 · 1 유효 · 2 유지 · 3 직진 보정 · 4 H 차선 확정      pathAge  유지 경과(초)       pathXMax  경로 유효 최대 X(m)
%   pathValid        1 = 유효 규칙(R2) 만족                               pathCat  1 H/H · 2 V_H · 3 V_L · 4 L · 5 H 확정 · 0 유효 아님
%   slewed, c0lim    1 = 속도 제한 / 시작점(C0) 제한이 걸림
    inF = struct('frame', in.frame, 'dtIn', in.dtIn, 'srcL', in.srcL, 'srcR', in.srcR, 'tl', in.tl, 'tr', in.tr, 'W', in.W, 'road', in.road);
    [S.lane, fo] = lane_filter_step_cg(S.lane, inF, P.lane);
    inP = struct('left', fo.left, 'right', fo.right, 'scoreL', fo.scoreL, 'scoreR', fo.scoreR, 'W', fo.W, ...
                 'statusL', fo.statusL, 'statusR', fo.statusR, 'dt', fo.dt, 'speed', in.speed, 'yaw', in.yaw);
    [S.path, po] = lane_path_step_cg(S.path, inP, P.path);
    out.left = fo.left;            out.right = fo.right;
    out.statusL = fo.statusL;      out.statusR = fo.statusR;
    out.scoreL = fo.scoreL;        out.scoreR = fo.scoreR;
    out.dt = fo.dt;
    out.center = po.center;        out.centerState = po.centerState;
    out.centerScore = po.centerScore;  out.centerValid = po.centerValid;
    out.path = po.path;            out.pathRaw = po.pathRaw;
    out.pathState = po.pathState;  out.pathAge = po.pathAge;  out.pathXMax = po.pathXMax;
    out.pathValid = po.pathValid;  out.pathCat = po.pathCat;
    out.slewed = po.slewed;        out.c0lim = po.c0lim;
end
