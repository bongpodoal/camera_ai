function ui = view_compare(startSec, autoPlay)
%VIEW_COMPARE  T7 라인 셀렉 선(좌 · 중앙 · 우)과 후처리 + 신뢰도 결과(좌 · 중앙 · 우)를 한 화면에 겹쳐 보는 화면 (3.5 m 판)
%   view_compare                 첫 프레임부터
%   view_compare(800)            800초 부근부터
%   view_compare(0, true)        첫 프레임부터 한 프레임씩 자동 재생
%   조작: 그래프 클릭 = 그 시각으로 이동 · ←→ 1프레임 · ↑↓ 상태가 바뀌는 곳 · PageUp/Down 60초 이동 · 스페이스 재생/정지
%   위 왼쪽 = 영상 한 장에 T7(흰 점선)과 후처리(색 실선)를 겹침, 위 오른쪽 = 위에서 본 그림(T7 검정 점선 · 후처리 색 실선)
%   좌우 상태 H(직접 봄) · V_H(H 를 옮긴 가상선) · L(예측) · V_L(L 을 옮긴 가상선) · X(없음): 영상 왼쪽 위, 시간축 두 칸, 값 칸
%   T7 중앙 = T7 좌우 선 계수의 평균 (T7 은 중앙선을 내보내지 않음, 한쪽이 없으면 중앙 없음)
%   데이터: out/inputs.csv (T7 출력) · analysis/결과/앞3p5_node_cache.mat (후처리 + 신뢰도)
if nargin < 1 || isempty(startSec), startSec = 0; end
if nargin < 2, autoPlay = false; end
X0 = 3.5; FPS = 5; SPAN = 60;
HERE = fileparts(mfilename('fullpath')); DATA = fullfile(fileparts(HERE), 'out'); VDIR = 'C:\camera_ai\표준영상';
Q = load(fullfile(HERE, '결과', '앞3p5_node_cache.mat'));
R = Q.R; L = Q.lines{1}; Rr = Q.lines{2}; Cn = Q.center;
T = readtable(fullfile(DATA, 'inputs.csv'), 'Encoding', 'UTF-8');
assert(isequal(T.frame, R.frame), '입력과 결과의 프레임이 다름');
tl = T{:, {'tl0', 'tl1', 'tl2', 'tl3'}}; tr = T{:, {'tr0', 'tr1', 'tr2', 'tr3'}}; tc = (tl + tr) / 2;
N = height(R); t = (R.frame - R.frame(1)) / FPS;
y = @(c, x) c(:, 1) + x * c(:, 2) + x ^ 2 * c(:, 3) + x ^ 3 * c(:, 4);

STATE = ["Good" "Normal" "Bad"]; SCOL = [0 0.55 0; 0.85 0.55 0; 0.82 0 0];
BG = [0.80 0.94 0.80; 1.00 0.91 0.65; 0.98 0.78 0.76];
col = [0.08 0.27 1; 0.75 0 0.75; 0.95 0.47 0];                      % 왼쪽 · 중앙 · 오른쪽
NM = ["왼쪽" "중앙" "오른쪽"];
T7 = {tl, tc, tr}; PO = {L, Cn, Rr};
% 좌우 상태. 후처리: 노드 안의 상태기 값. T7: 출력 srcL/R(1 실측 · 2 추정 · 0 가상/없음)에서 계산
[psl, psr] = lane_status_3p5();
CODE = ["X" "H" "L" "V_H" "V_L"];                                   % 0..4
t7s = {t7state_(R.srcL, R.srcR, tl), t7state_(R.srcR, R.srcL, tr)}; pos = {psl, psr};
LV = [0 4 2 3 1];                                                   % 상태 코드 -> 세로 위치 (위부터 H · V_H · L · V_L · X)
sa = find([true; diff(R.state) ~= 0]); sb = [sa(2:end) - 1; N];
videos = {VideoReader(fullfile(VDIR, '표준데이터_20261204_0801_교내1바퀴_1of2_000100-003750_5fps.mp4')), ...
          VideoReader(fullfile(VDIR, '표준데이터_20261204_0801_교내1바퀴_2of2_003751-007400_5fps.mp4'))};
