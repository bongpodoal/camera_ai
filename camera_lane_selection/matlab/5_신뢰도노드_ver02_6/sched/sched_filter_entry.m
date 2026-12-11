function [left, right, statusL, statusR, scoreL, scoreR, dt, Wuse] = sched_filter_entry(f, srcL, srcR, tl, tr, W, road)
%#codegen
% SCHED_FILTER_ENTRY  Stateflow 상태기(LaneFilter 차트)와 같은 순서를 m 으로 쓴 것. codegen·MEX 확인용 진입점
%   입력: 프레임 번호, 좌우 출처, T7 선(4x1, 3.5 m 앞 좌표), T7 폭, 직선(0)/곡선(1).  출력: 후처리 좌우 선(4x1) · 상태 · 점수 · dt · 차로 폭
    persistent S P
    if isempty(S), S = lane_filter_init_cg(); P = sched_params(); end
    % 1) 추정과 전이 조건
    inb = lp_in_init();
    inb.frame = f; inb.srcL = srcL; inb.srcR = srcR; inb.tl = tl(:).'; inb.tr = tr(:).'; inb.W = W; inb.road = road;
    Wk = sm_work_init(); Wk.active = true;
    Wk = lp_intake(Wk, inb, P);
    [S, Wk] = lp_timebase(S, Wk, inb, P);
    [S, Wk] = lp_outlier(S, Wk, P);
    Wk = lp_estimate(S, Wk, inb, P);
    Wk = sm_lane_conditions(S, Wk, P);
    % 2) 좌우 상태기: 조건에 맞는 상태의 동작 실행
    for s = 1:2
        code = 0;
        if Wk.isH(s), code = 1; elseif Wk.isL(s), code = 2; elseif Wk.isVH(s), code = 3; elseif Wk.isVL(s), code = 4; end
        Wk = sm_lane_apply(S, Wk, P, s, code);
    end
    % 3) 기억 갱신 · C1~C3 필터 · 출력
    [S, Wk] = sm_lane_memory(S, Wk, inb, P);
    left = Wk.left(:); right = Wk.right(:);
    statusL = Wk.newSt(1); statusR = Wk.newSt(2);
    scoreL = Wk.scoreL; scoreR = Wk.scoreR;
    dt = Wk.dt; Wuse = Wk.Wuse;
end
