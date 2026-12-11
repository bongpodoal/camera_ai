function view_weight_sweep()
%VIEW_WEIGHT_SWEEP  과거 비중에 따른 직선 · 곡선 구간의 선 품질 그래프 (weight_sweep.m 을 먼저 실행)
HERE = fileparts(mfilename('fullpath'));
T = readtable(fullfile(HERE, '결과', 'weight_sweep.csv'), 'Encoding', 'UTF-8', 'TextType', 'string');
cur = T(T.kind == "직선곡선" & T.c0_straight == 0.4 & T.c0_curve == 0.4, :);          % 지금 값
draw(T(T.kind == "위치", :), "c0_straight", '가중치 비교 1 - 위치(C0)', '위치(C0) 과거 비중', '35', '3.5 m 앞', cur, true);
draw(T(T.kind == "모양", :), "shape", '가중치 비교 2 - 모양(C1~C3)', '모양(C1·C2·C3 같은 값) 과거 비중', '80', '8 m 앞', cur, false);
end

function draw(T, key, name, xname, tag, where, cur, isPos)
delete(findall(0, 'Type', 'figure', 'Name', name));
pos = [80 60 900 700]; if ~isPos, pos = [200 40 900 700]; end
f = figure('Name', name, 'NumberTitle', 'off', 'Color', 'w', 'Position', pos);
tl = tiledlayout(f, 2, 1, 'TileSpacing', 'compact', 'Padding', 'compact');
title(tl, sprintf('%s 에 따른 직선·곡선 구간 (%s에서 잼, 낮을수록 좋음)', xname, where));
x = T.(key); col = [0 0.447 0.741; 0.85 0.325 0.098];
Y = {'err', 'T7 실측선과의 차이 [m] (뒤처짐)'; 'jit', '흔들림 [m]'};
for i = 1:2
    ax = nexttile(tl); hold(ax, 'on'); grid(ax, 'on');
    st = sprintf('%s_st_%s', Y{i, 1}, tag); cv = sprintf('%s_cv_%s', Y{i, 1}, tag);
    plot(ax, x, T.(st), '-o', 'Color', col(1, :), 'LineWidth', 1.8); plot(ax, x, T.(cv), '-o', 'Color', col(2, :), 'LineWidth', 1.8);
    legend(ax, {'직선', '곡선'}, 'Location', 'north', 'AutoUpdate', 'off');
    title(ax, Y{i, 2}); xlabel(ax, [xname ' (0 = 현재 값만 씀)']); xlim(ax, [0 0.9]);
    if isPos
        xline(ax, 0.4, '--k', '지금 0.4', 'LabelVerticalAlignment', 'bottom');
    else                                                       % 지금 값(0.4 · 0.7 · 0.8)은 가로 점선
        yline(ax, cur.(st), '--', '지금(직선)', 'Color', col(1, :), 'LabelHorizontalAlignment', 'left');
        yline(ax, cur.(cv), ':', '지금(곡선)', 'Color', col(2, :), 'LabelHorizontalAlignment', 'right', 'LineWidth', 1.5);
    end
end
end