firstFrame = [100 3751];

f = figure('Name', 'T7 라인 셀렉 vs 후처리 + 신뢰도', 'NumberTitle', 'off', 'Color', 'w', 'Position', [30 50 1640 900], 'MenuBar', 'none', 'ToolBar', 'figure');
btnPlay = uicontrol(f, 'Style', 'togglebutton', 'String', '재생', 'Units', 'normalized', 'Position', [0.005 0.965 0.05 0.03]);

% 위: 영상 한 장에 T7(흰 점선)과 후처리(색 실선)를 겹침 + 위에서 본 그림
a = axes(f, 'Position', [0.01, 0.525, 0.50, 0.44]);
hImg = image(a, zeros(384, 672, 3, 'uint8')); axis(a, 'image', 'off'); hold(a, 'on');
title(a, '색 실선 = 후처리 + 신뢰도 (왼쪽 파랑 · 중앙 보라 · 오른쪽 주황)   ·   흰 점선 = T7 라인 셀렉', 'FontSize', 11);
hV = gobjects(2, 3);
for i = 1:3, hV(2, i) = plot(a, NaN, NaN, '-', 'Color', col(i, :), 'LineWidth', 5); end
for i = 1:3, hV(1, i) = plot(a, NaN, NaN, '--', 'Color', 'w', 'LineWidth', 2); end
hBox = text(a, 8, 8, '', 'FontSize', 15, 'FontWeight', 'bold', 'Color', 'w', 'VerticalAlignment', 'top', 'Margin', 5);
b = axes(f, 'Position', [0.56 0.575 0.40 0.37]); hold(b, 'on'); grid(b, 'on'); box(b, 'on');
set(b, 'XDir', 'reverse'); xlim(b, [-4 4]); ylim(b, [0 7.6]); xlabel(b, '좌우 Y (m, 왼쪽 +)'); ylabel(b, '전방 X (m)'); title(b, '위에서 본 그림 (검정 점선 T7 · 색 실선 후처리)');
hB = gobjects(2, 3);
for i = 1:3
    hB(2, i) = plot(b, NaN, NaN, '-', 'Color', col(i, :), 'LineWidth', 4);
end
for i = 1:3, hB(1, i) = plot(b, NaN, NaN, 'k--', 'LineWidth', 1.4); end
yline(b, X0, ':', '3.5 m');

% 아래 왼쪽: 시간축
ax = gobjects(1, 6);
ax(1) = newAx_([0.045 0.440 0.65 0.065], [0 105], '신뢰도');
plot(ax(1), t, R.score_raw, 'Color', [0.85 0.40 0.40], 'HitTest', 'off'); plot(ax(1), t, R.confidence, 'k', 'LineWidth', 1.4, 'HitTest', 'off');
yl = [0 4; -1.5 1.5; -4 0]; bot = [0.180 0.112 0.044];
for i = 1:3
    ax(i + 1) = newAx_([0.045 bot(i) 0.65 0.062], yl(i, :), NM(i) + " (m)");
    h7 = plot(ax(i + 1), t, y(T7{i}, X0), '.', 'Color', [0.25 0.25 0.25], 'MarkerSize', 6, 'HitTest', 'off');
    hp = plot(ax(i + 1), t, y(PO{i}, X0), '-', 'Color', col(i, :), 'LineWidth', 1.3, 'HitTest', 'off');
    legend(ax(i + 1), [h7 hp], {'T7', '후처리'}, 'Location', 'northeast', 'AutoUpdate', 'off', 'Orientation', 'horizontal');
