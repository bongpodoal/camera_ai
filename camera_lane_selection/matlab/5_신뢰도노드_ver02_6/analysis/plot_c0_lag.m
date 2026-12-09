function plot_c0_lag(savePng)
%PLOT_C0_LAG  analyze_c0_lag 결과(지연 · 실측과 차이 · 회귀 가중치)를 그래프로 봄
%   plot_c0_lag          화면에 그림 (analyze_c0_lag 를 먼저 실행해 결과/C0가중치_지연시간.mat 이 있어야 함)
%   plot_c0_lag(true)    결과/C0가중치_지연시간.png 로 저장
%   왼쪽: 지연 (ms) · 가운데: 실측과의 차이 RMSE (cm) · 오른쪽: 곡선 진입에서 후처리 값이 실측 k-j 프레임에서 가져오는 몫
%   가로축 = 보일 때 과거 비중 (괄호는 현재:과거). 점선 = 확정값(과거 0.4 = 6:4)
if nargin < 1, savePng = false; end
HERE = fileparts(mfilename('fullpath')); OUT = fullfile(HERE, '결과');
Q = load(fullfile(OUT, 'C0가중치_지연시간.mat')); T = Q.T; Wt = Q.Wt;
pv = unique(T.("보일때_과거"))'; names = ["곡선 진입" "곡선 전체" "직선 전체"];
col = [0.12 0.47 0.71; 0.45 0.62 0.78; 0.55 0.55 0.55]; mk = {'o', 's', '^'};
lab = arrayfun(@(p) sprintf('%d%% (%d:%d)', round(100 * p), 10 - round(10 * p), round(10 * p)), pv, 'UniformOutput', false);
f = figure('Color', 'w', 'Position', [60 60 1600 520], 'Visible', iff_(savePng, 'off', 'on'));
tl = tiledlayout(f, 1, 3, 'TileSpacing', 'compact', 'Padding', 'compact');
title(tl, '과거 비중을 키워도 지연은 0.1초 안쪽 — 실측과의 차이는 조금씩 커진다 (보일 때 C0, 3.5 m 앞)');
for q = 1:2
    ax = nexttile(tl); hold(ax, 'on'); grid(ax, 'on'); ax.GridAlpha = 0.15;
    for s = 1:3
        m = T.("구간") == names(s); [~, o] = sort(T.("보일때_과거")(m)); y = T.(iff_(q == 1, "지연_초", "실측과_RMSE_cm"))(m); y = y(o);
        if q == 1, y = y * 1000; end
        plot(ax, pv, y, ['-' mk{s}], 'Color', col(s, :), 'LineWidth', iff_(s == 1, 2.2, 1.4), 'MarkerFaceColor', col(s, :), 'DisplayName', names(s));
        text(ax, pv(end) + 0.01, y(end), names(s), 'Color', col(s, :), 'VerticalAlignment', 'middle', 'FontSize', 10);
    end
    xline(ax, 0.4, '--', '확정 6:4', 'Color', [0.2 0.2 0.2], 'LabelVerticalAlignment', 'bottom', 'LabelHorizontalAlignment', 'left');
    xticks(ax, pv); xticklabels(ax, lab); xlim(ax, [0.08 0.72]);
    xlabel(ax, '보일 때 과거 비중 (현재:과거)');
    if q == 1, ylabel(ax, '지연 (ms)'); title(ax, '후처리가 실측을 늦게 따라가는 시간 (1프레임 = 200 ms)');
    else, ylabel(ax, '실측과의 차이, RMSE (cm)'); title(ax, '같은 프레임 실측과의 차이'); end
end
ax = nexttile(tl); hold(ax, 'on'); grid(ax, 'on'); ax.GridAlpha = 0.15;
m = find(T.("구간") == "곡선 진입"); [~, o] = sort(T.("보일때_과거")(m)); m = m(o); cm = [linspace(0.80, 0.05, numel(m))', linspace(0.88, 0.25, numel(m))', linspace(1, 0.65, numel(m))'];
for k = 1:numel(m)
    p = T.("보일때_과거")(m(k)); isb = abs(p - 0.4) < 1e-9;
    plot(ax, 0:size(Wt, 2) - 1, Wt(m(k), :), '-o', 'Color', iff_(isb, [0 0 0], cm(k, :)), 'LineWidth', iff_(isb, 2.4, 1.3), 'MarkerFaceColor', iff_(isb, [0 0 0], cm(k, :)), ...
        'DisplayName', sprintf('과거 %d%%%s', round(100 * p), iff_(isb, ' (확정)', '')));
end
xticks(ax, 0:size(Wt, 2) - 1); xlabel(ax, '실측이 몇 프레임 전 값인가 (j)'); ylabel(ax, '후처리 값에 들어가는 몫'); legend(ax, 'Location', 'northeast');
title(ax, '곡선 진입: 후처리 값 = 실측(k−j)의 가중합 (0에 몰릴수록 지연 작음)');
if savePng
    nm = fullfile(OUT, 'C0가중치_지연시간.png'); exportgraphics(f, nm, 'Resolution', 110); close(f); fprintf('저장: %s\n', nm);
end
end
function v = iff_(c, a, b), if c, v = a; else, v = b; end, end
