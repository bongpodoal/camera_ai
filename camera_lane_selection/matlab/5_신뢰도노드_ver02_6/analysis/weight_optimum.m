function weight_optimum(mode)
%WEIGHT_OPTIMUM  C0 · C1 · C2 · C3 의 "보일 때 과거 비중" 을 각각, 직선 · 곡선 따로 바꿔 최적 조합을 찾음 (3.5 m 판, 모델은 고치지 않음)
%   계수별 필터는 서로 독립이라, 비중 하나씩 돌린 결과를 조합해 11^4 = 14,641 가지를 모두 채점함 (weight_sweep.m 캐시 사용)
%   채점: 3.5 · 5 · 6.5 · 8 m 앞에서, T7 실측을 앞뒤 ±h 프레임 평활한 기준선과의 평균 거리 (기본 h = 5)
%   찾은 최적값은 노드에 실제로 넣어 다시 돌려 정확도 · Bad · 차선 변경 판정을 확인
%   결과: 결과/weight_optimum.mat · 그래프 2개
%   weight_optimum('view') : 계산 없이 저장된 결과의 그래프만 표시
HERE = fileparts(mfilename('fullpath')); H = fileparts(HERE); RES = fullfile(HERE, '결과'); CD = fullfile(RES, 'weight_cache');
addpath(H);
if nargin && strcmp(mode, 'view')          % 저장된 결과로 그래프만 다시 그림
    Z = load(fullfile(RES, 'weight_optimum.mat'));
    draw_(Z.G, Z.V, Z.w, [0.4 0.4 0.7 0.8], [0 0.25 0.5 0.75 1]); return
end
T = sortrows(readtable(fullfile(H, 'out', 'inputs.csv'), 'Encoding', 'UTF-8'), 'frame'); fr = T.frame; N = height(T);
src = [T.srcL, T.srcR]; raw = {T{:, {'tl0','tl1','tl2','tl3'}}, T{:, {'tr0','tr1','tr2','tr3'}}};
w = 0:0.1:1; nw = numel(w); X = [3.5 5 6.5 8]; HW = [5 3 10]; NOW = [0.4 0.4 0.7 0.8];
base = run_(0.4, 0.4, NOW(2:4), CD); road = base{15};

% ---- 계수별 · 비중별 필터 결과 (3.5 m 앞 좌표의 계수)
Q = cell(1, 4); for k = 1:4, Q{k} = NaN(N, 2, nw); end
for i = 1:nw
    Rp = run_(w(i), w(i), NOW(2:4), CD); Rs = run_(0.4, 0.4, w(i) * [1 1 1], CD);
    for s = 1:2
        qp = shift_(Rp{s}); qs = shift_(Rs{s});
        Q{1}(:, s, i) = qp(:, 1); for k = 2:4, Q{k}(:, s, i) = qs(:, k); end
    end
end
% 조합 방법 확인: 지금 값(0.4 · 0.4 · 0.7 · 0.8)을 조합으로 만든 것이 실제 결과와 같은지
bad = 0;
for s = 1:2
    q = shift_(base{s}); idx = round(NOW * 10) + 1;
    for k = 1:4, a = Q{k}(:, s, idx(k)); b = q(:, k); bad = max(bad, max(abs(a - b), [], 'omitnan')); end
end
fprintf('CHECK 조합 방법: 지금 값의 실제 결과와 계수 최대 차이 %.2g\n', bad);
assert(bad < 1e-9);