end
for sd = 1:2
    ax(4 + sd) = newAx_([0.045 0.345 - (sd - 1) * 0.095, 0.65, 0.088], [-0.5 4.5], pick_(["왼쪽 상태" "오른쪽 상태"], sd));
    hq = [plot(ax(4 + sd), t, LV(t7s{sd} + 1), '.', 'Color', [0.2 0.2 0.2], 'MarkerSize', 7, 'HitTest', 'off'), ...
          stairs(ax(4 + sd), t, LV(pos{sd} + 1), 'Color', col(1 + 2 * (sd - 1), :), 'LineWidth', 1.2, 'HitTest', 'off')];
    set(ax(4 + sd), 'YTick', 0:4, 'YTickLabel', {'X', 'V_L', 'L', 'V_H', 'H'}, 'TickLabelInterpreter', 'none', 'FontSize', 8);
    legend(ax(4 + sd), hq, {'T7', '후처리'}, 'Location', 'northeast', 'AutoUpdate', 'off', 'Orientation', 'horizontal');
end
set(ax([1 2 3 5 6]), 'XTickLabel', []); xlabel(ax(4), sprintf('시간 (초)   ·   %.1f m 앞 좌우 위치   ·   배경색 = 신뢰도 상태', X0));
linkaxes(ax, 'x');
for a = 1:6, cur(a) = xline(ax(a), 0, 'k', 'LineWidth', 1.5, 'HitTest', 'off'); end %#ok<AGROW>

hInfo = uicontrol(f, 'Style', 'edit', 'Max', 100, 'Min', 0, 'Enable', 'inactive', 'HorizontalAlignment', 'left', ...
    'FontName', 'Malgun Gothic', 'FontSize', 11, 'BackgroundColor', 'w', 'Units', 'normalized', 'Position', [0.71 0.01 0.28 0.49]);

