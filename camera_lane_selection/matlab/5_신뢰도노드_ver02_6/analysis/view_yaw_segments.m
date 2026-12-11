function S = view_yaw_segments(th0)
%VIEW_YAW_SEGMENTS  직선 · 곡선 구간을 하나씩 같은 방식으로 비교해 요레이트 기준값(°/s)을 정하는 화면
%   view_yaw_segments          화면 열기 (기준값 0.3 °/s 에서 시작)
%   view_yaw_segments(0.5)     기준값 0.5 °/s 에서 시작
%   S = view_yaw_segments      구간 표도 돌려받음
%   위 = 구간마다 막대 하나(파랑 직선 · 주황 곡선, 값 순서). 빨간 선 = 기준값. 막대를 누르면 아래에 그 구간의 영상
%   '비교 값' : 구간 전체 평균 = |구간에서 돈 각도| / 시간 (지나간 뒤에 계산하는 값)
%               N초 평균의 중앙값 = 실시간으로 쓸 수 있는 최근 N초 평균(|값|)을 구간 안에서 모은 중앙값
%   긴 직선은 곡선 구간과 길이가 비슷하도록 50초 이하로 나눔
%   데이터: 결과/yaw_video.csv (yaw_from_video.py) · road_label.csv (make_road_label.py)
if nargin < 1, th0 = 0.3; end
FPS = 5; HERE = fileparts(mfilename('fullpath')); VDIR = 'C:\camera_ai\표준영상';
Y = readtable(fullfile(HERE, '결과', 'yaw_video.csv')); Lb = readtable(fullfile(HERE, 'road_label.csv'), 'TextType', 'string');
yaw = fillmissing(Y.yaw_deg_s, 'constant', 0); N = numel(yaw); t = (0:N-1)' / FPS;
[~, li] = ismember(Lb.frame, Y.frame); lab = Lb.label;

% ---- 구간 만들기 (같은 표시가 이어지는 장면, 장면 하나 = 앞뒤 2.5초)
seg = zeros(0, 3);                                             % [시작프레임번호 끝 곡선여부]
i = 1;
while i <= numel(lab)
    k = i; while k < numel(lab) && lab(k + 1) == lab(i), k = k + 1; end
    if lab(i) ~= "X"
        part = ceil((k - i + 1) / 10); edge = round(linspace(i, k + 1, part + 1));
        for p = 1:part
            seg(end + 1, :) = [max(1, li(edge(p)) - 12), min(N, li(edge(p + 1) - 1) + 12), lab(i) == "C"]; %#ok<AGROW>
        end
    end
    i = k + 1;
end
n = size(seg, 1); isC = seg(:, 3) == 1;
WIN = [0 2 5 10 20];                                           % 0 = 구간 전체 평균
NAME = ["구간 전체 평균" "2초 평균의 중앙값" "5초 평균의 중앙값" "10초 평균의 중앙값" "20초 평균의 중앙값"];
V = zeros(n, numel(WIN)); F = cell(1, numel(WIN));
for w = 1:numel(WIN)
    if WIN(w) > 0, F{w} = abs(movmean(yaw, [WIN(w) * FPS - 1, 0])); end
    for s = 1:n
        r = seg(s, 1):seg(s, 2);
        if WIN(w) == 0, V(s, w) = abs(mean(yaw(r))); else, V(s, w) = median(F{w}(r)); end
    end
