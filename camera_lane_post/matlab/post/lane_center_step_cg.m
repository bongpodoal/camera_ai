function out = lane_center_step_cg(left, right, scoreL, scoreR, W, statusL, statusR)
%#codegen
% LANE_CENTER_STEP_CG  MATLAB Coder 진입점 함수. 최종 좌우 차선(C0~C3, 점수)에서 진행 경로 추종용 중앙선을 만든다 (확정 설정: 단순 평균, 점수 min, 유효 범위 3.5~7 m).
%   lane_center.m 의 'avg' 와 같은 규칙. 상태가 필요 없는 프레임 단위 함수(이전 프레임 정보를 쓰지 않음).
% 입력 (모두 double)
%   left, right : 1x4 최종 [C0 C1 C2 C3] (lost 면 4개 모두 NaN)      scoreL, scoreR : 차선 점수 0~10 (lost = 0)      W : T7 차로 폭(m)
%   statusL, statusR : 왼쪽·오른쪽 상태 코드 (0 X, 1 H, 2 L, 3 V_H, 4 V_L)  -> 유효 판단에 사용
% 출력 out (구조체)
%   center  1x4  중앙선 [C0 C1 C2 C3]  (양쪽 lost 면 NaN)
%   state   0 lost · 1 both(양쪽 유효) · 2 left_only(왼쪽만) · 3 right_only(오른쪽만)
%   score   중앙선 점수 = min(왼쪽 점수, 오른쪽 점수). lost 차선의 점수는 0 이므로 한쪽만 유효한 프레임은 중앙선이 있어도 0 -> 유무는 state 로 구분
%   xmin, xmax  중앙선을 쓰는 유효 X 범위(m): 3.5, 7
%   valid   1 = 진행 경로로 사용 가능 (중앙선 점수 10 이고 좌우 모두 H), 0 = 사용 안 함 (확정 규칙 11-14)
    vL = ~any(isnan(left));
    vR = ~any(isnan(right));
    c = nan(1, 4);
    state = 0;
    if vL && vR
        c = (left + right) / 2;
        state = 1;
    elseif vL
        c = left;
        c(1) = left(1) - W / 2;
        state = 2;
    elseif vR
        c = right;
        c(1) = right(1) + W / 2;
        state = 3;
    end
    sL = scoreL;  if ~vL, sL = 0; end
    sR = scoreR;  if ~vR, sR = 0; end
    out.center = c;
    out.state = state;
    sc = min(sL, sR);
    out.score = sc;
    out.xmin = 3.5;
    out.xmax = 7;
    out.valid = double(sc == 10 && statusL == 1 && statusR == 1);
end