now_ = 1;
set(btnPlay, 'Callback', @(h, ~) onPlay(h)); set(ax, 'ButtonDownFcn', @onClick); set(f, 'KeyPressFcn', @onKey);
show(round(startSec * FPS) + 1);
if nargout > 0, ui = struct('figure', f, 'goto', @(sec) show(round(sec * FPS) + 1)); end
if autoPlay, drawnow; btnPlay.Value = 1; onPlay(btnPlay); end

    function a = newAx_(p, yy, name)
        a = axes(f, 'Position', p); hold(a, 'on');
        for q = 1:3
            m = find(R.state(sa) == q); if isempty(m), continue; end
            x = [t(sa(m)) t(sb(m)) + 0.2 t(sb(m)) + 0.2 t(sa(m))].';
            patch(a, x, repmat(yy([1 1 2 2]).', 1, numel(m)), BG(q, :), 'EdgeColor', 'none', 'FaceAlpha', 0.45, 'HitTest', 'off');
        end
        ylim(a, yy); box(a, 'on'); ylabel(a, name); a.Toolbar.Visible = 'off'; a.Layer = 'top';
    end

    function show(j)
        j = min(max(round(j), 1), N); now_ = j;
        lim = xlim(ax(1));
        if abs(diff(lim) - SPAN) > 1e-6 || t(j) < lim(1) || t(j) > lim(2) - 0.05 * SPAN
            a0 = min(max(t(j) - 0.2 * SPAN, 0), max(t(end) - SPAN, 0)); xlim(ax(1), [a0 a0 + SPAN]);
        end
        fr = R.frame(j); ip = 1 + (fr >= firstFrame(2));
        img = read(videos{ip}, fr - firstFrame(ip) + 1);
        X = (0:0.1:7)';
        set(hImg, 'CData', img);
        for k = 1:2
            if k == 1, S = T7; else, S = PO; end
            for i = 1:3
                c = S{i}(j, :);
                [u, v] = project_(c); set(hV(k, i), 'XData', u, 'YData', v);
                if any(isnan(c)), set(hB(k, i), 'XData', NaN, 'YData', NaN);
                else, set(hB(k, i), 'XData', c(1) + c(2) * X + c(3) * X .^ 2 + c(4) * X .^ 3, 'YData', X); end
            end
        end
        s = R.state(j);
        set(hBox, 'String', {sprintf('%s  %.0f', upper(STATE(s)), R.confidence(j)), ...
            sprintf('왼쪽    T7 %s  →  후처리 %s', CODE(t7s{1}(j) + 1), CODE(psl(j) + 1)), ...
            sprintf('오른쪽  T7 %s  →  후처리 %s', CODE(t7s{2}(j) + 1), CODE(psr(j) + 1))}, 'BackgroundColor', SCOL(s, :), 'Interpreter', 'none');
        set(cur, 'Value', t(j));
        info = [
            sprintf("프레임 %d    %.1f초    %s", fr, t(j), pick_(["직선" "곡선"], (R.road_mode(j) == 1) + 1))
            sprintf("상태 %s    신뢰도 %.0f    프레임 점수 %.0f", STATE(s), R.confidence(j), R.score_raw(j))
            ""
            "■ 좌우 상태          왼쪽      오른쪽"
            sprintf("   T7                %-6s    %-6s", CODE(t7s{1}(j) + 1), CODE(t7s{2}(j) + 1))
            sprintf("   후처리            %-6s    %-6s", CODE(psl(j) + 1), CODE(psr(j) + 1))
            ""
            ];
        rows = strings(0, 1);
        for i = 1:3
            rows = [rows; "■ " + NM(i); "   T7        " + val_(T7{i}(j, :)); "   후처리  " + val_(PO{i}(j, :)); ""]; %#ok<AGROW>
        end
        info = [info; "C0 = 차 바로 앞,  3.5 m = 3.5 m 앞,  C1 = 방향"; ""; rows];
        set(hInfo, 'String', cellstr(info));
        drawnow limitrate
    end
    function s = val_(c)
        if any(isnan(c)), s = "없음"; else, s = string(sprintf('C0 %6.2f    3.5 m %6.2f    C1 %6.3f', c(1), y(c, X0), c(2))); end
    end
    function onClick(a, ~), p = a.CurrentPoint; show(p(1, 1) * FPS + 1); end
    function onPlay(h)
        h.String = '정지';
        while isvalid(h) && h.Value && now_ < N
            show(now_ + 1); pause(0.1);
        end
        if isvalid(h), h.Value = 0; h.String = '재생'; end
    end
    function onKey(~, e)
        k = find(sa <= now_, 1, 'last');
        switch e.Key
            case 'rightarrow', show(now_ + 1);
            case 'leftarrow', show(now_ - 1);
            case 'downarrow', show(sa(min(k + 1, numel(sa))));
            case 'uparrow', show(sa(max(k - 1, 1)));
            case 'pagedown', show(now_ + SPAN * FPS);
            case 'pageup', show(now_ - SPAN * FPS);
            case 'space', btnPlay.Value = ~btnPlay.Value; if btnPlay.Value, onPlay(btnPlay); end
        end
    end
end

function c = t7state_(me, other, line)
% T7 출력에서 상태 코드: 선 없음 X(0) · src 1 H(1) · src 2 L(2) · 그 밖(가상)은 반대쪽이 실측이면 V_H(3), 아니면 V_L(4)
c = 4 * ones(size(me)); c(other == 1) = 3; c(me == 1) = 1; c(me == 2) = 2; c(any(isnan(line), 2)) = 0;
end

function [u, v] = project_(p)
% 지면 3차식 → 카메라 화면 (높이 1.1 m · 피치 0.6도, view_drive 와 같은 값)
u = NaN; v = NaN;
if any(isnan(p)), return; end
X = (2.35:0.1:7)'; Y = p(1) + p(2) * X + p(3) * X .^ 2 + p(4) * X .^ 3;
pit = 0.6 * pi / 180; z = X * cos(pit) + 1.1 * sin(pit);
u = 331.5627 + 516.9537 * (-Y ./ z) + 1; v = 191.5408 + 516.8018 * ((-X * sin(pit) + 1.1 * cos(pit)) ./ z) + 1;
out = u < 1 | u > 672 | v < 1 | v > 384; u(out) = NaN; v(out) = NaN;
end
function s = pick_(a, i), s = a(i); end
