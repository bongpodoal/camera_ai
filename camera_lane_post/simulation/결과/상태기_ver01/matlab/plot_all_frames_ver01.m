function T = plot_all_frames_ver01(runDir)
%PLOT_ALL_FRAMES_VER01  RGB 시나리오 162개 × 70프레임 = 11,340장 모든 프레임의 상태를 한 장에
%   세로 3줄 = Good / Normal / Bad, 가로 = 프레임 순서(시나리오를 차례로 이어 붙임), 위 글자 = 전환(T1~T5)
%   결과: 결과_matlab/모든프레임_상태_ver01.png
S = style_ver01(runDir);
T = read_scen_ver01(S);
[st, tr] = lane_state_machine_ver01(T.score_v1, T.valid == 1, findgroups(T.sid));
fprintf('[RGB 시나리오] MATLAB 상태기 = Python 상태기: %d / %d 프레임 같음\n', sum(st == T.state_py), height(T));
N = height(T); cnt = arrayfun(@(k) sum(st == k), 1:3);
lane = [3 2 1];                     % Good 위 · Normal 가운데 · Bad 아래
PER = 27 * 70; NP = ceil(N / PER);
f = figure('Position', [20 20 2400 360 * NP], 'Visible', 'off');
tl = tiledlayout(f, NP, 1, 'TileSpacing', 'compact', 'Padding', 'compact');
title(tl, sprintf(['모든 프레임 %d장의 상태 (RGB 시나리오 162개 × 70프레임, 차례로 이어 붙임 · v1 점수 · 1칸 = 1프레임)\n' ...
    'Good %d장 (%.1f%%) · Normal %d장 (%.1f%%) · Bad %d장 (%.1f%%)   ·   위 글자 = 상태가 바뀐 이유   ·   맨 아래 회색 = 교란이 들어간 프레임'], ...
    N, cnt(1), cnt(1) / N * 100, cnt(2), cnt(2) / N * 100, cnt(3), cnt(3) / N * 100), 'FontSize', 13);
for p = 1:NP
    a = (p - 1) * PER + 1; b = min(N, p * PER); ax = nexttile(tl); hold(ax, 'on');
    for k = 1:3
        patch(ax, [a - 0.5, b + 0.5, b + 0.5, a - 0.5], lane(k) + [-0.42 -0.42 0.42 0.42], S.col(k, :), 'FaceAlpha', 0.07, 'EdgeColor', 'none');
        idx = find(st(a:b) == k) + a - 1;
        draw_runs(ax, idx, lane(k), 0.42, S.col(k, :));
    end
    draw_runs(ax, find(T.perturbed(a:b) == 1) + a - 1, -0.62, 0.06, [0.6 0.6 0.6]);
    for i = a:70:b
        xline(ax, i - 0.5, ':', 'Color', [0.6 0.6 0.6]);
        text(ax, i + 35, -0.95, T.sid(i), 'HorizontalAlignment', 'center', 'FontSize', 7);
    end
    j = a; n_l = 0;                                           % 전환 글자 (붙은 것은 · 로 묶음)
    while j <= b
        if tr(j) > 0
            g = j; q = j + 1;
            while q <= b && q - g(end) <= 4 && T.sid(q) == T.sid(j)
                if tr(q) > 0, g(end + 1) = q; end %#ok<AGROW>
                q = q + 1;
            end
            lab = strjoin(S.trname(tr(g)), '·'); c = S.col(st(g(end)), :);
            text(ax, j, 2.62 + 0.28 * mod(n_l, 2), lab, 'FontSize', 6, 'Color', c); n_l = n_l + 1; j = g(end) + 1;
        else
            j = j + 1;
        end
    end
    xlim(ax, [a - 1, a + PER]); ylim(ax, [-1.15 3.1]); yticks(ax, [1 2 3]); yticklabels(ax, {'Bad', 'Normal', 'Good'});
    ax.XTick = []; ax.XColor = 'none'; box(ax, 'off');
    text(ax, a - 1, 3.05, sprintf('프레임 %d ~ %d', a, b), 'FontSize', 8, 'Color', [0.42 0.42 0.42], 'VerticalAlignment', 'bottom');
end
exportgraphics(f, fullfile(S.out, '모든프레임_상태_ver01.png'), 'Resolution', 110); close(f);
end

function draw_runs(ax, idx, yc, h, c)
if isempty(idx), return; end
br = [0; find(diff(idx) > 1); numel(idx)];
for r = 1:numel(br) - 1
    s = idx(br(r) + 1); e = idx(br(r + 1));
    patch(ax, [s - 0.5, e + 0.5, e + 0.5, s - 0.5], yc + [-h -h h h], c, 'EdgeColor', 'none');
end
end
