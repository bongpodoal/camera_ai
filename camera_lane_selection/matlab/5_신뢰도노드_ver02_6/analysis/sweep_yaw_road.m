function S = sweep_yaw_road()
%SWEEP_YAW_ROAD  직선/곡선 판정 기준을 요레이트로 바꿀 때: 기준값을 전부 돌려 영상 정답지와 비교
%   요레이트: yaw_from_video.py 가 영상에서 추정한 값 (결과/yaw_video.csv)
%   정답지  : road_label.csv (5초 간격 영상을 눈으로 보고 표시, S 직선 · C 곡선 · X 제외)
%   판정 구조(지금 C1 방식과 같음): |값| >= T 가 N 프레임 연속 -> 곡선, |값| < T 가 N 프레임 연속 -> 직선
%   요레이트는 판정 전에 최근 M 프레임(과거만)의 중앙값 또는 평균으로 다듬음
%   점수 = 균형 정확도 = (직선을 직선이라 한 비율 + 곡선을 곡선이라 한 비율) / 2
HERE = fileparts(mfilename('fullpath')); NODE = fileparts(HERE); OUT = fullfile(HERE, '결과');
Y = readtable(fullfile(OUT, 'yaw_video.csv')); Lb = readtable(fullfile(HERE, 'road_label.csv'), 'TextType', 'string');
T = readtable(fullfile(NODE, 'out', 'inputs.csv'), 'Encoding', 'UTF-8');
R = readtable(fullfile(NODE, 'out', 'result.csv'), 'Encoding', 'UTF-8');
assert(isequal(Y.frame, T.frame) && isequal(R.frame, T.frame), '프레임이 다름');
yaw = fillmissing(Y.yaw_deg_s, 'constant', 0); N = numel(yaw); FPS = 5;
[~, li] = ismember(Lb.frame, Y.frame); lab = Lb.label;
use = lab ~= "X"; isC = lab(use) == "C"; li = li(use);
half = T.frame(li) <= 3750;                                   % 앞 절반(고르기) / 뒤 절반(확인)

Ms = [1 5 10 15 25 40 50 75]; Ts = 0.3:0.1:6; Ns = [1 3 5 10 15 25];
kinds = ["median" "mean"];
rows = zeros(numel(kinds) * numel(Ms) * numel(Ts) * numel(Ns), 9); k = 0;
for q = 1:2
    for M = Ms
        if q == 1, f = movmedian(yaw, [M - 1 0]); else, f = movmean(yaw, [M - 1 0]); end
        for th = Ts
            for n = Ns
                md = hyst_(abs(f) >= th, n);
                k = k + 1;
                rows(k, :) = [q M th n bacc_(md(li), isC, true(size(isC))) bacc_(md(li), isC, half) bacc_(md(li), isC, ~half) nnz(diff(md)) mean(md)];
            end
        end
    end
end
S = array2table(rows, 'VariableNames', {'kind', 'M', 'T', 'N', 'acc', 'acc_first', 'acc_second', 'switches', 'curve_ratio'});

% ---- 지금 방식(C1): 같은 정답지로 기준값 전부 (lane_road_mode_step 과 같은 규칙)
cur = c1mode_(T, 0.07, 5);
v = R.road_mode == 0 | R.road_mode == 1;
fprintf('C1 규칙 재현 검증: 저장된 road_mode 와 다른 프레임 %d / %d\n', nnz(cur(v) ~= R.road_mode(v)), nnz(v));
Tc = 0.02:0.005:0.2; crow = zeros(numel(Tc) * numel(Ns), 7); k = 0;
for th = Tc
    for n = Ns
        md = c1mode_(T, th, n); k = k + 1;
        crow(k, :) = [th n bacc_(md(li), isC, true(size(isC))) bacc_(md(li), isC, half) bacc_(md(li), isC, ~half) nnz(diff(md)) mean(md)];
    end
end
Sc = array2table(crow, 'VariableNames', {'T', 'N', 'acc', 'acc_first', 'acc_second', 'switches', 'curve_ratio'});
writetable(S, fullfile(OUT, 'yaw_sweep.csv')); writetable(Sc, fullfile(OUT, 'c1_sweep.csv'));

