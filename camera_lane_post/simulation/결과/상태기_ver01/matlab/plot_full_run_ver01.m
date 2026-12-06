function T = plot_full_run_ver01(runDir, setup)
%PLOT_FULL_RUN_VER01  표준 데이터 전체(프레임 2502~7007)를 상태 배경 띠와 함께 그림 (C0~C3 · 점수)
%   plot_full_run_ver01('20261203_2016_표준데이터전체_카메라1.1m_후보정켬', '카메라 1.1 m · 후보정 켬')
%       입력 = 실행폴더/data/표준데이터_전체_프레임별_ver01.csv · setup = 제목에 쓸 설정
%   결과: 실행폴더/결과_matlab/표준데이터_전체_점수_ver01.png · 표준데이터_전체_C0_ver01.png ~ C3
S = style_ver01(runDir);
if nargin < 2, setup = ''; end
csvName = '표준데이터_전체_프레임별_ver01.csv'; tag = '';
opts = detectImportOptions(fullfile(S.data, csvName), 'Encoding', 'UTF-8', 'VariableNamingRule', 'preserve');
opts = setvartype(opts, {'transition', 'condition'}, 'string');
T = readtable(fullfile(S.data, csvName), opts);
x = T.frame; N = height(T);

% 상태기를 MATLAB 에서 직접 돌림 → Python 결과와 같은지 확인
[st, tr] = lane_state_machine_ver01(T.score, T.valid == 1);
same = sum(st == T.state_py);
fprintf('[%s] MATLAB 상태기 = Python 상태기: %d / %d 프레임 같음\n', S.run, same, N);
T.state_ml = st; T.tr_ml = tr;
cnt = arrayfun(@(k) sum(st == k), 1:3);
leg = arrayfun(@(k) sprintf('%s %d장 (%.1f%%)', S.name{k}, cnt(k), cnt(k) / N * 100), 1:3, 'UniformOutput', false);
ttl = sprintf('배경 = 상태 (초록 Good · 주황 Normal · 빨강 Bad) · 프레임 %d ~ %d (%d장) · %s', x(1), x(end), N, setup);

% ---- 1. 점수 + 좌우 차선 종류
f = figure('Position', [50 50 1700 950], 'Visible', 'off');
tl = tiledlayout(f, 3, 1, 'TileSpacing', 'compact', 'Padding', 'compact');
ax = nexttile(tl, [1 1]); state_band_ver01(ax, x, st, S);
plot(ax, x, T.score, 'k-', 'LineWidth', 0.8);
for y = [95 85 80 60]
    yline(ax, y, '--', sprintf('%d', y), 'Color', [0.42 0.42 0.42], 'LabelHorizontalAlignment', 'left', 'HandleVisibility', 'off');
end
ylim(ax, [-3 103]); xlim(ax, [x(1) - 0.5 x(end) + 0.5]); ylabel(ax, '신뢰도 점수');
title(ax, ['신뢰도 점수와 상태  (' ttl ')'], 'FontWeight', 'normal');
add_state_legend(ax, S, leg);
lev = [0 3 2 1.5 1];                                   % status 0 X · 1 H · 2 L · 3 V_H · 4 V_L
for side = 1:2
    ax = nexttile(tl); state_band_ver01(ax, x, st, S);
    if side == 1, sv = T.status_l; lab = '왼쪽 차선 종류'; else, sv = T.status_r; lab = '오른쪽 차선 종류'; end
    y = lev(min(max(sv, 0), 4) + 1)'; y(T.valid ~= 1) = NaN;
    stairs(ax, x, y, 'k-', 'LineWidth', 0.7);
    yticks(ax, [0 1 1.5 2 3]); yticklabels(ax, {'X 없음', 'V_L 가상(예측)', 'V_H 가상(실측)', 'L 예측', 'H 카메라'});
    ax.TickLabelInterpreter = 'none'; ylim(ax, [-0.4 3.4]); xlim(ax, [x(1) - 0.5 x(end) + 0.5]); ylabel(ax, lab);
end
xlabel(ax, '프레임');
exportgraphics(f, fullfile(S.out, ['표준데이터_전체_점수' tag '_ver01.png']), 'Resolution', 130); close(f);

% ---- 2. C0 ~ C3 (MATLAB C3 그림과 같은 형태: 왼쪽 · 오른쪽 · 중앙선)
for i = 0:3
    f = figure('Position', [50 50 1700 1000], 'Visible', 'off');
    tl = tiledlayout(f, 3, 1, 'TileSpacing', 'compact', 'Padding', 'compact');
    sides = {'tl', 'left', '왼쪽 차선', [0.122 0.435 0.749]; 'tr', 'right', '오른쪽 차선', [0.878 0.341 0.102]};
    for r = 1:2
        ax = nexttile(tl); state_band_ver01(ax, x, st, S);
        h1 = plot(ax, x, T.([sides{r, 1} num2str(i)]), '-', 'Color', [0.608 0.188 0.851], 'LineWidth', 0.7);
        h2 = plot(ax, x, T.([sides{r, 2} num2str(i)]), '-', 'Color', sides{r, 4}, 'LineWidth', 0.9);
        ylabel(ax, sprintf('%s C%d', sides{r, 3}, i)); robust_ylim(ax, [T.([sides{r, 1} num2str(i)]); T.([sides{r, 2} num2str(i)])]);
        xlim(ax, [x(1) - 0.5 x(end) + 0.5]);
        legend(ax, [h1 h2], {'T7 (후처리 입력)', '후처리'}, 'Location', 'eastoutside');
        if r == 1, title(ax, sprintf('C%d  (%s)', i, ttl), 'FontWeight', 'normal'); end
    end
    ax = nexttile(tl); state_band_ver01(ax, x, st, S);
    h1 = plot(ax, x, T.(['center' num2str(i)]), 'k-', 'LineWidth', 0.9);
    h2 = plot(ax, x, T.(['path' num2str(i)]), '--', 'Color', [0.169 0.541 0.541], 'LineWidth', 0.7);
    ylabel(ax, sprintf('중앙선 C%d', i)); robust_ylim(ax, [T.(['center' num2str(i)]); T.(['path' num2str(i)])]);
    xlim(ax, [x(1) - 0.5 x(end) + 0.5]); xlabel(ax, '프레임');
    legend(ax, [h1 h2], {'후처리 중앙선', '후처리 경로 (AURIX 로 보냄)'}, 'Location', 'eastoutside');
    exportgraphics(f, fullfile(S.out, sprintf('표준데이터_전체_C%d%s_ver01.png', i, tag)), 'Resolution', 130); close(f);
end
fprintf('[표준 데이터 전체] Good %d · Normal %d · Bad %d  → %s\n', cnt, S.out);
end

function robust_ylim(ax, v)
v = sort(v(isfinite(v)));
if isempty(v), return; end
lo = v(max(1, round(numel(v) * 0.0025))); hi = v(max(1, round(numel(v) * 0.9975)));
pad = (hi - lo) * 0.15 + 1e-9; ylim(ax, [lo - pad, hi + pad]);
end

function add_state_legend(ax, S, leg)
h = gobjects(3, 1);
for k = 1:3, h(k) = patch(ax, NaN, NaN, S.bg(k, :), 'EdgeColor', 'none'); end
legend(ax, h, leg, 'Location', 'eastoutside');
end
