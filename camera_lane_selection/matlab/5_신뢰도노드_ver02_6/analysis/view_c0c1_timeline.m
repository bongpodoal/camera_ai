function view_c0c1_timeline(tRange, savePng)
%VIEW_C0C1_TIMELINE  C0 가중치별 결과를 영상 전체 시간축에서 한 번에 봄 — 아래 두 칸을 왼쪽/오른쪽이 아니라 C0 · C1 로 나눔
%   view_c0c1_timeline                 전체 (확대 · 이동은 그림에서, 가로축은 모든 칸이 같이 움직임)
%   view_c0c1_timeline([300 360])      처음부터 이 시간(초) 범위로 확대
%   view_c0c1_timeline(범위, true)     결과/ 에 png 로 저장 (이름에 선 종류 · 범위 포함)
%   위에서 아래: 구간 · 확정판 상태 / [A] 보일 때 과거 비중별 선 튐 시각 · 누적 / [B] 안 보일 때 과거 비중별 선 튐 시각 · 누적 / C0 (옆 위치) / C1 (기울기)
%   C0 · C1 칸은 왼쪽 아래 메뉴로 "어느 선"(경로 · 왼쪽 · 오른쪽)과 "A / B"를 고름. 굵은 검정 = 확정값
%   회색 점 = T7 실측(왼쪽 · 오른쪽을 고를 때만. 경로에는 실측이 없음)
%   선 튐 = 3.5 m 앞 선 위치가 다음 프레임에서 0.3 m 넘게 바뀜(같은 구간 안, 좌우 따로 셈). 범례 숫자 = 구간별 튐 횟수
%   C0 = 선의 옆 위치(m), C1 = 선의 기울기(진행 방향과 이루는 각, rad). 위치 변환 없이 노드가 내보내는 계수 그대로
%   데이터: sweep_c0_weights 가 만든 결과/c0w_*.mat + 확정판 결과(결과/앞3p5_node_cache.mat)
HERE = fileparts(mfilename('fullpath')); OUT = fullfile(HERE, '결과'); FPS = 5;
D = fullfile(fileparts(HERE), 'out');
Q = load(fullfile(OUT, '앞3p5_node_cache.mat'), 'R'); R = Q.R; N = height(R); t = (R.frame - R.frame(1)) / FPS;
In = readtable(fullfile(D, 'inputs.csv'), 'Encoding', 'UTF-8');
at = @(c) c(:, 1) + 3.5 * c(:, 2) + 3.5^3 * c(:, 4) + 3.5^2 * c(:, 3);
rawM = struct('path', nan(N, 2), 'left', In{:, {'tl0', 'tl1'}}, 'right', In{:, {'tr0', 'tr1'}});
rawM.left(R.srcL ~= 1, :) = NaN; rawM.right(R.srcR ~= 1, :) = NaN;
NAME = ["직선" "곡선" "차선 없음"]; COL = [0.55 0.75 1.00; 1.00 0.70 0.35; 0.65 0.65 0.65];
seg = 1 + (R.road_mode == 1); noSee = R.srcL ~= 1 & R.srcR ~= 1; d = diff([0; noSee; 0]); a = find(d == 1); b = find(d == -1) - 1;
for k = 1:numel(a), if b(k) - a(k) + 1 >= FPS, seg(a(k):b(k)) = 3; end, end
same = [seg(2:end) == seg(1:end-1); false];                        % 다음 프레임과 같은 구간인 프레임
if nargin < 1, tRange = []; end, if nargin < 2, savePng = false; end
full = isempty(tRange);
LINES = {'path', 'left', 'right'}; LNAME = {'경로', '왼쪽 선', '오른쪽 선'}; sel = struct('line', 1, 'set', 1);

F = dir(fullfile(OUT, 'c0w_*.mat')); S = struct('A', [], 'B', []);
for i = 1:numel(F)
    r = load(fullfile(F(i).folder, F(i).name)); L = at(r.left); Rr = at(r.right);
    jl = [abs(diff(L)); 0] > 0.3 & same; jr = [abs(diff(Rr)); 0] > 0.3 & same; jl(isnan(jl)) = false; jr(isnan(jr)) = false;
    v = struct('w', 0, 'jl', jl, 'jr', jr, 'cnt', [sum(jl(seg == 1)) + sum(jr(seg == 1)), sum(jl(seg == 2)) + sum(jr(seg == 2)), sum(jl(seg == 3)) + sum(jr(seg == 3))], ...
        'path', r.path(:, 1:2), 'left', r.left(:, 1:2), 'right', r.right(:, 1:2));
    if abs(r.pu - 0.6) < 1e-9, v.w = r.pv; S.A = [S.A v]; end
    if abs(r.pv - 0.4) < 1e-9 && abs(r.pu - 0.6) > 1e-9, v.w = r.pu; S.B = [S.B v]; end
    if abs(r.pv - 0.4) < 1e-9 && abs(r.pu - 0.6) < 1e-9, v.w = r.pu; S.B = [S.B v]; end        % 확정값은 A · B 둘 다
