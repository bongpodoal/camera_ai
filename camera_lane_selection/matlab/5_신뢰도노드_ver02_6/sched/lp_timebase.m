function [S, Wk] = lp_timebase(S, Wk, in, P)
%#codegen
% [노드 TimeBase] 프레임 간격 Δt 결정 (dtIn 이 있으면 그 값, 없으면 번호 차이 / FPS). 처음·번호 역행·너무 많이 건너뜀이면 차선 필터 상태를 처음부터. S 는 S.lane.
    fPrev = S.fPrev;
    dt = 1 / P.FPS;
    if ~isnan(fPrev), dt = (Wk.f - fPrev) / P.FPS; end
    if ~isnan(in.dtIn), dt = in.dtIn; end
    if isnan(fPrev) || dt <= 0 || dt > P.MaxDt
        S.xo = nan(1, 2);  S.st = zeros(1, 2);  S.sig = zeros(1, 2);  S.rawPrev = 3 * ones(1, 2);  S.measPrev = nan(1, 2);  S.v = 0;
        S.nW = 0;  S.seen = false;  S.rc = zeros(1, 2);  S.cand = nan(1, 2);  S.rej = zeros(1, 2);  S.u = zeros(1, 2);  S.vr = zeros(1, 2);  dt = 1 / P.FPS;
    end
    Wk.dt = dt;
end
