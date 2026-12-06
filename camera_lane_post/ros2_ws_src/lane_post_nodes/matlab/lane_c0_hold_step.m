function [out, flag] = lane_c0_hold_step(side, mode, in, c0Thresh, nHold)
% 2026-12-02 직선 구간 C0 안정화 (스테이트머신 출력 후보정 2). side 1 = L1, 2 = R1. C++ 구현: lane_postcorr.hpp C0HoldStep
%   직선(mode 0): 유지 차선 출력. 새 C0 가 유지 차선과 c0Thresh(0.3 m) 이상 다른 프레임이 nHold(3) 연속 → 갱신.
%   곡선(mode 1): 적용 안 함(입력 그대로, 유지 차선도 입력으로 맞춤). 입력 NaN: 출력 NaN, 유지 차선 기억, 연속 횟수 0.
%   flag: 0 입력 그대로 · 1 유지 차선 출력 · 2 이번에 갱신
if nargin < 4 || isempty(c0Thresh), c0Thresh = 0.3; end
if nargin < 5 || isempty(nHold), nHold = 3; end
persistent H have nBig
if isempty(H), H = nan(2, 4); have = false(2, 1); nBig = zeros(2, 1); end
in = in(:).';
if any(~isfinite(in)), out = in; nBig(side) = 0; flag = 0; return; end
if mode ~= 0 || ~have(side)
    H(side, :) = in; have(side) = true; nBig(side) = 0; out = in; flag = 0; return;
end
if abs(in(1) - H(side, 1)) >= c0Thresh
    nBig(side) = nBig(side) + 1;
    if nBig(side) >= nHold, H(side, :) = in; nBig(side) = 0; out = in; flag = 2; return; end
else
    nBig(side) = 0;
end
out = H(side, :); flag = 1;
end
