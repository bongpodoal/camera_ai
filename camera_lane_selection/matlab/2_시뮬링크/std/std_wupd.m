function [W, Wh, nW] = std_wupd(W, Wm, Wh, nW, CL, CR, Sv, Wprev, cfg) %#ok<INUSD,INUSL>
%#codegen
% [12-07] 차로 폭 단순화: 양쪽 선이 모두 실측인 프레임이 5프레임 이상 연속이면 최근 5프레임 폭 평균으로 W 갱신
%   (신뢰도·길이·폭 범위 조건 없음). Wh(1:5) = 최근 폭, Wh(20) = 연속 프레임 수 (끊기면 std_fuse_state 가 0 으로)
    run = Wh(20) + 1; Wh(20) = run; Wh(1:4) = Wh(2:5); Wh(5) = Wm;
    if run >= 5, W = mean(Wh(1:5)); nW = max(nW, cfg.WMinN); Wh(18) = 1; end   % Wh(18) = 1: 이번 프레임에 W 갱신 (폭 초기화 카운터용)
end
