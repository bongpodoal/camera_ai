function [score_raw, cond_row, hh, oneh, geo, lc] = signals_and_score(frame, valid, srcL, srcR, W, n_cand, cp, xr, cf, ...
    left, right, status_l, status_r, score_l, score_r, center, path, path_state, slewed, c0lim, LN_V, LN_GEO)
% 후처리 결과 → 신호 → 걸린 조건 → 가장 낮은 점수 (export_full_run_ver02_6.m 을 한 프레임씩 계산하도록 바꾼 것)
%   cp: 후보 계수 32 (후보 8 × 4) · xr: 후보 X 범위 16 (min,max) · cf: 후보 conf 8
%   V : 점수표 162 (48 좌우 상태 + 110 신호 조건 + 4 폭 조건, 101 = 안 씀) · GEO: 방향 어긋남 조건 표시
%   cond_row: 점수를 정한 조건의 행 번호
persistent runSig runSoft runHard keyPrev keyCnt holdCnt hist histN prevFrame prevPath5 prevYL prevYR cBuf step lcRun
if isempty(step)
    runSig = zeros(110, 1); runSoft = 0; runHard = 0; keyPrev = -1; keyCnt = 0; holdCnt = 0;
    hist = zeros(20, 1); histN = 0; prevFrame = NaN; prevPath5 = NaN; prevYL = NaN; prevYR = NaN;
    cBuf = NaN(10, 1); step = 0; lcRun = 0;
end
step = step + 1;
isValid = valid == 1;
M = false(162, 1);

yL = poly5(left); yR = poly5(right); path5 = poly5(path);
st = [status_l status_r];
st0 = st; for q = 1:2, if isnan(st0(q)), st0(q) = 0; end, end      % 고정 크기

% 좌우 상태 코드: -1 무효 · 0 X · 1 H · 2 L · 3 V_H · 4 V_L
code = [-1 -1];
if isValid
    for s = 1:2
        v = fix(st0(s));
        if v >= 0 && v <= 4, code(s) = v; else, code(s) = 0; end
    end
end
isH = code == 1;
HH = isH(1) && isH(2);

% ---- 후보에서 conf · 보이는 길이 · 시작 거리 · 안 쓰인 후보 수
nC = n_cand; if isnan(nC), nC = 0; end
cy = NaN(8, 1); cc = zeros(8, 1); ln = NaN(8, 1); nr = NaN(8, 1);
for k = 1:8
    if nC > k - 1
        j = 4 * (k - 1);
        cy(k) = cp(j+1) + cp(j+2) * 5 + cp(j+3) * 25 + cp(j+4) * 125;
        cc(k) = cf(k); nr(k) = xr(2*k - 1); ln(k) = xr(2*k) - xr(2*k - 1);
    end
end
confS = [0 0]; lenS = [NaN NaN]; nearS = [NaN NaN]; used = false(8, 1);
y = [yL yR];
for s = 1:2
    best = Inf; kb = 1;
    for k = 1:8
        dd = abs(cy(k) - y(s)); if isnan(dd), dd = 9; end
        if dd < best, best = dd; kb = k; end
    end
    if best < 0.4 && st(s) == 1
        confS(s) = cc(kb); lenS(s) = ln(kb); nearS(s) = nr(kb); used(kb) = true;
    end
end
n_extra = sum(~isnan(cy) & ~used);

% ---- 폭 변화 · 경로 튐 (후처리 결과가 온 프레임끼리)
dW = NaN; pjump = NaN;
if isValid
    gap = isnan(prevFrame) || frame - prevFrame ~= 1;
    if gap, histN = 0; else, pjump = abs(path5 - prevPath5); end
    w = yL - yR;
    if st(1) == 1 && st(2) == 1 && isfinite(w)
        if histN > 0, dW = abs(w - ln_median(hist, histN)); end
        if histN < 20
            histN = histN + 1; hist(histN) = w;
        else
            hist(1:19) = hist(2:20); hist(20) = w;
        end
    end
    prevFrame = frame; prevPath5 = path5;