end
assert(~isempty(S.A) && ~isempty(S.B), 'c0w_*.mat 가 없음: sweep_c0_weights 를 먼저 실행');
[~, o] = sort([S.A.w]); S.A = S.A(o); [~, o] = sort([S.B.w]); S.B = S.B(o);
base = struct('A', 0.4, 'B', 0.6);
PAL = [0.85 0.37 0.01; 0.46 0.44 0.70; 0.11 0.62 0.47; 0.65 0.46 0.11; 0.12 0.47 0.71; 0.91 0.16 0.54];      % 6가지 구분 색 (확정값은 검정으로 바꿈)

f = figure('Color', 'w', 'Position', [40 40 1700 1000], 'Visible', iff_(savePng, 'off', 'on'));
tl = tiledlayout(f, 16, 1, 'TileSpacing', 'compact', 'Padding', 'compact');
ttlh = title(tl, '');
ax = gobjects(1, 7);
ax(1) = nexttile(tl, 1, [2 1]); hold(ax(1), 'on'); band_(ax(1), t, seg, COL, [0.5 3.5]);
stairs(ax(1), t, R.state, 'k', 'LineWidth', 1, 'HandleVisibility', 'off'); yticks(ax(1), 1:3); yticklabels(ax(1), {'Good', 'Normal', 'Bad'}); set(ax(1), 'YDir', 'reverse'); ylabel(ax(1), '확정판 상태');
for s = 1:3, patch(ax(1), NaN, NaN, COL(s, :), 'DisplayName', NAME(s)); end, legend(ax(1), 'Location', 'eastoutside');
sets = {'A', 'B'}; rowAt = [3 8]; ttl = {'[A] 보일 때 (과거:현재)', '[B] 안 보일 때 (현재:과거)'};
for q = 1:2
    V = S.(sets{q}); nV = numel(V);
    axs = nexttile(tl, rowAt(q), [3 1]); hold(axs, 'on'); band_(axs, t, seg, COL, [0.3 nV + 0.7]); ax(2 * q) = axs;
    for k = 1:nV
        c = PAL(min(k, 6), :); if abs(V(k).w - base.(sets{q})) < 1e-9, c = [0 0 0]; end
        j = find(V(k).jl | V(k).jr); plot(axs, t(j), k * ones(size(j)), '|', 'Color', c, 'MarkerSize', 9, 'LineWidth', 1.2, 'HandleVisibility', 'off');
    end
    set(axs, 'YDir', 'reverse'); ylim(axs, [0.3 nV + 0.7]); yticks(axs, 1:nV); yticklabels(axs, arrayfun(@(v) lab_(v.w, sets{q}), V, 'UniformOutput', false)); ylabel(axs, {ttl{q}, '선 튐 시각'});
    axc = nexttile(tl, rowAt(q) + 3, [2 1]); hold(axc, 'on'); band_(axc, t, seg, COL, [0 1e4]); ax(2 * q + 1) = axc; mx = 1;
    for k = 1:nV
        c = PAL(min(k, 6), :); lw = 1; if abs(V(k).w - base.(sets{q})) < 1e-9, c = [0 0 0]; lw = 2.2; end
        cs = cumsum(V(k).jl + V(k).jr); mx = max(mx, cs(end));
        stairs(axc, t, cs, 'Color', c, 'LineWidth', lw, 'DisplayName', sprintf('%s%s  직선 %d · 곡선 %d · 없음 %d', lab_(V(k).w, sets{q}), iff_(lw > 2, ' (확정)', ''), V(k).cnt));
    end
    ylim(axc, [0 mx * 1.05]); ylabel(axc, '누적 튐'); legend(axc, 'Location', 'eastoutside');
