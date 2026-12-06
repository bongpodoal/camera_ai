function plot_scenario_ver01(runDir, sids)
%PLOT_SCENARIO_VER01  시나리오 몇 개를 점수 선 + 기준선(95·85·80·60) + 상태 배경 띠 + 전환 이유로
%   plot_scenario_ver01(runDir)                   → B28 · B02 · B38 · N34 · N42
%   plot_scenario_ver01(runDir, {'B17', 'N12'})  → 고른 시나리오
%   결과: 결과_matlab/시나리오_예시_ver01.png
S = style_ver01(runDir);
if nargin < 2, sids = {'B28', 'B02', 'B38', 'N34', 'N42'}; end
T = read_scen_ver01(S);
[st, tr] = lane_state_machine_ver01(T.score_v1, T.valid == 1, findgroups(T.sid));
TRTXT = {'T1 60점 미만 2프레임 연속 → Bad', 'T2 85점 미만 → Normal', 'T3 80점 이상 5프레임 → Normal', ...
         'T4 95점 이상 3프레임 → Good', 'T5 95점 이상 5프레임 → Good', 'T0 결과 2프레임 안 옴 → Bad'};
f = figure('Position', [20 20 1700 300 * numel(sids)], 'Visible', 'off');
tl = tiledlayout(f, numel(sids), 1, 'TileSpacing', 'compact', 'Padding', 'compact');
for q = 1:numel(sids)
    m = T.sid == sids{q}; k = T.k(m); sc = T.score_v1(m); s = st(m); t = tr(m); r = find(m, 1);
    ax = nexttile(tl); state_band_ver01(ax, k, s, S);
    if T.dur(r) > 0
        patch(ax, [-0.5 T.dur(r) - 0.5 T.dur(r) - 0.5 -0.5], [-5 -5 -1 -1], [0.35 0.35 0.35], 'EdgeColor', 'none');
    end
    for y = [95 85 80 60], yline(ax, y, '--', sprintf('%d', y), 'Color', [0.42 0.42 0.42], 'LabelHorizontalAlignment', 'left'); end
    plot(ax, k, sc, 'k.-', 'LineWidth', 1.3, 'MarkerSize', 9);
    up = true;
    for i = find(t > 0)'
        y = 112; if ~up, y = 104; end; up = ~up;
        text(ax, k(i), y, TRTXT{t(i)}, 'FontSize', 8, 'HorizontalAlignment', 'center', 'Color', S.col(s(i), :) * 0.85);
    end
    xlim(ax, [k(1) - 0.5, k(end) + 0.5]); ylim(ax, [-6 118]); ylabel(ax, '신뢰도 점수');
    title(ax, sprintf('%s %s (구간 %d) — 배경 = 상태 · 아래 회색 막대 = 교란이 들어간 프레임', sids{q}, T.name(r), T.window(r)), 'FontWeight', 'normal');
end
xlabel(ax, '프레임 (0 = 교란 시작)');
exportgraphics(f, fullfile(S.out, '시나리오_예시_ver01.png'), 'Resolution', 110); close(f);
end
