function out = lane_post_entry(frame, dtIn, srcL, srcR, tl, tr, W, speed, yaw, reset, road)
%#codegen
% LANE_POST_ENTRY  MATLAB Coder 진입점. 프레임 하나의 T7 출력 -> 좌/우 차선 C0~C3 후처리 -> 중앙선 -> 진행 경로 (+ 종합 상태 status).
%   lane_post_step_cg 와 같은 계산이지만, 상태(S)와 설정(P)을 함수 안(persistent)에 두어 호출 쪽이 상태를 들고 다니지 않아도 된다.
%   인자는 모두 double 스칼라 또는 1x4 배열(reset 만 logical)이고 출력은 고정 크기 구조체라서, C/C++ 로 만들었을 때 인터페이스가 단순하다.
%   Coder 가 지원하는 문법만 쓴다: persistent 변수, 고정 크기 struct, if/for, 기존 *_cg 함수 호출. (table·string·cell·containers.Map·파일 입출력·동적 필드 이름 없음)
%
% 입력 (T7 출력 변수명과 같은 이름)
%   frame  프레임 번호                 dtIn  실제 프레임 간격(초, 모르면 NaN -> 프레임 번호 차이 / FPS)
%   srcL, srcR  T7 차선 출처 코드: 1 실제 검출(measured/fused) · 2 추정(predicted) · 0 그 외(virtual·없음)
%   tl, tr  1x4  T7 왼쪽/오른쪽 [C0 C1 C2 C3] (없으면 NaN)       W  T7 차로 폭(m, 없으면 NaN)
%   speed (m/s), yaw (rad/s)  자차 운동(없으면 NaN)
%   reset  true 면 상태를 처음 값으로 되돌리고 이번 프레임부터 시작 (처음 호출 때도 자동 초기화)
%   road   직선 0 · 곡선 1 (lane_road_mode_step 의 결과, 보일 때 과거 비중을 고름)
% 출력 out  lane_post_step_cg 의 out 과 같은 필드 (left, right, statusL/R, scoreL/R, dt, center, centerState, centerScore, centerValid,
%           path, pathRaw, pathState, pathAge, pathXMax, pathValid, pathCat, slewed, c0lim) + status
%   status  종합 상태 (2026-11-26 추가). 생성 코드에서 문자열을 쓰지 않으려고 숫자 코드로 낸다 -> ROS2 노드가 글자로 바꿔 발행.
%           1 "Good"   : 왼쪽·오른쪽 상태가 모두 H 또는 L
%           2 "Normal" : 한쪽이라도 가상 차선(V_H 또는 V_L)
%           3 "Bad"    : 왼쪽·오른쪽이 모두 X 인 프레임이 3프레임 이상 연속 (연속 = 이 함수를 부른 프레임 순서대로)
%           2 "Normal" : 그 밖 (한쪽만 X, 또는 양쪽 X 가 아직 1~2프레임째)
%           (statusL/R 코드: 0 X · 1 H · 2 L · 3 V_H · 4 V_L)
    persistent S P nBothX;
    if isempty(S) || reset
        S = lane_post_init_cg();
        P = lane_post_params_cg();
    end
    if isempty(nBothX) || reset, nBothX = 0; end
    in = struct('frame', frame, 'dtIn', dtIn, 'srcL', srcL, 'srcR', srcR, 'tl', tl, 'tr', tr, 'W', W, 'speed', speed, 'yaw', yaw, 'road', road);
    [S, po] = lane_post_step_cg(S, in, P);
    % ---- 종합 상태 status
    sL = po.statusL;  sR = po.statusR;
    if sL == 0 && sR == 0, nBothX = nBothX + 1; else, nBothX = 0; end    % 양쪽 X 연속 프레임 수
    if (sL == 1 || sL == 2) && (sR == 1 || sR == 2)
        status = 1;                                                         % Good
    elseif sL == 3 || sL == 4 || sR == 3 || sR == 4
        status = 2;                                                         % Normal (가상 차선 있음)
    elseif nBothX >= 3
        status = 3;                                                         % Bad
    else
        status = 2;                                                         % Normal (그 밖)
    end
    out = struct('left', po.left, 'right', po.right, 'statusL', po.statusL, 'statusR', po.statusR, 'scoreL', po.scoreL, 'scoreR', po.scoreR, 'dt', po.dt, ...
                 'center', po.center, 'centerState', po.centerState, 'centerScore', po.centerScore, 'centerValid', po.centerValid, ...
                 'path', po.path, 'pathRaw', po.pathRaw, 'pathState', po.pathState, 'pathAge', po.pathAge, 'pathXMax', po.pathXMax, ...
                 'pathValid', po.pathValid, 'pathCat', po.pathCat, 'slewed', po.slewed, 'c0lim', po.c0lim, 'status', status);
end