else
    confS = [NaN NaN]; n_extra = NaN;
end

% ---- 좌우 차선 튐 · 기하
jS = [abs(yL - prevYL) abs(yR - prevYR)];
for s = 1:2, if ~isH(s), jS(s) = NaN; end, end
prevYL = yL; prevYR = yR;
dC1 = abs(left(2) - right(2)); dC2 = abs(left(3) - right(3));
aC0 = abs(path(1)); aC1 = abs(path(2)); kap = abs(2 * path(3));
% 경로 방향은 좌우 선의 가운데로 판정: 경로 시작점 제한이 걸리면 경로만 꺾여 방향이 커지기 때문 (2026-12-11)
if isfinite(center(2)), aC1 = abs(center(2)); end

ps = path_state; if isnan(ps), ps = 0; end

% ======== A. 좌우 상태·지속 (48)
% 조합: 1 H/H · 2 H+L · 3 H+V_H · 4 H+V_L · 5 H+X · 6 L/L · 7 L+V_L · 8 L+X · 9 V_L/V_L · 10 V_L+X · 11 X/X · 0 그 밖
% 쪽: 0 없음 · 1 왼쪽 · 2 오른쪽 (나쁜 쪽)   점수 구간: 0 없음 · 1 10점 · 2 6~9 · 3 6미만
sc = score_l; if score_r < score_l, sc = score_r; end
[combo, side, bnd, key] = side_case(code(1), code(2), sc);
if key == keyPrev, keyCnt = keyCnt + 1; else, keyCnt = 1; end
keyPrev = key;
%      조합 구간 시작 끝  좌우
R = [  1 0 1 Inf 0
       2 0 1 2   1; 2 0 3 5 1; 2 0 6 Inf 1
       3 1 1 1   1; 3 1 2 10 1; 3 1 11 Inf 1
       3 2 1 5   1; 3 2 6 Inf 1
       3 3 1 1   1; 3 3 2 Inf 1
       4 0 1 2   1; 4 0 3 Inf 1
       5 0 1 2   1; 5 0 3 Inf 1
       6 0 1 2   0; 6 0 3 Inf 0
       7 0 1 1   1; 7 0 2 Inf 1
       8 0 1 1   1; 8 0 2 Inf 1
       9 0 1 1   0; 9 0 2 Inf 0
      10 0 1 Inf 1; 11 0 1 Inf 0];
col = 0;
for k = 1:size(R, 1)
    nSide = 1 + R(k, 5);
    for q = 1:nSide
        col = col + 1;
        sd = 0; if R(k, 5) == 1, sd = q; end
        M(col) = combo == R(k, 1) && side == sd && bnd == R(k, 2) && keyCnt >= R(k, 3) && keyCnt <= R(k, 4);
    end
end
if fix(ps) == 2, holdCnt = holdCnt + 1; else, holdCnt = 0; end
M(45) = holdCnt >= 1 && holdCnt <= 5; M(46) = holdCnt >= 6;
M(47) = fix(ps) == 0; M(48) = fix(ps) == 3;

