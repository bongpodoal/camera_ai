function weight_accuracy()
%WEIGHT_ACCURACY  과거 비중 0.1 ~ 1.0 을 직선 · 곡선 구간별 "정확도" 로 비교 (weight_sweep.m 을 먼저 실행)
%   정답이 없어서 기준선을 만듦: T7 실측값을 앞뒤 ±h 프레임까지 보고 2차식으로 맞춘 값 (미래까지 보므로 늦지 않음)
%   정확도 = 후처리 선이 기준선에서 5 cm 안에 있는 프레임 비율. 위치(C0)는 3.5 m 앞, 모양(C1~C3)은 8 m 앞에서 잼
%   직선/곡선 = 노드의 road_mode. 과거 비중 0.4 = 지금 위치 값, 모양은 지금 0.4 · 0.7 · 0.8
%   결과: 결과/weight_accuracy.csv · 그래프 2개
HERE = fileparts(mfilename('fullpath')); H = fileparts(HERE); RES = fullfile(HERE, '결과'); CD = fullfile(RES, 'weight_cache');
addpath(H);
T = sortrows(readtable(fullfile(H, 'out', 'inputs.csv'), 'Encoding', 'UTF-8'), 'frame');
src = [T.srcL, T.srcR]; raw = {T{:, {'tl0','tl1','tl2','tl3'}}, T{:, {'tr0','tr1','tr2','tr3'}}};
w = 0.1:0.1:1.0; HW = [3 5 10]; NOWS = [0.4 0.7 0.8];
base = run_(0.4, 0.4, NOWS, CD); road = base{15};

rows = [];
for kind = ["위치" "모양"]
    x = 3.5; if kind == "모양", x = 8; end
    R = cell(1, numel(w));
    for i = 1:numel(w)
        if kind == "위치", R{i} = run_(w(i), w(i), NOWS, CD); else, R{i} = run_(0.4, 0.4, w(i) * [1 1 1], CD); end
    end
    for h = HW
        ref = cell(1, 2); E = cell(1, numel(w)); ENOW = []; S = [];
        for k = 1:2, ref{k} = reference(at(raw{k}, x), src(:, k), h); end
        for i = 1:numel(w), E{i} = []; for k = 1:2, E{i} = [E{i}; abs(at(R{i}{k}, x) - ref{k})]; end, end
        for k = 1:2, ENOW = [ENOW; abs(at(base{k}, x) - ref{k})]; S = [S; road]; end %#ok<AGROW>
        ok = isfinite(ENOW); for i = 1:numel(w), ok = ok & isfinite(E{i}); end          % 모든 가중치를 같은 프레임에서 비교
        for s = 0:1
            m = ok & S == s;
            for i = 1:numel(w)
                rows = [rows; struct('kind', kind, 'h', h, 'road', s, 'w', w(i), 'n', nnz(m), 'acc5', 100 * mean(E{i}(m) <= 0.05), ...
                    'acc10', 100 * mean(E{i}(m) <= 0.10), 'err_cm', 100 * mean(E{i}(m)), 'now_acc5', 100 * mean(ENOW(m) <= 0.05), 'now_err_cm', 100 * mean(ENOW(m)))]; %#ok<AGROW>
            end
        end
    end
end
A = struct2table(rows);
writetable(A, fullfile(RES, 'weight_accuracy.csv'), 'Encoding', 'UTF-8');

NM = ["직선" "곡선"];
for kind = ["위치" "모양"]
    for h = HW
        for s = 0:1
            q = A(A.kind == kind & A.h == h & A.road == s, :);
            [a, i] = max(q.acc5); [e, j] = min(q.err_cm);
            fprintf('BEST %s ±%d %s: 정확도 최고 %.1f (%.2f%%) · 평균오차 최소 %.1f (%.2f cm) | 지금 %.2f%% %.2f cm | %d개\n', ...
                kind, h, NM(s + 1), q.w(i), a, q.w(j), e, q.now_acc5(1), q.now_err_cm(1), q.n(1));
        end
    end
