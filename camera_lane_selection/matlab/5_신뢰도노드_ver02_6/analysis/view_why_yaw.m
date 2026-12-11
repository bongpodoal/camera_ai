function Tb = view_why_yaw()
%VIEW_WHY_YAW  왜 "곡선 1.2 °/s 이상 · 직선 0.5 °/s 미만" 인지: 0.1~5.0 °/s 의 모든 조합을 한 화면에서 비교
%   위 왼쪽  : 색 지도. 가로 = 곡선 기준, 세로 = 직선 기준, 색 = 정확도. 칸을 누르면 그 조합의 수치
%   위 오른쪽: 직선 기준을 고정하고 곡선 기준만 바꿨을 때 (직선 맞힘 · 곡선 맞힘 · 정확도)
%   아래 왼쪽: 곡선 기준을 고정하고 직선 기준만 바꿨을 때
%   아래 오른쪽: 1 · 2 · 3 · 4 · 5 °/s 같은 대표 값 비교표
%   3초 평균 · 3초 연속(M=15, N=15) 에서 비교. 데이터: 결과/yaw_sweep_two.csv (sweep_yaw_two.py)
HERE = fileparts(mfilename('fullpath'));
A = readtable(fullfile(HERE, '결과', 'yaw_sweep_two.csv'));
S = A(A.M == 15 & A.N == 15, :);
ON = 0.1:0.1:5; Z = nan(numel(ON)); ix = @(x) round(x * 10);
for k = 1:height(S), Z(ix(S.off(k)), ix(S.on(k))) = S.acc(k); end
get = @(on, off) S(ix(S.on) == ix(on) & ix(S.off) == ix(off), :);
[~, b] = max(S.acc); bon = S.on(b); boff = S.off(b);
fprintf('전체 %d개 조합 (3초 평균 · 3초 연속 %d개) 중 최고: 곡선 %.1f · 직선 %.1f · 정확도 %.3f\n', height(A), height(S), bon, boff, S.acc(b));

f = figure('Name', '왜 이 기준값인가', 'NumberTitle', 'off', 'Color', 'w', 'Position', [40 50 1560 920]);
a1 = axes(f, 'Position', [0.045 0.55 0.40 0.39]); hold(a1, 'on');
h = imagesc(a1, ON, ON, Z); set(h, 'AlphaData', ~isnan(Z), 'ButtonDownFcn', @onClick);
set(a1, 'YDir', 'normal'); axis(a1, [0.05 5.05 0.05 5.05]); colormap(a1, turbo); cb = colorbar(a1); cb.Label.String = '정확도 (0.5 = 찍은 수준)';
xlabel(a1, '곡선 기준: 이 값 이상이면 곡선 (°/s)'); ylabel(a1, '직선 기준: 이 값 미만이면 직선 (°/s)');
title(a1, '① 모든 조합의 정확도 (빨갈수록 좋음 · 흰 곳은 불가능한 조합)');
plot(a1, bon, boff, 'ko', 'MarkerSize', 13, 'LineWidth', 2.5);
text(a1, bon + 0.15, boff, sprintf('최고 %.1f / %.1f = %.3f', bon, boff, S.acc(b)), 'FontWeight', 'bold');
mk = plot(a1, bon, boff, 'ks', 'MarkerSize', 10, 'LineWidth', 1.5);
pick = text(a1, 0.2, 4.7, '칸을 누르면 수치가 나옵니다', 'FontSize', 11, 'BackgroundColor', 'w');

a2 = axes(f, 'Position', [0.55 0.55 0.43 0.39]);
cut(a2, sortrows(S(ix(S.off) == ix(boff), :), 'on'), 'on', bon, sprintf('② 직선 기준 %.1f 고정, 곡선 기준을 바꿈', boff), '곡선 기준 (°/s)');
a3 = axes(f, 'Position', [0.045 0.07 0.40 0.39]);
cut(a3, sortrows(S(ix(S.on) == ix(bon), :), 'off'), 'off', boff, sprintf('③ 곡선 기준 %.1f 고정, 직선 기준을 바꿈', bon), '직선 기준 (°/s)');

pairs = [bon boff; 0.5 0.5; 1 0.5; 1.5 0.5; 2 0.5; 3 0.5; 4 0.5; 5 0.5; 1 1; 2 1; 3 2; 5 3];
C = cell(size(pairs, 1), 5);
for k = 1:size(pairs, 1)
    r = get(pairs(k, 1), pairs(k, 2));
    C(k, :) = {sprintf('%.1f', pairs(k, 1)), sprintf('%.1f', pairs(k, 2)), sprintf('%.3f', r.acc), sprintf('%.0f%%', 100 * r.straight_ok), sprintf('%.0f%%', 100 * r.curve_ok)};
end
uicontrol(f, 'Style', 'text', 'String', '④ 대표 값 비교 (첫 줄이 제안값)', 'Units', 'normalized', 'Position', [0.55 0.43 0.43 0.03], 'BackgroundColor', 'w', 'FontSize', 11, 'FontWeight', 'bold');
uitable(f, 'Data', C, 'ColumnName', {'곡선 기준', '직선 기준', '정확도', '직선 맞힘', '곡선 맞힘'}, 'Units', 'normalized', 'Position', [0.55 0.07 0.43 0.355], 'FontSize', 11, 'ColumnWidth', {110 110 110 110 110});
Tb = cell2table(C, 'VariableNames', {'곡선기준', '직선기준', '정확도', '직선맞힘', '곡선맞힘'});
if nargout == 0, clear Tb; end

    function cut(a, s, key, mark, name, xl)
        hold(a, 'on'); x = s.(key);
        p1 = plot(a, x, 100 * s.straight_ok, 'Color', [0.29 0.47 0.78], 'LineWidth', 1.8);
        p2 = plot(a, x, 100 * s.curve_ok, 'Color', [0.96 0.60 0.20], 'LineWidth', 1.8);
        p3 = plot(a, x, 100 * s.acc, 'k', 'LineWidth', 2.8);
        xline(a, mark, 'r', sprintf('%.1f', mark), 'LineWidth', 1.5, 'LabelVerticalAlignment', 'bottom');
        yline(a, 50, ':'); ylim(a, [0 105]); xlim(a, [0 max(x)]); grid(a, 'on'); box(a, 'on'); title(a, name); xlabel(a, xl); ylabel(a, '%');
        legend(a, [p1 p2 p3], {'직선을 맞힌 비율', '곡선을 맞힌 비율', '정확도 (둘의 평균)'}, 'Location', 'east');
    end

    function onClick(~, e)
        on = round(e.IntersectionPoint(1) * 10) / 10; off = round(e.IntersectionPoint(2) * 10) / 10;
        r = get(on, off); if isempty(r), return; end
        mk.XData = on; mk.YData = off;
        pick.String = sprintf('곡선 %.1f · 직선 %.1f : 정확도 %.3f (직선 %.0f%% · 곡선 %.0f%%)', on, off, r.acc, 100 * r.straight_ok, 100 * r.curve_ok);
    end
end