% ======== B~N. 신호 조건 (110)
idx = 0;
% B. NN conf
sided(true, confS, 0.25, Inf, 1, Inf); sided(true, confS, 0.15, 0.25, 1, 1);
sided(false, confS, 0.15, 0.25, 2, 10); sided(false, confS, 0.15, 0.25, 11, Inf);
sided(false, confS, 0.10, 0.15, 1, 10); sided(false, confS, 0.10, 0.15, 11, Inf);
sided(false, confS, 0.0, 0.10, 2, Inf);
% C. 보이는 길이
sided(true, lenS, 3.0, Inf, 1, Inf); sided(true, lenS, 2.0, 3.0, 1, 1);
sided(false, lenS, 2.0, 3.0, 2, 10); sided(false, lenS, 2.0, 3.0, 11, Inf);
sided(false, lenS, 1.0, 2.0, 1, 10); sided(false, lenS, 1.0, 2.0, 11, Inf);
sided(false, lenS, 0.0, 1.0, 1, Inf);
% D. 시작 거리
sided(true, nearS, 0.0, 4.0, 1, Inf);
sided(false, nearS, 4.0, 5.0, 1, 10); sided(false, nearS, 4.0, 5.0, 11, Inf);
sided(false, nearS, 5.0, Inf, 1, 10); sided(false, nearS, 5.0, Inf, 11, Inf);
% E. 프레임 간 튐
sided(true, jS, 0.0, 0.06, 1, Inf); sided(true, jS, 0.06, 0.10, 1, 1);
sided(false, jS, 0.06, 0.15, 2, 3); sided(false, jS, 0.06, 0.15, 4, Inf);
sided(false, jS, 0.15, 0.30, 1, 1); sided(false, jS, 0.15, 0.30, 2, Inf);
sided(false, jS, 0.30, Inf, 1, Inf);
% G. 차로 폭
both(true, W, 3.4, 4.3, 1, Inf);
both(false, W, 3.0, 3.4, 1, 10); both(false, W, 3.0, 3.4, 11, Inf);
both(false, W, 4.3, 4.8, 1, 10); both(false, W, 4.3, 4.8, 11, Inf);
both(false, W, -Inf, 3.0, 2, Inf); both(false, W, 4.8, Inf, 2, Inf);
% H. 폭 변화
both(true, dW, 0.0, 0.2, 1, Inf);
both(false, dW, 0.2, 0.4, 1, 5); both(false, dW, 0.2, 0.4, 6, Inf);
both(false, dW, 0.4, Inf, 2, Inf);
% I. 좌우 평행
both(true, dC1, 0.0, 0.08, 1, Inf);
both(false, dC1, 0.08, 0.15, 1, 15); both(false, dC1, 0.08, 0.15, 16, Inf);
both(false, dC1, 0.15, Inf, 2, Inf);
both(true, dC2, 0.0, 0.01, 1, Inf);
both(false, dC2, 0.01, 0.03, 1, 5); both(false, dC2, 0.03, Inf, 2, Inf);
% J. 경로 기하
both(true, pjump, 0.0, 0.06, 1, Inf);
both(false, pjump, 0.06, 0.15, 1, 3); both(false, pjump, 0.06, 0.15, 4, Inf);
both(false, pjump, 0.15, Inf, 2, Inf);
both(true, aC0, 0.0, 0.5, 1, Inf);
both(false, aC0, 0.5, 1.0, 1, 2); both(false, aC0, 0.5, 1.0, 3, Inf);
both(false, aC0, 1.0, Inf, 2, Inf);
both(true, aC1, 0.0, 0.15, 1, Inf);
both(false, aC1, 0.15, 0.30, 1, 10); both(false, aC1, 0.15, 0.30, 11, Inf);
both(false, aC1, 0.30, Inf, 2, Inf);
both(true, kap, 0.0, 0.10, 1, Inf);
both(false, kap, 0.10, 0.25, 1, 1); both(false, kap, 0.10, 0.25, 2, Inf);
both(false, kap, 0.25, Inf, 1, Inf);
% K. 후보 수
both(true, n_extra, 0, 1, 1, Inf);
both(false, n_extra, 1, 2, 1, 10); both(false, n_extra, 1, 2, 11, Inf);
both(false, n_extra, 2, 3, 1, 1); both(false, n_extra, 2, 3, 2, Inf);
both(false, n_extra, 3, Inf, 2, Inf);
both(false, n_cand, 0, 1, 2, Inf);
% L. 후처리 플래그
push(true, slewed == 0, 1, Inf); push(false, slewed == 1, 1, 1); push(false, slewed == 1, 2, Inf);
push(true, c0lim == 0, 1, Inf);  push(false, c0lim == 1, 1, 3);  push(false, c0lim == 1, 4, Inf);
% N. 1프레임 허용
both(true, W, 3.0, 3.4, 1, 1); both(true, W, 4.3, 4.6, 1, 1);
both(true, dW, 0.2, 0.3, 1, 1);
both(true, dC1, 0.08, 0.12, 1, 1);
both(true, pjump, 0.06, 0.10, 1, 1);
both(true, kap, 0.10, 0.15, 1, 1);
push(true, srcL == 3, 1, 1); push(true, srcR == 3, 1, 1);
push(true, c0lim == 1, 1, 1);
sided(true, nearS, 4.0, 4.5, 1, 1);

