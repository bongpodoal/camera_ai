function view_weight_box()
%VIEW_WEIGHT_BOX  구간(직선 · 곡선) 별 좌우 차선을 박스 플롯으로 비교 (weight_combo.m 을 먼저 실행)
%   그래프 1: 왼쪽 · 오른쪽 선이 기준선(T7 실측을 앞뒤 ±5프레임으로 평활)에서 벗어난 거리. 지금 값과 후보 A · B · C
%   그래프 2: 좌우 선의 간격(왼쪽 − 오른쪽, 3.5 m 앞), 지금 값
%   상자 = 가운데 50 %, 가운데 선 = 중앙값, 수염 = 이상값을 뺀 범위 (이상값 점은 그리지 않음)
HERE = fileparts(mfilename('fullpath')); H = fileparts(HERE); CD = fullfile(HERE, '결과', 'weight_cache');
T = sortrows(readtable(fullfile(H, 'out', 'inputs.csv'), 'Encoding', 'UTF-8'), 'frame');
src = [T.srcL, T.srcR]; raw = {T{:, {'tl0','tl1','tl2','tl3'}}, T{:, {'tr0','tr1','tr2','tr3'}}};
SET = ["지금 (0.4/0.4)" "A 위치 0.4/0.2" "B A+곡선 모양 0.5" "C A+곡선 모양 0.3"];
SEG = ["직선 왼쪽" "직선 오른쪽" "곡선 왼쪽" "곡선 오른쪽"];
R = cell(1, 4); for c = 1:4, S = load(fullfile(CD, sprintf('combo_%d.mat', c)), 'R'); R{c} = S.R; end
road = R{1}{15};

name = '구간별 좌우 차선 오차';
delete(findall(0, 'Type', 'figure', 'Name', name));
f = figure('Name', name, 'NumberTitle', 'off', 'Color', 'w', 'Position', [60 60 1100 720]);
tl = tiledlayout(f, 2, 1, 'TileSpacing', 'compact', 'Padding', 'compact');
title(tl, '구간별 좌우 차선이 기준선에서 벗어난 거리 [cm] (낮을수록 좋음)');
X = [3.5 8]; ttl = ["위치: 3.5 m 앞" "모양: 8 m 앞"];
for j = 1:2
    y = []; g = []; h = [];
    for k = 1:2
        ref = reference(at(raw{k}, X(j)), src(:, k), 5);
        for s = 0:1
            m = road == s & isfinite(ref);
            for c = 1:4, m = m & isfinite(at(R{c}{k}, X(j))); end          % 네 설정을 같은 프레임에서 비교
            for c = 1:4
                e = 100 * abs(at(R{c}{k}, X(j)) - ref); n = nnz(m);
                y = [y; e(m)]; g = [g; repmat(2 * s + k, n, 1)]; h = [h; repmat(c, n, 1)]; %#ok<AGROW>
                fprintf('MED %s | %s | %s | 중앙값 %.2f cm · 75%% %.2f cm | %d개\n', ttl(j), SEG(2 * s + k), SET(c), median(e(m)), prct(e(m), 75), n);
            end
        end
    end
    ax = nexttile(tl);
    boxchart(ax, categorical(g, 1:4, SEG), y, 'GroupByColor', categorical(h, 1:4, SET), 'MarkerStyle', 'none');
    grid(ax, 'on'); title(ax, ttl(j)); ylabel(ax, 'cm');
    top = 0; for a = 1:4, for c = 1:4, v = y(g == a & h == c); top = max(top, prct(v, 75) + 1.5 * (prct(v, 75) - prct(v, 25))); end, end
    ylim(ax, [0 1.05 * top]);
    legend(ax, 'Location', 'northeastoutside');
end

name = '구간별 좌우 차선 간격';
delete(findall(0, 'Type', 'figure', 'Name', name));
f = figure('Name', name, 'NumberTitle', 'off', 'Color', 'w', 'Position', [240 120 700 520]);
w = at(R{1}{1}, 3.5) - at(R{1}{2}, 3.5); m = isfinite(w) & isfinite(road);
ax = axes(f); boxchart(ax, categorical(road(m), [0 1], ["직선" "곡선"]), w(m), 'MarkerStyle', 'none'); grid(ax, 'on');
title(ax, '좌우 선의 간격 (왼쪽 − 오른쪽, 3.5 m 앞, 지금 값)'); ylabel(ax, 'm');
for s = 0:1
    v = w(m & road == s);
    fprintf('GAP %d | 중앙값 %.2f m · 25%% %.2f · 75%% %.2f | %d개\n', s, median(v), prct(v, 25), prct(v, 75), numel(v));
end
end

function p = prct(v, q)
v = sort(v(isfinite(v))); n = numel(v);
p = interp1((((1:n) - 0.5) / n).', v, q / 100, 'linear', 'extrap');
end

function r = reference(y, src, h)
n = numel(y); r = NaN(n, 1); ok = src == 1 & isfinite(y);
for k = find(ok).'
    i = (max(1, k - h):min(n, k + h)).'; i = i(ok(i));
    if nnz(i < k) < 2 || nnz(i > k) < 2 || any(abs(diff(y(i))) > 0.5), continue, end
    p = polyfit(i - k, y(i), 2); r(k) = p(3);
end
end

function y = at(p, x)
y = p(:, 1) + x * p(:, 2) + x^2 * p(:, 3) + x^3 * p(:, 4);
end
