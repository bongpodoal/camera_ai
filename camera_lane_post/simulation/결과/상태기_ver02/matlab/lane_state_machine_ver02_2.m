function [st, tr, c] = lane_state_machine_ver02_2(score, valid, grp)
%LANE_STATE_MACHINE_VER02_2  상태기 ver02 2차 수정 (Python state_machine_ver02/lane_state_machine_ver02_2.py 의 P2 와 같은 규칙)
%   [st, tr, c] = lane_state_machine_ver02_2(score, valid, grp)
%   score : 조건 점수 그대로 (score_raw)  ·  c : 천천히 따라가는 신뢰도 (상태기가 쓰는 값)
%   st    : 1 Good · 2 Normal · 3 Bad
%   tr    : 0 없음 · 1 D1 Good→Normal · 2 D2 Normal→Bad · 3 U1 Bad→Normal · 4 U2 Normal→Good · 6 T0 결과 끊김→Bad
%   1. 신뢰도는 한 프레임에 15점까지만 내려가고 5점까지만 올라감 (100 → 0 점 프레임이 와도 85 · 70 · 55 …)
%   2. 상태는 한 칸씩만 (Good ↔ Normal ↔ Bad), Good → Bad · Bad → Good 바로 없음
%   D1 신뢰도 85 미만 2프레임 연속 · D2 60 미만 3프레임 연속 (Normal 에 3프레임 이상 머문 뒤)
%   U1 75 이상 5프레임 연속 · U2 95 이상 5프레임 연속 · T0 후처리 결과 2프레임 연속 안 옴 → 바로 Bad (예외)
P.DN_RATE = 15; P.UP_RATE = 5; P.G_DN = 85; P.G_DN_N = 2; P.B_DN = 60; P.B_DN_N = 3; P.MIN_NORMAL = 3;
P.B_UP = 75; P.B_UP_N = 5; P.G_UP = 95; P.G_UP_N = 5; P.MISS_N = 2;
n = numel(score); score = double(score(:)); valid = logical(valid(:));
if nargin < 3, grp = ones(n, 1); end
st = zeros(n, 1); tr = zeros(n, 1); c = zeros(n, 1);
GOOD = 1; NORMAL = 2; BAD = 3;
for i = 1:n
    if i == 1 || ~isequal(grp(i), grp(i - 1))
        s = GOOD; cc = 100; dn = 0; up = 0; miss = 0; inN = 0;
    end
    t = 0;
    if ~valid(i)
        miss = miss + 1; dn = 0; up = 0;
        if miss >= P.MISS_N && s ~= BAD, s = BAD; t = 6; cc = min(cc, P.B_DN - 1); end
    else
        miss = 0;
        d = score(i) - cc; d = max(-P.DN_RATE, min(P.UP_RATE, d)); cc = min(100, max(0, cc + d));
        if s == NORMAL, inN = inN + 1; end
        if s == GOOD
            if cc < P.G_DN, dn = dn + 1; else, dn = 0; end
            if dn >= P.G_DN_N, s = NORMAL; dn = 0; up = 0; inN = 0; t = 1; end
        elseif s == NORMAL
            if cc < P.B_DN, dn = dn + 1; else, dn = 0; end
            if cc >= P.G_UP, up = up + 1; else, up = 0; end
            if dn >= P.B_DN_N && inN >= P.MIN_NORMAL, s = BAD; dn = 0; up = 0; t = 2;
            elseif up >= P.G_UP_N, s = GOOD; dn = 0; up = 0; t = 4; end
        else
            if cc >= P.B_UP, up = up + 1; else, up = 0; end
            if up >= P.B_UP_N, s = NORMAL; dn = 0; up = 0; inN = 0; t = 3; end
        end
    end
    st(i) = s; tr(i) = t; c(i) = cc;
end
end
