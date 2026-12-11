function view_gps_truth()
%VIEW_GPS_TRUTH  GPS 경로점의 도로 곡률로 만든 직선/곡선 정답과 요레이트 판정 비교
%   위 왼쪽  : GPS 경로 지도 (빨강 = 곡선, 반경 100 m 이하)
%   위 오른쪽: 방향 변화 — GPS 경로와 영상 추정이 같은 길인지
%   가운데   : 시간축 — 정답(주황) · 요레이트 값 · 최적 기준 판정 · 현재 C1 판정
%   아래     : 곡선 기준 1.0 ~ 5.0 의 정확도 (직선 기준 0.4 / 0.5, 3초 평균 · 3초 연속)
%   데이터: 결과/gps_route.csv · gps_frames.csv · gps_sweep.csv (gps_truth_sweep.py)
HERE = fileparts(mfilename('fullpath')); OUT = fullfile(HERE, '결과');
R = readtable(fullfile(OUT, 'gps_route.csv')); F = readtable(fullfile(OUT, 'gps_frames.csv')); A = readtable(fullfile(OUT, 'gps_sweep.csv'));
S = A(A.M == 15 & A.N == 15, :); ix = @(x) round(x * 10);
curveR = R.curv_deg_m >= rad2deg(1 / 100);

f = figure('Name', 'GPS 정답지 비교', 'NumberTitle', 'off', 'Color', 'w', 'Position', [30 40 1580 930]);
a = axes(f, 'Position', [0.035 0.66 0.25 0.30]); hold(a, 'on'); axis(a, 'equal'); grid(a, 'on'); box(a, 'on');
plot(a, R.east, R.north, 'Color', [0.35 0.50 0.80], 'LineWidth', 2);
e = R.east; n = R.north; e(~curveR) = NaN; n(~curveR) = NaN; plot(a, e, n, 'r', 'LineWidth', 4);
plot(a, R.east(1), R.north(1), 'ko', 'MarkerFaceColor', 'g', 'MarkerSize', 9); text(a, R.east(1) + 8, R.north(1), '출발');
title(a, 'GPS 경로 (빨강 = 반경 100 m 이하 곡선)'); xlabel(a, '동 (m)'); ylabel(a, '북 (m)');

b = axes(f, 'Position', [0.33 0.66 0.65 0.30]); hold(b, 'on'); grid(b, 'on'); box(b, 'on');
p1 = plot(b, R.s, R.head, 'k', 'LineWidth', 2.5); p2 = plot(b, F.pos_m, F.video_head, 'Color', [0.9 0.45 0], 'LineWidth', 1);
title(b, '진행 방향 변화: GPS 경로 vs 영상에서 추정한 값'); xlabel(b, '경로 거리 (m)'); ylabel(b, '누적 회전각 (°)'); xlim(b, [0 R.s(end)]);
legend(b, [p1 p2], {'GPS 경로', '영상 추정'}, 'Location', 'northwest');

c = axes(f, 'Position', [0.035 0.37 0.945 0.22]); hold(c, 'on'); box(c, 'on');
d = diff([0; F.truth100; 0]); s0 = find(d == 1); s1 = find(d == -1) - 1;
for k = 1:numel(s0), patch(c, F.t([s0(k) s1(k) s1(k) s0(k)]), [0 0 6 6], [0.99 0.82 0.55], 'EdgeColor', 'none', 'HandleVisibility', 'off'); end
q1 = plot(c, F.t, F.yaw_v, 'k'); q2 = plot(c, F.t, 4.2 + 0.7 * F.best, 'Color', [0 0.55 0], 'LineWidth', 1.4);
q3 = plot(c, F.t, 5.1 + 0.7 * F.c1, 'Color', [0.55 0.2 0.7], 'LineWidth', 1.1);
xlim(c, [0 F.t(end)]); ylim(c, [0 6]); xlabel(c, '시간 (초)'); ylabel(c, '3초 평균 |요레이트| (°/s)');
title(c, '주황 바탕 = GPS 정답이 곡선 · 위쪽 두 줄은 판정 (올라가면 곡선)');
legend(c, [q1 q2 q3], {'요레이트', '요레이트 최적 기준 판정', '현재 C1 판정'}, 'Location', 'northeast', 'Orientation', 'horizontal');

g = axes(f, 'Position', [0.035 0.06 0.945 0.24]); hold(g, 'on'); grid(g, 'on'); box(g, 'on');
offs = [0.4 0.5]; col = [0.82 0.1 0.1; 0.29 0.47 0.78]; h = gobjects(1, 2);
for k = 1:2
    q = sortrows(S(ix(S.off) == ix(offs(k)) & ix(S.on) >= 10, :), 'on');
    h(k) = plot(g, q.on, 100 * q.anchor100_acc, '-o', 'Color', col(k, :), 'LineWidth', 2, 'MarkerSize', 4, 'MarkerFaceColor', col(k, :));
    if k == 1
        text(g, q.on, 100 * q.anchor100_acc + 3, compose('%.0f', 100 * q.anchor100_acc), 'HorizontalAlignment', 'center', 'FontSize', 8);
        [m, i] = max(q.anchor100_acc); plot(g, q.on(i), 100 * m, 'rp', 'MarkerSize', 18, 'MarkerFaceColor', 'r');
    end
end
yline(g, 50, ':', '50% = 찍은 수준');
set(g, 'XTick', 1:0.1:5, 'XTickLabelRotation', 90, 'FontSize', 9); xlim(g, [0.95 5.05]); ylim(g, [45 90]);
xlabel(g, '곡선 기준 (°/s)'); ylabel(g, '정확도 (%)'); title(g, 'GPS 정답으로 다시 채점 (곡선 = 반경 100 m 이하)');
legend(g, h, compose('직선 기준 %.1f 미만', offs), 'Location', 'northeast');
exportgraphics(f, fullfile(OUT, 'GPS정답_요레이트.png'), 'Resolution', 100);
end
