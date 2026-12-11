function Tb = view_gps_0to10()
%VIEW_GPS_0TO10  GPS 경로 곡률(반경 100 m 이하 = 곡선)을 정답으로, 곡선 기준 0 ~ 10 °/s 를 0.1 단위로 시험
%   3초 평균 · 3초 연속.  위: 직선 기준 0.4 의 직선 맞힘 · 곡선 맞힘 · 정확도,  아래: 직선 기준 0.3 / 0.4 / 0.5 / 0.7 / 1.0
%   곡선 기준이 직선 기준보다 작은 칸은 직선 기준 = 곡선 기준 (기준 하나) 으로 계산
%   데이터: 결과/gps_frames.csv (gps_truth_sweep.py).  저장: 결과/GPS_곡선기준_0to10.png · .csv
HERE = fileparts(mfilename('fullpath')); OUT = fullfile(HERE, '결과');
F = readtable(fullfile(OUT, 'gps_frames.csv'));
v = F.yaw_v; isC = F.truth100 == 1; N = 15;
on = (0:100)' / 10; offs = [0.3 0.4 0.5 0.7 1.0]; main = 2;
acc = zeros(numel(on), numel(offs)); st = acc; cv = acc;
for k = 1:numel(offs)
    for i = 1:numel(on)
        md = run_(v, on(i), min(offs(k), on(i)), N);
        st(i, k) = mean(~md(~isC)); cv(i, k) = mean(md(isC)); acc(i, k) = (st(i, k) + cv(i, k)) / 2;
    end
end
Tb = table(on, round(100 * st(:, main), 1), round(100 * cv(:, main), 1), round(100 * acc(:, main), 1), 'VariableNames', {'곡선기준', '직선맞힘', '곡선맞힘', '정확도'});
writetable(Tb, fullfile(OUT, 'GPS_곡선기준_0to10.csv'), 'Encoding', 'UTF-8');
[m, ib] = max(acc(:, main));
fprintf('최고: 곡선 %.1f · 직선 %.1f = %.1f%% (직선 %.1f%% · 곡선 %.1f%%)\n', on(ib), offs(main), 100 * m, 100 * st(ib, main), 100 * cv(ib, main));
for x = [0 0.5 1 1.2 1.5 2 3 4 5 6 8 10]
    j = round(x * 10) + 1; fprintf('  %4.1f : 정확도 %.1f%% · 직선 %.1f%% · 곡선 %.1f%%\n', x, 100 * acc(j, main), 100 * st(j, main), 100 * cv(j, main));
end

f = figure('Name', 'GPS 정답 · 곡선 기준 0 ~ 10', 'NumberTitle', 'off', 'Color', 'w', 'Position', [40 50 1580 900]);
tl = tiledlayout(f, 2, 1, 'TileSpacing', 'compact', 'Padding', 'compact');
a = nexttile(tl); hold(a, 'on'); grid(a, 'on'); box(a, 'on');
p1 = plot(a, on, 100 * st(:, main), '-o', 'Color', [0.29 0.47 0.78], 'LineWidth', 1.4, 'MarkerSize', 3);
p2 = plot(a, on, 100 * cv(:, main), '-o', 'Color', [0.96 0.60 0.20], 'LineWidth', 1.4, 'MarkerSize', 3);
p3 = plot(a, on, 100 * acc(:, main), '-o', 'Color', 'k', 'LineWidth', 2.2, 'MarkerSize', 3.5, 'MarkerFaceColor', 'k');
text(a, on, 100 * acc(:, main) - 3, compose('%.0f', 100 * acc(:, main)), 'Rotation', 90, 'HorizontalAlignment', 'right', 'FontSize', 7);
plot(a, on(ib), 100 * m, 'rp', 'MarkerSize', 18, 'MarkerFaceColor', 'r');
text(a, on(ib) + 0.15, 100 * m + 9, sprintf('최고 %.1f °/s : %.1f%%', on(ib), 100 * m), 'Color', 'r', 'FontWeight', 'bold');
yline(a, 50, ':', '50% = 찍은 수준');
set(a, 'XTick', 0:0.2:10, 'XTickLabelRotation', 90, 'FontSize', 8); xlim(a, [-0.1 10.1]); ylim(a, [0 105]); ylabel(a, '%');
title(a, 'GPS 정답 (반경 100 m 이하 = 곡선) · 곡선 기준 0 ~ 10 °/s, 0.1 간격 (직선 기준 0.4, 숫자 = 정확도 %)');
legend(a, [p1 p2 p3], {'직선을 맞힌 비율', '곡선을 맞힌 비율', '정확도 (둘의 평균)'}, 'Location', 'east');

b = nexttile(tl); hold(b, 'on'); grid(b, 'on'); box(b, 'on'); h = gobjects(1, numel(offs));
for k = 1:numel(offs), h(k) = plot(b, on, 100 * acc(:, k), '-o', 'LineWidth', 1.2 + 1.4 * (k == main), 'MarkerSize', 3); end
yline(b, 50, ':');
set(b, 'XTick', 0:0.2:10, 'XTickLabelRotation', 90, 'FontSize', 8); xlim(b, [-0.1 10.1]); ylim(b, [40 90]);
xlabel(b, '곡선 기준: 이 값 이상이면 곡선 (°/s)'); ylabel(b, '정확도 (%)'); title(b, '직선 기준을 바꿔도 결과가 같은지 (곡선 기준이 더 작은 곳은 직선 기준 = 곡선 기준)');
legend(b, h, compose('직선 기준 %.1f 미만', offs), 'Location', 'northeast');
exportgraphics(f, fullfile(OUT, 'GPS_곡선기준_0to10.png'), 'Resolution', 100);
if nargout == 0, clear Tb; end
end

function md = run_(v, on, off, N)
md = false(numel(v), 1); m = false; a = 0; b = 0;
for k = 1:numel(v)
    if v(k) >= on, a = a + 1; b = 0; if a >= N, m = true; end
    elseif v(k) < off, b = b + 1; a = 0; if b >= N, m = false; end
    else, a = 0; b = 0;
    end
    md(k) = m;
end
end