end

% ---- 그래프 (±5 프레임 기준)
col = [0 0.447 0.741; 0.85 0.325 0.098];
for kind = ["위치" "모양"]
    name = '정확도 1 - 위치(C0)'; where = '3.5 m 앞'; pos = [80 60 900 700];
    if kind == "모양", name = '정확도 2 - 모양(C1~C3)'; where = '8 m 앞'; pos = [220 40 900 700]; end
    delete(findall(0, 'Type', 'figure', 'Name', name));
    f = figure('Name', name, 'NumberTitle', 'off', 'Color', 'w', 'Position', pos);
    tl = tiledlayout(f, 2, 1, 'TileSpacing', 'compact', 'Padding', 'compact');
    title(tl, sprintf('%s 과거 비중에 따른 직선·곡선 정확도 (%s, 기준선 ±5프레임, 1.0 은 축 밖)', kind, where));
    Y = {'acc5', '정확도: 기준선 5 cm 안의 비율 [%] (높을수록 좋음)'; 'err_cm', '평균 오차 [cm] (낮을수록 좋음)'};
    for p = 1:2
        ax = nexttile(tl); hold(ax, 'on'); grid(ax, 'on');
        for s = 0:1
            q = A(A.kind == kind & A.h == 5 & A.road == s, :);
            plot(ax, q.w, q.(Y{p, 1}), '-o', 'Color', col(s + 1, :), 'LineWidth', 1.8);
        end
        for s = 0:1                                                    % 최고점 표시
            q = A(A.kind == kind & A.h == 5 & A.road == s, :); v = q.(Y{p, 1});
            if p == 1, [b, i] = max(v); else, [b, i] = min(v); end
            plot(ax, q.w(i), b, 'p', 'MarkerSize', 16, 'MarkerFaceColor', col(s + 1, :), 'Color', 'k');
        end
        legend(ax, {'직선', '곡선'}, 'Location', 'southwest', 'AutoUpdate', 'off');
        if p == 2, legend(ax, {'직선', '곡선'}, 'Location', 'northwest', 'AutoUpdate', 'off'); end
        q = A(A.kind == kind & A.h == 5 & A.w <= 0.9, :); v = q.(Y{p, 1}); pad = 0.1 * (max(v) - min(v));   % 1.0 은 값이 너무 커서 축 밖
        ylim(ax, [min(v) - pad, max(v) + pad]);
        title(ax, Y{p, 2}); xlabel(ax, '과거 비중 (★ = 가장 좋은 값)'); xlim(ax, [0.1 1]); set(ax, 'XTick', w);
    end
end
end

function r = reference(y, src, h)
% 실측(출처 1) 값만으로 앞뒤 ±h 프레임을 2차식으로 맞춘 가운데 값. 양쪽에 2개 이상, 구간 안에 0.5 m 넘는 튐이 없어야 함
n = numel(y); r = NaN(n, 1); ok = src == 1 & isfinite(y);
for k = find(ok).'
    i = (max(1, k - h):min(n, k + h)).'; i = i(ok(i));
    if nnz(i < k) < 2 || nnz(i > k) < 2 || any(abs(diff(y(i))) > 0.5), continue, end
    p = polyfit(i - k, y(i), 2); r(k) = p(3);
end
end

function R = run_(a, b, sh, CD)
f = fullfile(CD, sprintf('w_%02d_%02d_%02d%02d%02d.mat', round(10 * [a b sh])));
if isfile(f), S = load(f, 'R'); R = S.R; return, end
o = struct('score', {cell(0, 2)}, 'geoOff', [], 'past', struct('c0', [a b], 'shape', [sh; sh]));
R = node_replay(3.5, false, o);
save(f, 'R');
end

function y = at(p, x)
y = p(:, 1) + x * p(:, 2) + x^2 * p(:, 3) + x^3 * p(:, 4);
end