best = zeros(2, 4, numel(HW)); bestE = zeros(2, numel(HW)); nowE = zeros(2, numel(HW)); G = cell(2, 1);
for hi = 1:numel(HW)
    h = HW(hi);
    D = []; REF = []; S = []; side = []; row = [];           % 평가 지점을 한 줄로 모음
    for s = 1:2
        for x = X
            r = reference(at(raw{s}, x), src(:, s), h);
            m = find(isfinite(r));
            row = [row; m]; side = [side; s * ones(numel(m), 1)]; D = [D; (x - 3.5) * ones(numel(m), 1)]; REF = [REF; r(m)]; S = [S; road(m)]; %#ok<AGROW>
        end
    end
    M = cell(1, 4);
    for k = 1:4
        M{k} = zeros(numel(row), nw);
        for i = 1:nw, A = Q{k}(:, :, i); M{k}(:, i) = A(sub2ind(size(A), row, side)); end
        M{k} = M{k} .* D .^ (k - 1);
    end
    ok = all(isfinite(M{1}), 2) & all(isfinite(M{2}), 2) & all(isfinite(M{3}), 2) & all(isfinite(M{4}), 2);
    for rd = 0:1
        m = ok & S == rd; A = M{1}(m, :) - REF(m); B = M{2}(m, :); C = M{3}(m, :); Dm = M{4}(m, :);
        E = zeros(nw, nw, nw, nw);
        for i = 1:nw
            for j = 1:nw
                AB = A(:, i) + B(:, j);
                for k = 1:nw
                    E(i, j, k, :) = mean(abs(AB + C(:, k) + Dm), 1);
                end
            end
        end
        [e, at_] = min(E(:)); [i, j, k, l] = ind2sub(size(E), at_);
        best(rd + 1, :, hi) = w([i j k l]); bestE(rd + 1, hi) = 100 * e;
        c = round(NOW * 10) + 1; nowE(rd + 1, hi) = 100 * E(c(1), c(2), c(3), c(4));
        if hi == 1, G{rd + 1} = struct('E', 100 * E, 'idx', [i j k l]); end
    end
    for rd = 1:2
        nm = ["직선" "곡선"];
        fprintf('BEST ±%d %s: C0 %.1f · C1 %.1f · C2 %.1f · C3 %.1f | 평균 오차 %.2f cm (지금 %.2f cm)\n', ...
            h, nm(rd), best(rd, :, hi), bestE(rd, hi), nowE(rd, hi));
    end
end

