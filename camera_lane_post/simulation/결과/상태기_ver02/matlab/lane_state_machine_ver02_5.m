function [st, tr, c] = lane_state_machine_ver02_5(score, valid, hh, oneh, grp)
%LANE_STATE_MACHINE_VER02_5  상태기 ver02 3차 수정 (Python state_machine_ver02/lane_state_machine_ver02_5.py 의 P5 와 같은 규칙)
%   oneh : 왼쪽 또는 오른쪽이 H 또는 L 이고 경로 있음 (경로 상태 ≠ 0) → 신뢰도 하한 60 · Bad 이면 바로 Normal (tr 7 KEEP)
%   score : 조건 점수 그대로 (score_raw) · valid : 후처리 결과 옴 · hh : 왼쪽 H 이고 오른쪽 H
%   st 1 Good · 2 Normal · 3 Bad   c = 신뢰도
%   tr 0 없음 · 1 D1 Good→Normal · 2 D2 Normal→Bad · 3 U1 Bad→Normal · 4 U2 Normal→Good · 5 HH (H/H → Good) · 6 T0
%   H/H 이면 신뢰도 100 · 상태 Good.  그 밖에는 신뢰도가 조건 점수를 따라 1프레임 1점씩 내려가고 5점씩 올라감, 조건 점수 100 이면 바로 100
P.DN_RATE = 1; P.UP_RATE = 5; P.G_DN = 85; P.G_DN_N = 2; P.B_DN = 60; P.B_DN_N = 3; P.MIN_NORMAL = 3;
P.B_UP = 75; P.B_UP_N = 5; P.G_UP = 95; P.G_UP_N = 5; P.MISS_N = 2; P.ONE_H_FLOOR = 60;
n = numel(score); score = double(score(:)); valid = logical(valid(:)); hh = logical(hh(:)); oneh = logical(oneh(:));
if nargin < 5, grp = ones(n, 1); end
st = zeros(n, 1); tr = zeros(n, 1); c = zeros(n, 1); GOOD = 1; NORMAL = 2; BAD = 3;
for i = 1:n
    if i == 1 || ~isequal(grp(i), grp(i - 1)), s = GOOD; cc = 100; dn = 0; up = 0; miss = 0; inN = 0; end
    t = 0;
    if ~valid(i)
        miss = miss + 1; dn = 0; up = 0;
        if miss >= P.MISS_N && s ~= BAD, s = BAD; t = 6; end
    elseif hh(i)
        miss = 0; cc = 100; dn = 0; up = 0;
        if s ~= GOOD, s = GOOD; t = 5; end
    else
        miss = 0; sc = score(i);
        if oneh(i), sc = max(sc, P.ONE_H_FLOOR); cc = max(cc, P.ONE_H_FLOOR); if s == BAD, s = NORMAL; dn = 0; up = 0; inN = 0; t = 7; end; end
        if sc >= 100, cc = 100; elseif sc < cc, cc = max(sc, cc - P.DN_RATE); else, cc = min(sc, cc + P.UP_RATE); end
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
