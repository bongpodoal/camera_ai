function [st, tr] = lane_state_machine_ver02(score, valid, grp)
%LANE_STATE_MACHINE_VER02  차선 신뢰도 상태기 ver02 (Python state_machine_ver02/lane_state_machine_ver02.py 의 P02 와 같은 규칙)
%   [st, tr] = lane_state_machine_ver02(score, valid, grp)
%   score : 프레임 신뢰도 0~100 (열 벡터)
%   valid : 후처리 결과가 왔는지 (1/0)
%   grp   : (선택) 구간 번호. 값이 바뀌면 상태기를 처음(Good)부터 다시 시작 (RGB 시나리오마다 따로 돌릴 때)
%   st    : 상태 1 Good · 2 Normal · 3 Bad
%   tr    : 그 프레임에서 일어난 전환 0 없음 · 1~5 = T1~T5 · 6 = T0
%
%   T0 후처리 결과가 2프레임 연속(전혀) 안 옴 → Bad
%   T1 60점 미만이 2프레임 연속 → Bad (Good 에서는 첫 프레임에 T2 로 Normal 이 먼저 되므로 실제로는 Normal → Bad)
%   T2 Good 에서 85점 미만 1프레임 → Normal
%   T3 Bad 에서 75점 이상 5프레임 연속 → Normal (ver01 80점 → ver02 75점)
%   T4 Normal 에서 95점 이상 3프레임 연속 → Good
%   T5 Bad 에서 95점 이상 5프레임 연속 → Good (T3 보다 먼저 봄)
%   GPS 는 항상 준비된 것으로 가정 (Bad = GPS 주행). 1프레임 = 0.2 s.

P.GOOD_DOWN = 85; P.BAD_DOWN = 60; P.BAD_DOWN_N = 2; P.BAD_UP = 75; P.BAD_UP_N = 5;
P.GOOD_UP = 95; P.GOOD_UP_N = 3; P.MISS_N = 2; P.DIRECT_UP = 95; P.DIRECT_UP_N = 5;

n = numel(score); score = double(score(:)); valid = logical(valid(:));
if nargin < 3, grp = ones(n, 1); end
st = zeros(n, 1); tr = zeros(n, 1);
GOOD = 1; NORMAL = 2; BAD = 3;
for i = 1:n
    if i == 1 || ~isequal(grp(i), grp(i - 1))
        s = GOOD; up_b = 0; up_g = 0; up_d = 0; miss = 0; low = 0;
    end
    t = 0; sc = score(i);
    if ~valid(i)
        miss = miss + 1;
        if miss >= P.MISS_N && s ~= BAD, s = BAD; t = 6; end
        up_b = 0; up_g = 0; up_d = 0;
    else
        miss = 0;
        if sc < P.BAD_DOWN, low = low + 1; else, low = 0; end
        if low >= P.BAD_DOWN_N && s ~= BAD                          % T1
            s = BAD; up_b = 0; up_g = 0; up_d = 0; t = 1;
        elseif sc < P.GOOD_DOWN && s == GOOD                         % T2
            s = NORMAL; up_b = 0; up_g = 0; up_d = 0; t = 2;
        elseif s == BAD                                              % T5 · T3
            if sc >= P.BAD_UP, up_b = up_b + 1; else, up_b = 0; end
            if sc >= P.DIRECT_UP, up_d = up_d + 1; else, up_d = 0; end
            if up_d >= P.DIRECT_UP_N
                s = GOOD; up_b = 0; up_g = 0; up_d = 0; t = 5;
            elseif up_b >= P.BAD_UP_N
                s = NORMAL; up_b = 0; up_d = 0; up_g = double(sc >= P.GOOD_UP); t = 3;
            end
        elseif s == NORMAL                                           % T4
            if sc >= P.GOOD_UP, up_g = up_g + 1; else, up_g = 0; end
            if up_g >= P.GOOD_UP_N, s = GOOD; up_g = 0; t = 4; end
        end
    end
    st(i) = s; tr(i) = t;
end
end