% ---- 결과 출력
fprintf('정답지: 직선 %d · 곡선 %d (제외 %d)\n', nnz(~isC), nnz(isC), nnz(~use));
fprintf('요레이트 조합 %d개 · C1 조합 %d개\n', height(S), height(Sc));
[~, i] = max(S.acc); b = S(i, :);
fprintf('요레이트 최고(전체): %s M=%d T=%.1f N=%d | 균형정확도 %.3f | 전환 %d회 | 곡선 비율 %.2f\n', kinds(b.kind), b.M, b.T, b.N, b.acc, b.switches, b.curve_ratio);
[~, i] = max(Sc.acc); c = Sc(i, :);
fprintf('C1 최고(전체): T=%.3f N=%d | %.3f | 전환 %d회\n', c.T, c.N, c.acc, c.switches);
md0 = c1mode_(T, 0.07, 5);
fprintf('C1 현재값(0.07, 5): %.3f (직선 %.3f 곡선 %.3f) | 전환 %d회\n', bacc_(md0(li), isC, true(size(isC))), mean(md0(li(~isC)) == 0), mean(md0(li(isC)) == 1), nnz(diff(md0)));
% 절반으로 고르고 나머지 절반으로 확인
for p = 1:2
    if p == 1, a1 = 'acc_first'; a2 = 'acc_second'; nm = '앞 절반에서 고름 -> 뒤 절반'; else, a1 = 'acc_second'; a2 = 'acc_first'; nm = '뒤 절반에서 고름 -> 앞 절반'; end
    [~, i] = max(S.(a1)); [~, j] = max(Sc.(a1));
    fprintf('%s: 요레이트 (%s M=%d T=%.1f N=%d) %.3f -> %.3f | C1 (T=%.3f N=%d) %.3f -> %.3f\n', nm, kinds(S.kind(i)), S.M(i), S.T(i), S.N(i), S.(a1)(i), S.(a2)(i), Sc.T(j), Sc.N(j), Sc.(a1)(j), Sc.(a2)(j));
end
% M 별 최고: 다듬는 길이와 지연
fprintf('M별 최고 (지연 ≈ (M-1)/2 + N-1 프레임)\n');
for M = Ms
    s = S(S.M == M, :); [~, i] = max(s.acc); s = s(i, :);
    fprintf('  M=%2d %-6s T=%.1f N=%2d | %.3f | 앞 %.3f 뒤 %.3f | 전환 %3d | 지연 약 %.1f초\n', M, kinds(s.kind), s.T, s.N, s.acc, s.acc_first, s.acc_second, s.switches, ((M - 1) / 2 + s.N - 1) / FPS);
end
% 최고점과 0.01 안에 드는 조합의 범위 (기준값이 얼마나 뾰족한지)
g = S(S.acc >= max(S.acc) - 0.01, :);
fprintf('최고점-0.01 안: %d개 | T %.1f~%.1f | M %d~%d | N %d~%d\n', height(g), min(g.T), max(g.T), min(g.M), max(g.M), min(g.N), max(g.N));
end

function md = hyst_(hit, n)
md = zeros(numel(hit), 1); m = 0; a = 0; b = 0;
for k = 1:numel(hit)
    if hit(k), a = a + 1; b = 0; if a >= n, m = 1; end
    else, b = b + 1; a = 0; if b >= n, m = 0; end
    end
    md(k) = m;
end
end

function md = c1mode_(T, th, n)
md = zeros(height(T), 1); m = 0; a = 0; b = 0;
for k = 1:height(T)
    if T.valid(k) == 1
        okL = T.srcL(k) == 1 && isfinite(T.tl1(k)); okR = T.srcR(k) == 1 && isfinite(T.tr1(k)); c = NaN;
        if okL && okR
            if sign(T.tl1(k)) == sign(T.tr1(k)) && T.tl1(k) ~= 0, c = (T.tl1(k) + T.tr1(k)) / 2; end
        elseif okL, c = T.tl1(k);
        elseif okR, c = T.tr1(k);
        end
        if isnan(c), a = 0; b = 0;
        elseif abs(c) >= th, a = a + 1; b = 0; if a >= n, m = 1; end
        else, b = b + 1; a = 0; if b >= n, m = 0; end
        end
    end
    md(k) = m;
end
end

function s = bacc_(md, isC, sel)
s = (mean(md(sel & ~isC) == 0) + mean(md(sel & isC) == 1)) / 2;
end
