function view_gps_each()
%VIEW_GPS_EACH  직선과 곡선을 따로 보기 (GPS 정답: 반경 100 m 이하 = 곡선, 요레이트 = 3초 평균 크기)
%   왼쪽 열 = 직선, 오른쪽 열 = 곡선.
%   위  : 그 구간 시간만 모은 요레이트 분포와, 기준값 아래(직선) / 이상(곡선)인 시간의 비율. 판정 규칙 없이 값 자체
%   아래: 그 기준값을 0 ~ 10 으로 0.1 씩 바꿈. 다른 쪽 기준값은 고정하지 않고 값마다 가장 좋은 것을 자동 선택
%   데이터: 결과/gps_frames.csv (gps_truth_sweep.py).  저장: 결과/GPS_직선곡선_각각.png · .csv
HERE = fileparts(mfilename('fullpath')); OUT = fullfile(HERE, '결과');
F = readtable(fullfile(OUT, 'gps_frames.csv'));
v = F.yaw_v; isC = F.truth100 == 1; N = 15;
x = (0:100)' / 10; n = numel(x);
% ---- 두 기준의 모든 조합 (직선 기준 <= 곡선 기준)
ST = nan(n); CV = nan(n);                                      % (직선 기준, 곡선 기준)
for j = 1:n
    for i = 1:j
        md = run_(v, x(j), x(i), N);
        ST(i, j) = mean(~md(~isC)); CV(i, j) = mean(md(isC));
    end
end
ACC = (ST + CV) / 2;
[aOff, kOff] = max(ACC, [], 2);                                % 직선 기준마다 가장 좋은 곡선 기준
[aOn, kOn] = max(ACC, [], 1); aOn = aOn(:); kOn = kOn(:);      % 곡선 기준마다 가장 좋은 직선 기준
stOff = ST(sub2ind([n n], (1:n)', kOff)); cvOff = CV(sub2ind([n n], (1:n)', kOff));
stOn = ST(sub2ind([n n], kOn, (1:n)')); cvOn = CV(sub2ind([n n], kOn, (1:n)'));
[~, io] = max(aOff); [~, ic] = max(aOn);
T = table(x, round(100 * stOff, 1), round(100 * cvOff, 1), round(100 * aOff, 1), x(kOff), round(100 * stOn, 1), round(100 * cvOn, 1), round(100 * aOn, 1), x(kOn), ...
    'VariableNames', {'기준값', '직선기준_직선맞힘', '직선기준_곡선맞힘', '직선기준_정확도', '직선기준_짝_곡선기준', '곡선기준_직선맞힘', '곡선기준_곡선맞힘', '곡선기준_정확도', '곡선기준_짝_직선기준'});
writetable(T, fullfile(OUT, 'GPS_직선곡선_각각.csv'), 'Encoding', 'UTF-8');
below = arrayfun(@(t) mean(v(~isC) < t), x); above = arrayfun(@(t) mean(v(isC) >= t), x);
q = @(a, p) interp1(linspace(0, 100, numel(a)), sort(a), p);
fprintf('직선 시간 요레이트 중앙값 %.2f (25~75%% : %.2f~%.2f) · 곡선 시간 중앙값 %.2f (%.2f~%.2f)\n', median(v(~isC)), q(v(~isC), 25), q(v(~isC), 75), median(v(isC)), q(v(isC), 25), q(v(isC), 75));
for t = [0.4 0.5 1 1.5 2 3], j = round(t * 10) + 1; fprintf('  %.1f : 직선 시간 중 이 값 미만 %.0f%% · 곡선 시간 중 이 값 이상 %.0f%%\n', t, 100 * below(j), 100 * above(j)); end
fprintf('직선 기준 최고 %.1f (짝 곡선 %.1f) %.1f%% · 곡선 기준 최고 %.1f (짝 직선 %.1f) %.1f%%\n', x(io), x(kOff(io)), 100 * aOff(io), x(ic), x(kOn(ic)), 100 * aOn(ic));