% ---- 지금 → 최적(±5) 으로 조금씩 옮기며 노드에 실제로 넣어 확인
T5 = [0 0.25 0.5 0.75 1]; V = [];
ref = cell(2, numel(X)); for s = 1:2, for j = 1:numel(X), ref{s, j} = reference(at(raw{s}, X(j)), src(:, s), 5); end, end
for t = T5
    W2 = round((NOW + t * (best(:, :, 1) - NOW)) * 100) / 100;      % [직선; 곡선]
    f = fullfile(CD, sprintf('opt_%03d.mat', round(100 * t)));
    o = struct('score', {cell(0, 2)}, 'geoOff', [], 'past', struct('c0', W2(:, 1).', 'shape', W2(:, 2:4)));
    if isfile(f), Z = load(f, 'R', 'o'); end
    if isfile(f) && isequal(Z.o, o), R = Z.R; else, R = node_replay(3.5, false, o); save(f, 'R', 'o'); end
    v = struct('t', t, 'bad', nnz(R{6} == 3), 'good', nnz(R{6} == 1));
    for rd = 0:1
        e = [];
        for s = 1:2
            for j = 1:numel(X), d = abs(at(R{s}, X(j)) - ref{s, j}); m = road == rd & isfinite(d); e = [e; d(m)]; end %#ok<AGROW>
        end
        if rd == 0, v.err_st = 100 * mean(e); v.acc_st = 100 * mean(e <= 0.05); else, v.err_cv = 100 * mean(e); v.acc_cv = 100 * mean(e <= 0.05); end
    end
    lc = fr(R{9} == 8); v.lc_n = numel(lc);
    W = [717 767; 755 810; 1004 1055; 4219 4275; 5040 5090]; nm = [742 779 1029 4244 5065]; hit = [];
    for k = 1:5, if any(lc >= W(k, 1) & lc <= W(k, 2)), hit(end+1) = nm(k); end, end %#ok<AGROW>
    v.false_known = string(strjoin(string(hit), ' ')); q = lc(lc >= 5662 & lc <= 5716); v.true_first = NaN; if ~isempty(q), v.true_first = q(1); end
    V = [V; v]; %#ok<AGROW>
    fprintf('RUN %.2f | 오차 직선 %.2f 곡선 %.2f cm | 5 cm 안 직선 %.1f 곡선 %.1f %% | Bad %d | 차선변경 %d, 확인된 오판 [%s], 5676 부근 첫 판정 %d\n', ...
        t, v.err_st, v.err_cv, v.acc_st, v.acc_cv, v.bad, v.lc_n, v.false_known, v.true_first);
end
save(fullfile(RES, 'weight_optimum.mat'), 'best', 'bestE', 'nowE', 'G', 'V', 'w', 'HW');

draw_(G, V, w, NOW, T5);
end

function draw_(G, V, w, NOW, T5)
% ---- 그래프 1: 계수별 비중 (다른 계수는 최적값에 고정)
col = [0 0.447 0.741; 0.85 0.325 0.098];
name = '최적 가중치 1 - 계수별'; delete(findall(0, 'Type', 'figure', 'Name', name));
f = figure('Name', name, 'NumberTitle', 'off', 'Color', 'w', 'Position', [60 60 1100 720]);
tl = tiledlayout(f, 2, 2, 'TileSpacing', 'compact', 'Padding', 'compact');
title(tl, '계수별 과거 비중에 따른 평균 오차 [cm] (낮을수록 좋음 · 다른 계수는 최적값에 고정 · ★ 최적 · ○ 지금)');
for k = 1:4
    ax = nexttile(tl); hold(ax, 'on'); grid(ax, 'on'); h_ = gobjects(1, 2); top = 0; bot = inf;
    for rd = 1:2
        id = num2cell(G{rd}.idx); id{k} = ':'; v = squeeze(G{rd}.E(id{:}));
        h_(rd) = plot(ax, w, v, '-', 'Color', col(rd, :), 'LineWidth', 1.8);
        i = G{rd}.idx(k); plot(ax, w(i), v(i), 'p', 'MarkerSize', 16, 'MarkerFaceColor', col(rd, :), 'Color', 'k');
        c = round(NOW(k) * 10) + 1; plot(ax, w(c), v(c), 'o', 'MarkerSize', 9, 'LineWidth', 2, 'Color', col(rd, :));
        top = max(top, max(v(w <= 0.9))); bot = min(bot, min(v));
    end
    ylim(ax, [bot - 0.1 * (top - bot), top + 0.05 * (top - bot)]);
    title(ax, sprintf('C%d (%s)', k - 1, pick_(["위치" "방향" "휘어짐" "휘어짐 변화"], k))); xlabel(ax, '과거 비중 (1.0 은 축 밖일 수 있음)'); set(ax, 'XTick', w);
    if k == 1, legend(ax, h_, {'직선', '곡선'}, 'Location', 'northwest', 'AutoUpdate', 'off'); end
end

% ---- 그래프 2: 지금 → 최적으로 옮길 때 정확도와 판정
name = '최적 가중치 2 - 판정 영향'; delete(findall(0, 'Type', 'figure', 'Name', name));
f = figure('Name', name, 'NumberTitle', 'off', 'Color', 'w', 'Position', [220 80 900 660]);
tl = tiledlayout(f, 2, 1, 'TileSpacing', 'compact', 'Padding', 'compact');
title(tl, '지금 값에서 최적값으로 옮길수록 (0 = 지금 · 1 = 최적)');
ax = nexttile(tl); hold(ax, 'on'); grid(ax, 'on');
plot(ax, [V.t], [V.err_st], '-o', 'Color', col(1, :), 'LineWidth', 1.8); plot(ax, [V.t], [V.err_cv], '-o', 'Color', col(2, :), 'LineWidth', 1.8);
legend(ax, {'직선', '곡선'}, 'Location', 'northeast'); title(ax, '평균 오차 [cm]'); set(ax, 'XTick', T5);
ax = nexttile(tl); plot(ax, [V.t], [V.bad], '-o', 'Color', [0.8 0 0], 'LineWidth', 1.8); grid(ax, 'on'); title(ax, 'Bad 프레임 수'); set(ax, 'XTick', T5);
end

function R = run_(a, b, sh, CD)
f = fullfile(CD, sprintf('w_%02d_%02d_%02d%02d%02d.mat', round(10 * [a b sh])));
if isfile(f), S = load(f, 'R'); R = S.R; return, end
o = struct('score', {cell(0, 2)}, 'geoOff', [], 'past', struct('c0', [a b], 'shape', [sh; sh]));
R = node_replay(3.5, false, o);
save(f, 'R');
end

function q = shift_(p)
x = 3.5;
q = [p(:, 1) + x * p(:, 2) + x^2 * p(:, 3) + x^3 * p(:, 4), p(:, 2) + 2 * x * p(:, 3) + 3 * x^2 * p(:, 4), p(:, 3) + 3 * x * p(:, 4), p(:, 4)];
end

function s = pick_(v, i), s = v(i); end

function r = reference(y, src, h)
n = numel(y); r = NaN(n, 1); ok = src == 1 & isfinite(y);
for k = find(ok).'
    i = (max(1, k - h):min(n, k + h)).'; i = i(ok(i));
    if nnz(i < k) < 2 || nnz(i > k) < 2 || any(abs(diff(y(i))) > 0.5), continue, end
    p = polyfit(i - k, y(i), 2); r(k) = p(3);
end
end

function y = at(p, x)
y = p(:, 1) + x * p(:, 2) + x^2 * p(:, 3) + x^3 * p(:, 4);
end