% ======== 폭 조건 (위쪽 기준 5.0 m)
W_HI = 5.0;
soft = isfinite(W) && ((W >= 3.0 && W < 3.3) || (W >= 4.3 && W < W_HI));
hard = isfinite(W) && (W < 3.0 || W >= W_HI);
if soft, runSoft = runSoft + 1; else, runSoft = 0; end
if hard, runHard = runHard + 1; else, runHard = 0; end
M(159) = soft && runSoft == 1 && HH; M(160) = soft && runSoft >= 2;
M(161) = hard && runHard <= 2;       M(162) = hard && runHard >= 3;

% ======== 점수 = 걸린 조건 중 가장 낮은 값
score_raw = 101; cond_row = 1; geo = false;
for k = 1:162
    if M(k) && LN_V(k) < score_raw, score_raw = LN_V(k); cond_row = k; end
    if M(k) && LN_GEO(k), geo = true; end
end
if score_raw > 100, score_raw = 100; end

hh = st(1) == 1 && st(2) == 1;
oneh = xor(st(1) == 1, st(2) == 1) && ps ~= 0;

% ======== G1 차선 변경 감지: 10프레임 전 중앙선 C0 와 비교
c = center(1); lc = false;
old = cBuf(1);
if step > 10 && isValid && isfinite(c) && isfinite(old)
    dc = c - old;
    lc = abs(c) >= 0.5 && sign(dc) == sign(c) && abs(dc) >= 0.25;
end
cBuf(1:9) = cBuf(2:10); cBuf(10) = c;
% 한 프레임짜리 흔들림은 차선 변경으로 보지 않음: 조건이 LC_N 프레임 연속일 때만 인정 (2026-12-10)
LC_N = 2;
if lc, lcRun = min(lcRun + 1, LC_N); else, lcRun = 0; end
lc = lcRun >= LC_N;

    function push(isGood, mask, a, b)
        idx = idx + 1;
        if mask, runSig(idx) = runSig(idx) + 1; else, runSig(idx) = 0; end
        M(48 + idx) = mask && runSig(idx) >= a && runSig(idx) <= b && (~isGood || HH);
    end
    function sided(isGood, x, lo, hi, a, b)
        push(isGood, x(1) >= lo && x(1) < hi && isH(1), a, b);
        push(isGood, x(2) >= lo && x(2) < hi && isH(2), a, b);
    end
    function both(isGood, x, lo, hi, a, b)
        push(isGood, x >= lo && x < hi, a, b);
    end
end

function y = poly5(c)
y = c(1) + c(2) * 5 + c(3) * 25 + c(4) * 125;
end

function [combo, side, bnd, key] = side_case(l, r, sc)
side = 0; bnd = 0; combo = 0;
if l == r
    if l == 1, combo = 1; elseif l == 2, combo = 6; elseif l == 4, combo = 9; elseif l == 0, combo = 11; end
else
    % [좋은 쪽, 나쁜 쪽, 조합 번호]
    P = [1 2 2; 1 3 3; 1 4 4; 1 0 5; 2 4 7; 2 0 8; 4 0 10; 3 0 0; 3 2 0; 3 4 0];
    for k = 1:size(P, 1)
        a = P(k, 1); b = P(k, 2);
        if (l == a && r == b) || (l == b && r == a)
            combo = P(k, 3);
            if l == a, side = 2; else, side = 1; end
            if b == 3
                if sc >= 9.5, bnd = 1; elseif sc >= 6, bnd = 2; else, bnd = 3; end
            end
            break
        end
    end
end
% 같은 좌우 상태·점수 구간인지 비교하는 값 (조합 표에 없는 쌍도 서로 구별)
key = (l + 1) * 100 + (r + 1) * 10 + bnd;
end
