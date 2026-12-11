function Tb = view_yaw_1to5()
%VIEW_YAW_1TO5  곡선 기준을 1.0 ~ 5.0 °/s 에서 0.1 단위로 바꿨을 때의 결과 그래프 (3초 평균 · 3초 연속)
%   위: 직선 기준 0.5 고정 — 직선 맞힘 · 곡선 맞힘 · 정확도, 41개 값 모두 점으로 표시
%   아래: 직선 기준을 0.3 / 0.5 / 0.7 / 1.0 으로 바꿨을 때의 정확도
%   데이터: 결과/yaw_sweep_two.csv (sweep_yaw_two.py).  저장: 결과/요레이트_곡선기준_1to5.png · .csv
HERE = fileparts(mfilename('fullpath')); OUT = fullfile(HERE, '결과');
A = readtable(fullfile(OUT, 'yaw_sweep_two.csv'));
S = A(A.M == 15 & A.N == 15, :); ix = @(x) round(x * 10);
on = (10:50)' / 10;
pick = @(off) sortrows(S(ix(S.off) == ix(off) & ix(S.on) >= 10, :), 'on');
r = pick(0.5); assert(height(r) == numel(on), '값이 빠짐');
Tb = table(on, round(100 * r.straight_ok, 1), round(100 * r.curve_ok, 1), round(r.acc, 3), 'VariableNames', {'곡선기준', '직선맞힘_퍼센트', '곡선맞힘_퍼센트', '정확도'});
writetable(Tb, fullfile(OUT, '요레이트_곡선기준_1to5.csv'), 'Encoding', 'UTF-8');

f = figure('Name', '곡선 기준 1.0 ~ 5.0', 'NumberTitle', 'off', 'Color', 'w', 'Position', [40 50 1560 900]);
tl = tiledlayout(f, 2, 1, 'TileSpacing', 'compact', 'Padding', 'compact');
a = nexttile(tl); hold(a, 'on'); grid(a, 'on'); box(a, 'on');
p1 = plot(a, on, 100 * r.straight_ok, '-o', 'Color', [0.29 0.47 0.78], 'LineWidth', 1.5, 'MarkerSize', 4);
p2 = plot(a, on, 100 * r.curve_ok, '-o', 'Color', [0.96 0.60 0.20], 'LineWidth', 1.5, 'MarkerSize', 4);
p3 = plot(a, on, 100 * r.acc, '-o', 'Color', 'k', 'LineWidth', 2.5, 'MarkerSize', 5, 'MarkerFaceColor', 'k');
text(a, on, 100 * r.acc - 5, compose('%.1f', 100 * r.acc), 'HorizontalAlignment', 'center', 'FontSize', 8);
[m, i] = max(r.acc);
plot(a, on(i), 100 * m, 'rp', 'MarkerSize', 18, 'MarkerFaceColor', 'r');
text(a, on(i) + 0.05, 100 * m + 7, sprintf('최고 %.1f °/s : %.1f%%', on(i), 100 * m), 'Color', 'r', 'FontWeight', 'bold');
yline(a, 50, ':', '50% = 찍은 수준');
set(a, 'XTick', on, 'XTickLabelRotation', 90, 'FontSize', 9); xlim(a, [0.95 5.05]); ylim(a, [0 105]); ylabel(a, '%');
title(a, '곡선 기준을 1.0 ~ 5.0 °/s 로 바꿨을 때 (직선 기준 0.5 고정, 숫자 = 정확도 %)');
legend(a, [p1 p2 p3], {'직선을 맞힌 비율', '곡선을 맞힌 비율', '정확도 (둘의 평균)'}, 'Location', 'east');

b = nexttile(tl); hold(b, 'on'); grid(b, 'on'); box(b, 'on');
offs = [0.3 0.5 0.7 1.0]; h = gobjects(1, numel(offs));
for k = 1:numel(offs)
    q = pick(offs(k)); h(k) = plot(b, q.on, 100 * q.acc, '-o', 'LineWidth', 1.4 + 1.4 * (offs(k) == 0.5), 'MarkerSize', 4);
end
yline(b, 50, ':');
set(b, 'XTick', on, 'XTickLabelRotation', 90, 'FontSize', 9); xlim(b, [0.95 5.05]); ylim(b, [40 80]);
xlabel(b, '곡선 기준: 이 값 이상이면 곡선 (°/s)'); ylabel(b, '정확도 (%)'); title(b, '직선 기준을 바꿔도 결과가 같은지');
legend(b, h, compose('직선 기준 %.1f 미만', offs), 'Location', 'northeast');
exportgraphics(f, fullfile(OUT, '요레이트_곡선기준_1to5.png'), 'Resolution', 100);
if nargout == 0, clear Tb; end
end