end
turn = arrayfun(@(s) sum(yaw(seg(s, 1):seg(s, 2))) / FPS, (1:n)');
kind = repmat("직선", n, 1); kind(isC) = "곡선";
S = table((1:n)', kind, round(t(seg(:, 1))), round(t(seg(:, 2))), round(turn, 1), round(V(:, 1), 2), round(V(:, 2), 2), round(V(:, 3), 2), round(V(:, 4), 2), round(V(:, 5), 2), ...
    'VariableNames', {'번호', '정답', '시작_초', '끝_초', '돈각도_도', '구간평균', '창2초', '창5초', '창10초', '창20초'});
writetable(S, fullfile(HERE, '결과', 'yaw_구간비교.csv'), 'Encoding', 'UTF-8');

% ---- 화면
videos = {VideoReader(fullfile(VDIR, '표준데이터_20261204_0801_교내1바퀴_1of2_000100-003750_5fps.mp4')), ...
          VideoReader(fullfile(VDIR, '표준데이터_20261204_0801_교내1바퀴_2of2_003751-007400_5fps.mp4'))};
f = figure('Name', '요레이트 구간 비교', 'NumberTitle', 'off', 'Color', 'w', 'Position', [40 50 1600 920], 'MenuBar', 'none', 'ToolBar', 'figure');
uicontrol(f, 'Style', 'text', 'String', '비교 값', 'Units', 'normalized', 'Position', [0.01 0.955 0.05 0.028], 'BackgroundColor', 'w', 'FontSize', 11);
pop = uicontrol(f, 'Style', 'popupmenu', 'String', cellstr(NAME), 'Units', 'normalized', 'Position', [0.065 0.96 0.13 0.028], 'FontSize', 11);
uicontrol(f, 'Style', 'text', 'String', '기준값', 'Units', 'normalized', 'Position', [0.21 0.955 0.05 0.028], 'BackgroundColor', 'w', 'FontSize', 11);
sld = uicontrol(f, 'Style', 'slider', 'Min', 0, 'Max', 2.5, 'Value', th0, 'SliderStep', [0.01 / 2.5, 0.1 / 2.5], 'Units', 'normalized', 'Position', [0.265 0.96 0.30 0.028]);
head = uicontrol(f, 'Style', 'text', 'Units', 'normalized', 'Position', [0.575 0.945 0.42 0.048], 'BackgroundColor', 'w', 'FontSize', 11, 'HorizontalAlignment', 'left');
ax1 = axes(f, 'Position', [0.045 0.55 0.945 0.37]);
ax2 = axes(f, 'Position', [0.045 0.37 0.945 0.12]);
axI = gobjects(1, 3);
for q = 1:3, axI(q) = axes(f, 'Position', [0.005 + (q - 1) * 0.255, 0.01, 0.25, 0.30]); axis(axI(q), 'off'); end
info = uicontrol(f, 'Style', 'text', 'Units', 'normalized', 'Position', [0.775 0.01 0.22 0.30], 'BackgroundColor', 'w', 'FontSize', 11, 'HorizontalAlignment', 'left');
sel = 1; order = 1:n; thLine = gobjects(1, 2); mark = gobjects(1, 1);
set(pop, 'Callback', @(~, ~) redraw());
set(sld, 'Callback', @(~, ~) redraw());
addlistener(sld, 'ContinuousValueChange', @(~, ~) redraw());
redraw(); show(find(isC, 1));

    function redraw()
        w = pop.Value; th = round(sld.Value, 2); v = V(:, w);
        [~, order] = sort(v);
        cla(ax1); hold(ax1, 'on');
        c = repmat([0.29 0.47 0.78], n, 1); c(isC, :) = repmat([0.96 0.60 0.20], nnz(isC), 1);
        hb = bar(ax1, 1:n, v(order), 'FaceColor', 'flat', 'ButtonDownFcn', @onBar); hb.CData = c(order, :);
        wrong = (v(order) >= th) ~= isC(order);
        text(ax1, find(wrong), v(order(wrong)), '✕', 'Color', 'r', 'FontSize', 11, 'HorizontalAlignment', 'center', 'VerticalAlignment', 'bottom');
        thLine(1) = yline(ax1, th, 'r', sprintf('기준 %.2f °/s', th), 'LineWidth', 1.5);
        set(ax1, 'XTick', 1:n, 'XTickLabel', order, 'FontSize', 8); xlim(ax1, [0 n + 1]); ylim(ax1, [0, max(v) * 1.12]);
        ylabel(ax1, '°/s'); title(ax1, sprintf('구간 %d개를 값 순서로 (%s)   파랑 = 직선 · 주황 = 곡선 · ✕ = 기준값으로 틀린 구간   (아래 숫자 = 구간 번호)', n, NAME(w)));
        ok = (v >= th) == isC;
        % 최적 기준: 구간 기준 균형 정확도
        ths = 0:0.01:2.5; sc = arrayfun(@(x) (mean(v(~isC) < x) + mean(v(isC) >= x)) / 2, ths); best = ths(sc == max(sc));
        line2 = sprintf('맞힘: 직선 %d/%d · 곡선 %d/%d   (이 값의 최고 기준 %.2f~%.2f)', nnz(ok & ~isC), nnz(~isC), nnz(ok & isC), nnz(isC), min(best), max(best));
        % 같은 기준을 프레임마다 실시간으로 적용하면
        if WIN(w) > 0
            hit = F{w} >= th; inC = false(N, 1); inS = false(N, 1);
            for s = 1:n, r = seg(s, 1):seg(s, 2); if isC(s), inC(r) = true; else, inS(r) = true; end, end
            line1 = sprintf('실시간(프레임마다) 적용: 곡선 시간의 %.0f%% 를 곡선 · 직선 시간의 %.0f%% 를 곡선으로 잘못 봄', 100 * mean(hit(inC)), 100 * mean(hit(inS)));
        else
            line1 = '구간 전체 평균은 구간이 끝나야 알 수 있어 실시간으로는 못 씀';
        end
        head.String = {line2, line1};
        cla(ax2); hold(ax2, 'on');
        for s = 1:n
            col = [0.80 0.87 0.96]; if isC(s), col = [0.99 0.85 0.65]; end
            patch(ax2, t([seg(s, 1) seg(s, 2) seg(s, 2) seg(s, 1)]), [0 0 6 6], col, 'EdgeColor', [0.6 0.6 0.6]);
            text(ax2, mean(t(seg(s, 1:2))), 5.4, string(s), 'HorizontalAlignment', 'center', 'FontSize', 7);
        end
        if WIN(w) > 0, plot(ax2, t, F{w}, 'k'); else, plot(ax2, t, abs(movmean(yaw, [24 0])), 'k'); end
        yline(ax2, th, 'r'); xlim(ax2, [0 t(end)]); ylim(ax2, [0 6]); ylabel(ax2, '°/s'); xlabel(ax2, '시간 (초)');
        mark = xline(ax2, mean(t(seg(sel, 1:2))), 'r', 'LineWidth', 2);
    end

    function onBar(~, e)
        k = round(e.IntersectionPoint(1)); show(order(min(max(k, 1), n)));
    end

    function show(s)
        sel = s; r = seg(s, 1):seg(s, 2); pick = r(round(linspace(1, numel(r), 3)));
        cap = ["시작" "가운데" "끝"];
        for q = 1:3
            fr = Y.frame(pick(q)); ip = 1 + (fr >= 3751); first = [100 3751];
            image(axI(q), read(videos{ip}, fr - first(ip) + 1)); axis(axI(q), 'image', 'off');
            title(axI(q), sprintf('%s  %.0f초', cap(q), t(pick(q))), 'FontSize', 10);
        end
        info.String = {sprintf('구간 %d  (%s)', s, kind(s)), sprintf('%.0f ~ %.0f초 (%.0f초 동안)', t(r(1)), t(r(end)), numel(r) / FPS), ...
            sprintf('돈 각도  %+.1f°', turn(s)), '', sprintf('구간 전체 평균   %.2f °/s', V(s, 1)), sprintf('2초 평균 중앙값  %.2f °/s', V(s, 2)), ...
            sprintf('5초 평균 중앙값  %.2f °/s', V(s, 3)), sprintf('10초 평균 중앙값 %.2f °/s', V(s, 4)), sprintf('20초 평균 중앙값 %.2f °/s', V(s, 5))};
        if isvalid(mark), mark.Value = mean(t(seg(s, 1:2))); end
    end
end