end
H = cell(2, 2);
for q = 1:2                                                         % q = 1: C0 칸, q = 2: C1 칸
    axp = nexttile(tl, 13 + 2 * (q - 1), [2 1]); hold(axp, 'on'); band_(axp, t, seg, COL, [-10 10]); ax(5 + q) = axp;
    H{q, 3} = plot(axp, t, nan(N, 1), '.', 'Color', [0.45 0.45 0.45], 'MarkerSize', 6, 'DisplayName', 'T7 실측');
    for k = 1:6, H{q, 1}(k) = plot(axp, t, nan(N, 1), '-', 'Color', PAL(k, :), 'LineWidth', 1, 'DisplayName', '-'); end
    H{q, 2} = axp;
end
ax(7) = H{2, 2}; xlabel(ax(7), '시간 (초)');
draw_pos_();
if ~savePng
    uicontrol(f, 'Style', 'popupmenu', 'String', {'C0·C1: 경로', 'C0·C1: 왼쪽 선', 'C0·C1: 오른쪽 선'}, 'Position', [10 32 200 24], 'Callback', @(s, ~) set_(s, 'line'));
    uicontrol(f, 'Style', 'popupmenu', 'String', {'가중치: [A] 보일 때 과거 비중', '가중치: [B] 안 보일 때 과거 비중'}, 'Position', [10 8 260 24], 'Callback', @(s, ~) set_(s, 'set'));
end
linkaxes(ax, 'x'); if isempty(tRange), tRange = [t(1) t(end)]; end, xlim(ax(1), tRange);
if savePng
    nm = fullfile(OUT, sprintf('C0C1_시간축_%s_%s.png', iff_(full, '전체', sprintf('%d_%d초', round(tRange(1)), round(tRange(2)))), LINES{sel.line}));
    exportgraphics(f, nm, 'Resolution', 110); close(f); fprintf('저장: %s\n', nm);
end
    function set_(s, key)
        sel.(key) = s.Value; draw_pos_();
    end
    function draw_pos_()
        key = sets{sel.set}; V = S.(key); nV = numel(V); ln = LINES{sel.line}; raw = rawM.(ln);
        ttlh.String = sprintf('C0 가중치별 비교 — 영상 전체 시간축 (파랑 직선 · 주황 곡선 · 회색 차선 없음) · 아래 두 칸: %s의 C0 · C1, %s', LNAME{sel.line}, iff_(sel.set == 1, '보일 때 과거 비중을 바꿈', '안 보일 때 과거 비중을 바꿈'));
        for q = 1:2
            set(H{q, 3}, 'YData', raw(:, q), 'HandleVisibility', iff_(all(isnan(raw(:, q))), 'off', 'on'));
            allv = raw(:, q);
            for k = 1:6
                h = H{q, 1}(k);
                if k > nV, set(h, 'YData', nan(N, 1), 'DisplayName', ' '); continue; end
                y = V(k).(ln)(:, q); allv = [allv; y]; lw = 1; c = PAL(k, :);
                if abs(V(k).w - base.(key)) < 1e-9, lw = 2.2; c = [0 0 0]; end
                set(h, 'YData', y, 'Color', c, 'LineWidth', lw, 'DisplayName', [lab_(V(k).w, key) iff_(lw > 2, ' (확정)', '')]);
            end
            allv = allv(~isnan(allv)); pad = 0.1 * (prctile(allv, 99.8) - prctile(allv, 0.2)) + 1e-3;
            set(H{q, 2}, 'YLim', [prctile(allv, 0.2) - pad, prctile(allv, 99.8) + pad]);
            ylabel(H{q, 2}, sprintf('%s %s', LNAME{sel.line}, iff_(q == 1, 'C0 (옆 위치, m)', 'C1 (기울기, rad)')));
            legend(H{q, 2}, 'Location', 'eastoutside');
        end
    end
end
function s = lab_(w, set_)
    p = round(10 * w); if set_ == "A" || strcmp(set_, 'A'), s = sprintf('%d:%d', p, 10 - p); else, s = sprintf('%d:%d', 10 - p, p); end
end
function band_(ax, t, seg, col, yl)
    d = [true; diff(seg) ~= 0]; a = find(d); b = [a(2:end) - 1; numel(seg)];
    for k = 1:numel(a), patch(ax, [t(a(k)) t(b(k)) t(b(k)) t(a(k))], yl([1 1 2 2]), col(seg(a(k)), :), 'FaceAlpha', 0.25, 'EdgeColor', 'none', 'HandleVisibility', 'off'); end
end
function v = iff_(c, a, b), if c, v = a; else, v = b; end, end
