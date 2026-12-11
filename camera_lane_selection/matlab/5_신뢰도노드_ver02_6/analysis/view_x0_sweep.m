function view_x0_sweep()
%VIEW_X0_SWEEP  x0 (몇 m 앞 기준) 0.5~7.0 m 비교 그래프. x0_sweep.m 을 먼저 실행해야 함
HERE = fileparts(mfilename('fullpath'));
T = readtable(fullfile(HERE, '결과', 'x0_sweep.csv'), 'Encoding', 'UTF-8');
x = T.x0;

f = new_fig('x0 비교 1 - 신뢰도 상태', [60 80 1000 720]);
tl = tiledlayout(f, 2, 1, 'TileSpacing', 'compact', 'Padding', 'compact');
title(tl, '몇 m 앞 기준인가(x0)에 따른 신뢰도 상태  (표준영상 7,301프레임)');
ax = nexttile(tl); plot(ax, x, T.good, 'LineWidth', 1.8); deco(ax, 'Good 프레임 수 (많을수록 Good 이 오래감)', x);
ax = nexttile(tl); hold(ax, 'on');
plot(ax, x, T.normal, 'LineWidth', 1.8); plot(ax, x, T.bad, 'LineWidth', 1.8);
legend(ax, {'Normal', 'Bad'}, 'Location', 'best', 'AutoUpdate', 'off'); deco(ax, 'Normal · Bad 프레임 수', x);

f = new_fig('x0 비교 2 - 선의 안정성', [140 40 1000 720]);
tl = tiledlayout(f, 2, 1, 'TileSpacing', 'compact', 'Padding', 'compact');
title(tl, '몇 m 앞 기준인가(x0)에 따른 선의 안정성  (낮을수록 흔들림·오차가 작음)');
ax = nexttile(tl); hold(ax, 'on');
plot(ax, x, T.jump_lr_00, 'LineWidth', 1.8); plot(ax, x, T.jump_lr_35, 'LineWidth', 1.8);
legend(ax, {'0 m 위치에서 잼', '3.5 m 위치에서 잼'}, 'Location', 'best', 'AutoUpdate', 'off');
deco(ax, '좌우 선이 한 프레임에 0.3 m 넘게 튄 횟수', x);
ax = nexttile(tl); hold(ax, 'on');
plot(ax, x, T.reappear_med_00, 'LineWidth', 1.8); plot(ax, x, T.reappear_med_35, 'LineWidth', 1.8);
legend(ax, {'0 m 위치에서 잼', '3.5 m 위치에서 잼'}, 'Location', 'best', 'AutoUpdate', 'off');
deco(ax, '가려진 선이 다시 보일 때, 직전 가상선과의 거리 [m] (중앙값)', x);
end

function f = new_fig(name, pos)
delete(findall(0, 'Type', 'figure', 'Name', name));
f = figure('Name', name, 'NumberTitle', 'off', 'Position', pos, 'Color', 'w');
end

function deco(ax, ttl, x)
title(ax, ttl); grid(ax, 'on'); xlim(ax, [min(x) max(x)]);
set(ax, 'XTick', 0.5:0.5:7);
xlabel(ax, 'x0 [m]');
xline(ax, 3.5, '--k', '지금 3.5 m', 'HandleVisibility', 'off', 'LabelVerticalAlignment', 'bottom');
end
