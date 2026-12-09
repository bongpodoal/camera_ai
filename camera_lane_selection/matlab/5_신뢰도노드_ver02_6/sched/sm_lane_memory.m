function [S, Wk] = sm_lane_memory(S, Wk, in, P)
%#codegen
% [LaneOutput] 차선 상태 확정 뒤: 점수 내부값 기록, 다음 프레임 기억 갱신(W·v·회복), C1~C3 모양 필터, 좌/우 출력 정리, 중앙선 전이 조건(vL, vR).
    S.u = Wk.u;
    [S, Wk] = lp_update(S, Wk, P);
    [S, Wk] = lp_shape(S, Wk, in, P);
    Wk = lp_lanepack(Wk);
    Wk.vL = ~any(isnan(Wk.left));  Wk.vR = ~any(isnan(Wk.right));
end
