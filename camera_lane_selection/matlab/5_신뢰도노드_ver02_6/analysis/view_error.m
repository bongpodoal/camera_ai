function view_error()
%VIEW_ERROR  지금 모델(3.5 m 판)의 전체 오차를 프레임별 · 거리별로 표시
%   오차: 후처리된 좌우 선과 기준선(T7 실측을 앞뒤 5프레임 평활)의 좌우 거리 [cm], 차 앞 3.5 · 5 · 6.5 · 8 m
%   기준선은 추정값이라 실제 정답과의 오차는 아님
HERE = fileparts(mfilename('fullpath')); H = fileparts(HERE);
T = sortrows(readtable(fullfile(H, 'out', 'inputs.csv'), 'Encoding', 'UTF-8'), 'frame'); fr = T.frame; N = height(T);
src = [T.srcL, T.srcR]; raw = {T{:, {'tl0','tl1','tl2','tl3'}}, T{:, {'tr0','tr1','tr2','tr3'}}};
S = load(fullfile(HERE, '결과', '모델3개_출력_cache_T7_fcd1223.mat'), 'R'); R = S.R{2}; road = R{15};
X = [3.5 5 6.5 8]; E = NaN(N, 2, numel(X));
for s = 1:2
    for j = 1:numel(X), E(:, s, j) = 100 * abs(at(R{s}, X(j)) - reference(at(raw{s}, X(j)), src(:, s), 5)); end
end
isRoad = {road == 0, road == 1, true(N, 1)}; nm = ["직선" "곡선" "전체"];
for k = 1:3
    e = E(isRoad{k}, :, :); e = e(isfinite(e));
    st(k) = struct('mean', mean(e), 'med', median(e), 'in5', 100 * mean(e <= 5), 'p95', prctile(e, 95), 'n', numel(e)); %#ok<AGROW>
    fprintf('ERR %s: 평균 %.2f cm · 중앙값 %.2f cm · 95%% 가 %.2f cm 이하 · 5 cm 안 %.1f %% (지점 %d)\n', nm(k), st(k).mean, st(k).med, st(k).p95, st(k).in5, st(k).n);
end

col = [0 0.447 0.741; 0.85 0.325 0.098];
name = '지금 모델 전체 오차'; delete(findall(0, 'Type', 'figure', 'Name', name));
f = figure('Name', name, 'NumberTitle', 'off', 'Color', 'w', 'Position', [60 60 1200 700]);
tl = tiledlayout(f, 2, 1, 'TileSpacing', 'compact', 'Padding', 'compact');
title(tl, sprintf('지금 모델 전체 평균 오차 %.2f cm  (직선 %.2f · 곡선 %.2f)  ·  기준선: T7 실측 ±5 프레임 평활', st(3).mean, st(1).mean, st(2).mean));

ax = nexttile(tl); hold(ax, 'on'); grid(ax, 'on');
P = reshape(E, N, []); pf = mean(P, 2, 'omitnan');                  % 프레임별 평균
h = gobjects(1, 2);
for k = 1:2
    y = pf; y(~isRoad{k}) = NaN;
    h(k) = plot(ax, fr, y, '-', 'Color', col(k, :), 'LineWidth', 0.8);
end
legend(ax, h, {'직선 구간', '곡선 구간'}, 'Location', 'northeast', 'AutoUpdate', 'off');
xlim(ax, [fr(1) fr(end)]); ylim(ax, [0 15]);
title(ax, sprintf('프레임별 오차 [cm]  (15 cm 를 넘는 프레임 %d개는 위가 잘림 · 최대 %.1f cm)', nnz(pf > 15), max(pf))); xlabel(ax, '프레임');

ax = nexttile(tl); hold(ax, 'on'); grid(ax, 'on');
for k = 1:2
    m = arrayfun(@(j) mean(E(isRoad{k}, :, j), 'all', 'omitnan'), 1:numel(X));
    plot(ax, X, m, '-o', 'Color', col(k, :), 'LineWidth', 1.8);
    text(ax, X, m, compose("  %.2f", m), 'Color', col(k, :), 'VerticalAlignment', 'bottom');
end
legend(ax, {'직선', '곡선'}, 'Location', 'northwest'); xlim(ax, [3 8.7]); set(ax, 'XTick', X);
yl = ylim(ax); ylim(ax, [0 yl(2) * 1.1]);
title(ax, '거리별 평균 오차 [cm]'); xlabel(ax, '차 앞 거리 [m]');
end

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
