function [mode, c1Used] = lane_road_mode_step(srcL, tl, srcR, tr, c1Thresh, nMode)
% 2026-12-02 직선/곡선 판정 (스테이트머신 출력 후보정 1). C++ 구현: lane_post_nodes/src/lane_postcorr.hpp (12-03 후처리 노드 입구로 옮김) RoadModeStep
%   측정(src 1)된 L1·R1 의 C1: 둘 다면 부호 같을 때만 평균, 하나면 그 값, 없음·부호 반대면 판정 안 함(연속 0, 모드 유지)
%   |C1| >= c1Thresh(0.07) nMode(5) 연속 → 곡선(1), |C1| < c1Thresh nMode 연속 → 직선(0). 시작: 직선.
if nargin < 5 || isempty(c1Thresh), c1Thresh = 0.07; end
if nargin < 6 || isempty(nMode), nMode = 5; end
persistent m nCurve nStraight
if isempty(m), m = 0; nCurve = 0; nStraight = 0; end
okL = srcL == 1 && isfinite(tl(2)); okR = srcR == 1 && isfinite(tr(2));
c1Used = NaN;
if okL && okR
    if sign(tl(2)) == sign(tr(2)) && tl(2) ~= 0, c1Used = (tl(2) + tr(2)) / 2; end
elseif okL, c1Used = tl(2);
elseif okR, c1Used = tr(2);
end
if isnan(c1Used)
    nCurve = 0; nStraight = 0;
elseif abs(c1Used) >= c1Thresh
    nCurve = nCurve + 1; nStraight = 0; if nCurve >= nMode, m = 1; end
else
    nStraight = nStraight + 1; nCurve = 0; if nStraight >= nMode, m = 0; end
end
mode = m;
end