BLUE = [0.29 0.47 0.78]; ORG = [0.96 0.60 0.20];
f = figure('Name', 'GPS 정답 · 직선과 곡선 각각', 'NumberTitle', 'off', 'Color', 'w', 'Position', [30 40 1600 930]);
tl = tiledlayout(f, 2, 2, 'TileSpacing', 'compact', 'Padding', 'compact');
top_(nexttile(tl), v(~isC), x, below, BLUE, sprintf('① 직선 구간만 (%.0f초): 요레이트가 어떤 값인가', nnz(~isC) / 5), '그 값 미만인 시간의 비율');
top_(nexttile(tl), v(isC), x, above, ORG, sprintf('② 곡선 구간만 (%.0f초): 요레이트가 어떤 값인가', nnz(isC) / 5), '그 값 이상인 시간의 비율');
bottom_(nexttile(tl), x, stOff, cvOff, aOff, io, '③ 직선 기준을 0 ~ 10 으로 (곡선 기준은 값마다 가장 좋은 것)', '직선 기준: 이 값 미만이면 직선 (°/s)');
bottom_(nexttile(tl), x, stOn, cvOn, aOn, ic, '④ 곡선 기준을 0 ~ 10 으로 (직선 기준은 값마다 가장 좋은 것)', '곡선 기준: 이 값 이상이면 곡선 (°/s)');
exportgraphics(f, fullfile(OUT, 'GPS_직선곡선_각각.png'), 'Resolution', 100);

    function top_(a, y, xx, ratio, col, name, rname)
        yyaxis(a, 'left'); histogram(a, min(y, 9.99), 0:0.2:10, 'Normalization', 'percentage', 'FaceColor', col, 'FaceAlpha', 0.55);
        ylabel(a, '시간 비율 (막대, %)'); a.YAxis(1).Color = col * 0.8;
        yyaxis(a, 'right'); plot(a, xx, 100 * ratio, 'k', 'LineWidth', 2); ylim(a, [0 105]); ylabel(a, [rname ' (검은 선, %)']); a.YAxis(2).Color = 'k';
        med = median(y); xline(a, med, 'r', sprintf('중앙값 %.2f', med), 'LineWidth', 1.5, 'LabelVerticalAlignment', 'middle');
        xlim(a, [0 10]); set(a, 'XTick', 0:0.5:10); grid(a, 'on'); title(a, name); xlabel(a, '3초 평균 |요레이트| (°/s)');
    end
    function bottom_(a, xx, s, c, acc, ib, name, xl)
        hold(a, 'on'); grid(a, 'on'); box(a, 'on');
        p1 = plot(a, xx, 100 * s, '-', 'Color', BLUE, 'LineWidth', 1.6);
        p2 = plot(a, xx, 100 * c, '-', 'Color', ORG, 'LineWidth', 1.6);
        p3 = plot(a, xx, 100 * acc, 'k-o', 'LineWidth', 2, 'MarkerSize', 3, 'MarkerFaceColor', 'k');
        plot(a, xx(ib), 100 * acc(ib), 'rp', 'MarkerSize', 17, 'MarkerFaceColor', 'r');
        text(a, xx(ib) + 0.25, 100 * acc(ib) + 11, sprintf('최고 %.1f °/s : %.1f%%', xx(ib), 100 * acc(ib)), 'Color', 'r', 'FontWeight', 'bold', 'BackgroundColor', 'w');
        yline(a, 50, ':'); xlim(a, [-0.1 10.1]); ylim(a, [0 105]); set(a, 'XTick', 0:0.5:10); title(a, name); xlabel(a, xl); ylabel(a, '%');
        legend(a, [p1 p2 p3], {'직선을 맞힌 비율', '곡선을 맞힌 비율', '정확도 (둘의 평균)'}, 'Location', 'east');
    end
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
