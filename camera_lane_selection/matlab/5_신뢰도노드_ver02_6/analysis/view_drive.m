function ui = view_drive(startSec, steerFile)
%VIEW_DRIVE  좌우 차선 · 중앙선 · 경로 · 조향각 · 신뢰도를 한 시간축에서 보는 화면 (3.5 m 판 결과)
%   view_drive                        처음부터 (전체 구간)
%   view_drive(800)                   800초 부근 60초 구간
%   view_drive(800, 'steer.csv')      실측 조향각 겹쳐 보기. 열: frame (또는 t, 초), steer_deg (왼쪽 +)
%   조작: 그래프 클릭 = 그 시각으로 이동 · ←→ 1프레임 · ↑↓ 상태가 바뀌는 곳 · PageUp/Down 한 화면 이동 · 스페이스 재생
%
%   조향각(계산): 차량 코드 car_0x320_steer 와 같은 Pure Pursuit 식. 축거 1.0 m, 주시거리 5 m, 왼쪽 +
%                 δ = atan(2·L·y / (x² + y²)),  y = 경로의 x m 앞 좌우 위치.  실차에서 잰 값이 아님
WHEELBASE = 1.0; LOOKAHEAD = 5.0; X0 = 3.5; FPS = 5;
HERE = fileparts(mfilename('fullpath'));
DATA = fullfile(fileparts(fileparts(mfilename('fullpath'))), 'out');
VDIR = 'C:\camera_ai\표준영상';
Q = load(fullfile(HERE, '결과', '앞3p5_node_cache.mat'));
assert(isfield(Q, 'center'), '결과/앞3p5_node_cache.mat 에 중앙선(center)이 없음');
R = Q.R; L = Q.lines{1}; Rr = Q.lines{2}; P = Q.lines{3}; Cn = Q.center;
T = readtable(fullfile(DATA, 'inputs.csv'), 'Encoding', 'UTF-8');
assert(isequal(T.frame, R.frame), '입력과 결과의 프레임이 다름');
raw = {T{:, {'tl0', 'tl1', 'tl2', 'tl3'}}, T{:, {'tr0', 'tr1', 'tr2', 'tr3'}}};
N = height(R); t = (R.frame - R.frame(1)) / FPS;

y = @(c, x) c(:, 1) + x * c(:, 2) + x ^ 2 * c(:, 3) + x ^ 3 * c(:, 4);
steer = @(c) atand(2 * WHEELBASE * y(c, LOOKAHEAD) ./ (LOOKAHEAD ^ 2 + y(c, LOOKAHEAD) .^ 2));
dPath = steer(P); dCen = steer(Cn);
dReal = [];
if nargin > 1 && ~isempty(steerFile)
    S = readtable(steerFile); v = S.Properties.VariableNames;
    assert(ismember('steer_deg', v) && any(ismember({'frame', 't'}, v)), '실측 파일에는 frame(또는 t)과 steer_deg 열이 필요함');
    if ismember('frame', v), ts = (S.frame - R.frame(1)) / FPS; else, ts = S.t; end
    [ts, k] = unique(ts); dReal = interp1(ts, S.steer_deg(k), t, 'linear', NaN);
end

STATE = ["Good" "Normal" "Bad"]; SCOL = [0 0.55 0; 0.85 0.55 0; 0.82 0 0];
BG = [0.80 0.94 0.80; 1.00 0.91 0.65; 0.98 0.78 0.76];                % 배경 = 신뢰도 상태
CL = [0.08 0.27 1]; CR = [0.95 0.47 0]; CC = [0.75 0 0.75]; CP = [0 0.6 0.2];
SRC = ["없음/가상" "실측" "추정" "기타"];
sa = find([true; diff(R.state) ~= 0]); sb = [sa(2:end) - 1; N];

videos = {VideoReader(fullfile(VDIR, '표준데이터_20261204_0801_교내1바퀴_1of2_000100-003750_5fps.mp4')), ...
          VideoReader(fullfile(VDIR, '표준데이터_20261204_0801_교내1바퀴_2of2_003751-007400_5fps.mp4'))};
firstFrame = [100 3751];

% ---- 화면
f = figure('Name', '차선 · 중앙선 · 조향각 · 신뢰도 (3.5 m 판)', 'NumberTitle', 'off', 'Color', 'w', ...
    'Units', 'pixels', 'Position', [40 50 1600 900], 'MenuBar', 'none', 'ToolBar', 'figure');
uicontrol(f, 'Style', 'text', 'String', '한 화면 길이', 'Units', 'normalized', 'Position', [0.01 0.962 0.06 0.025], 'BackgroundColor', 'w');
SPAN = [Inf 300 60 20 10];
popSpan = uicontrol(f, 'Style', 'popupmenu', 'String', {'전체', '300초', '60초', '20초', '10초'}, 'Units', 'normalized', 'Position', [0.072 0.965 0.07 0.025]);
btnPlay = uicontrol(f, 'Style', 'togglebutton', 'String', '재생', 'Units', 'normalized', 'Position', [0.155 0.962 0.05 0.03]);
uicontrol(f, 'Style', 'text', 'String', '배경색 = 신뢰도 상태 (초록 Good · 노랑 Normal · 빨강 Bad)', 'Units', 'normalized', ...
    'Position', [0.22 0.962 0.40 0.025], 'BackgroundColor', 'w', 'HorizontalAlignment', 'left');
sld = uicontrol(f, 'Style', 'slider', 'Min', 1, 'Max', N, 'Value', 1, 'SliderStep', [1 50] / (N - 1), 'Units', 'normalized', 'Position', [0.045 0.008 0.585 0.022]);

pos = @(bottom, h) [0.045 bottom 0.585 h];
ax = gobjects(1, 5);
ax(1) = newAx_(pos(0.810, 0.130), [0 105], '신뢰도');
h1 = [line_(ax(1), R.score_raw, [0.85 0.40 0.40], '-', 0.8), line_(ax(1), R.confidence, [0 0 0], '-', 1.6)];
legend(ax(1), h1, {'프레임 점수', '누적 신뢰도'}, 'Location', 'southeast', 'AutoUpdate', 'off');

ax(2) = newAx_(pos(0.555, 0.240), [-4 4], sprintf('좌우 위치, %.1f m 앞 (m, 왼쪽 +)', X0));
plot(ax(2), t, y(raw{1}, X0), '.', 'Color', [0.45 0.45 0.45], 'MarkerSize', 4, 'HitTest', 'off');
plot(ax(2), t, y(raw{2}, X0), '.', 'Color', [0.45 0.45 0.45], 'MarkerSize', 4, 'HitTest', 'off');
h2 = [line_(ax(2), y(L, X0), CL, '-', 1.2), line_(ax(2), y(Cn, X0), CC, '-', 1.2), line_(ax(2), y(Rr, X0), CR, '-', 1.2)];
legend(ax(2), h2, {'왼쪽 차선', '중앙선', '오른쪽 차선'}, 'Location', 'northeast', 'AutoUpdate', 'off', 'Orientation', 'horizontal');
yline(ax(2), 0, ':');

ax(3) = newAx_(pos(0.390, 0.150), [-1.5 1.5], sprintf('중앙선·경로, %.1f m 앞 (m)', X0));
h3 = [line_(ax(3), y(Cn, X0), CC, '-', 1.0), line_(ax(3), y(P, X0), CP, '-', 1.4)];
legend(ax(3), h3, {'중앙선', '진행 경로'}, 'Location', 'northeast', 'AutoUpdate', 'off', 'Orientation', 'horizontal');
yline(ax(3), 0, ':');

dMax = 5 * ceil(max(abs([dPath; dCen; dReal; 1])) / 5);           % 눈금 범위는 데이터에 맞춤
ax(4) = newAx_(pos(0.215, 0.160), [-dMax dMax], '조향각 (도, 왼쪽 +)');
h4 = [line_(ax(4), dCen, CC, '-', 0.7), line_(ax(4), dPath, CP, '-', 1.4)];
nm4 = {'계산: 중앙선 기준', '계산: 진행 경로 기준'};
if ~isempty(dReal), h4(3) = line_(ax(4), dReal, [0 0 0], '-', 1.2); nm4{3} = '실측'; end
legend(ax(4), h4, nm4, 'Location', 'northeast', 'AutoUpdate', 'off', 'Orientation', 'horizontal');
yline(ax(4), 0, ':');

ax(5) = newAx_(pos(0.062, 0.138), [-0.4 0.4], '방향 C1');
h5 = [line_(ax(5), L(:, 2), CL, '-', 0.8), line_(ax(5), Rr(:, 2), CR, '-', 0.8), line_(ax(5), P(:, 2), CP, '-', 1.4)];
legend(ax(5), h5, {'왼쪽', '오른쪽', '경로'}, 'Location', 'northeast', 'AutoUpdate', 'off', 'Orientation', 'horizontal');
yline(ax(5), [-0.07 0.07], 'r--');
xlabel(ax(5), '시간 (초)');
set(ax(1:4), 'XTickLabel', []);
linkaxes(ax, 'x'); xlim(ax(1), [0 t(end)]);
for a = 1:5, cur(a) = xline(ax(a), 0, 'k', 'LineWidth', 1.5, 'HitTest', 'off'); end %#ok<AGROW>

% 오른쪽 위: 영상 + 선
axV = axes(f, 'Position', [0.645 0.575 0.35 0.395]);
hImg = image(axV, zeros(384, 672, 3, 'uint8')); axis(axV, 'image', 'off'); hold(axV, 'on');
vc = [CL; CC; CR; CP]; hV = gobjects(1, 4);
for iv = 1:4, hV(iv) = plot(axV, NaN, NaN, 'Color', vc(iv, :), 'LineWidth', 2.5); end
hState = text(axV, 8, 8, '', 'FontSize', 15, 'FontWeight', 'bold', 'Color', 'w', 'VerticalAlignment', 'top', 'Margin', 5);

% 오른쪽 아래: 그 프레임의 값
hInfo = uicontrol(f, 'Style', 'edit', 'Max', 100, 'Min', 0, 'Enable', 'inactive', 'HorizontalAlignment', 'left', ...
    'FontName', 'Malgun Gothic', 'FontSize', 10, 'BackgroundColor', 'w', 'Units', 'normalized', 'Position', [0.645 0.008 0.35 0.555]);

now_ = 1; span = Inf;
set(popSpan, 'Callback', @(h, ~) setSpan(h.Value));
set(sld, 'Callback', @(h, ~) show(h.Value));
set(btnPlay, 'Callback', @(h, ~) onPlay(h));
set(ax, 'ButtonDownFcn', @onClick);
set(f, 'KeyPressFcn', @onKey);
if nargin > 0 && ~isempty(startSec)
    popSpan.Value = 3; span = SPAN(3); show(round(startSec * FPS) + 1);
else
    show(1);
end
if nargout > 0, ui = struct('figure', f, 'goto', @(sec) show(round(sec * FPS) + 1), 'span', @(k) setSpan(k)); end

    function a = newAx_(p, yl, name)
        a = axes(f, 'Position', p); hold(a, 'on');
        for q = 1:3
            m = find(R.state(sa) == q);
            if isempty(m), continue; end
            x = [t(sa(m)) t(sb(m)) + 0.2 t(sb(m)) + 0.2 t(sa(m))].';
            patch(a, x, repmat(yl([1 1 2 2]).', 1, numel(m)), BG(q, :), 'EdgeColor', 'none', 'FaceAlpha', 0.45, 'HitTest', 'off');
        end
        ylim(a, yl); box(a, 'on'); ylabel(a, name); a.Toolbar.Visible = 'off'; a.Layer = 'top';
    end
    function h = line_(a, v, c, st, w)
        h = plot(a, t, v, st, 'Color', c, 'LineWidth', w, 'HitTest', 'off');
    end
    function setSpan(k)
        popSpan.Value = k; span = SPAN(k); show(now_);
    end

    function show(j)
        j = min(max(round(j), 1), N); now_ = j;
        if isinf(span)
            xlim(ax(1), [0 t(end)]);
        else
            lim = xlim(ax(1));
            if abs(diff(lim) - span) > 1e-6 || t(j) < lim(1) || t(j) > lim(2) - 0.05 * span
                a0 = min(max(t(j) - 0.2 * span, 0), max(t(end) - span, 0));
                xlim(ax(1), [a0 a0 + span]);
            end
        end
        fr = R.frame(j); ip = 1 + (fr >= firstFrame(2));
        set(hImg, 'CData', read(videos{ip}, fr - firstFrame(ip) + 1));
        drawn = {L(j, :), Cn(j, :), Rr(j, :), P(j, :)};
        for i = 1:4, [u, v] = project_(drawn{i}); set(hV(i), 'XData', u, 'YData', v); end
        s = R.state(j);
        set(hState, 'String', sprintf('%s  %.0f', upper(STATE(s)), R.confidence(j)), 'BackgroundColor', SCOL(s, :));
        set(cur, 'Value', t(j)); set(sld, 'Value', j);
        pathName = ["경로 없음" "정상" "직전 경로 유지" "직진 대체" "한쪽 차선으로"];
        sn = @(x) SRC(min(max(x, 0), 3) + 1);
        at = @(c, x) y(c(j, :), x);
        info = [
            sprintf("프레임 %d    %.1f초    판정 도로: %s", fr, t(j), pick_(["직선" "곡선"], (R.road_mode(j) == 1) + 1))
            ""
            "■ 신뢰도"
            sprintf("   상태 %s    누적 신뢰도 %.0f    프레임 점수 %.0f", STATE(s), R.confidence(j), R.score_raw(j))
            sprintf("   이 상태 구간: %.1f~%.1f초", t(sa(find(sa <= j, 1, 'last'))), t(sb(find(sa <= j, 1, 'last'))))
            "   점수를 정한 조건:"
            wrap_(string(R.condition(j)), 42)
            ""
            sprintf("■ 선 (좌우 m: 차 바로 앞 / %.1f m 앞 / %g m 앞,  C1)", X0, LOOKAHEAD)
            row_("왼쪽  ", L, j, at) + "   T7 " + sn(R.srcL(j))
            row_("중앙선", Cn, j, at)
            row_("오른쪽", Rr, j, at) + "   T7 " + sn(R.srcR(j))
            row_("경로  ", P, j, at) + "   " + pathName(min(max(R.path_state(j), 0), 4) + 1)
            sprintf("   T7 차로 폭 %.2f m", R.W(j))
            ""
            "■ 조향각 (도, 왼쪽 +)"
            sprintf("   계산: 경로 %s    중앙선 %s", num_(dPath(j)), num_(dCen(j)))
            sprintf("   실측: %s", pick_([realText_(j) "파일 없음"], 1 + isempty(dReal)))
            sprintf("   (계산식: Pure Pursuit, 축거 %.1f m, 주시거리 %g m)", WHEELBASE, LOOKAHEAD)
            ];
        set(hInfo, 'String', cellstr(info));
        drawnow limitrate
    end
    function s = realText_(j)
        if isempty(dReal), s = ""; else, s = num_(dReal(j)); end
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
        page = span; if isinf(page), page = 60; end
        switch e.Key
            case 'rightarrow', show(now_ + 1);
            case 'leftarrow', show(now_ - 1);
            case 'downarrow', show(sa(min(k + 1, numel(sa))));
            case 'uparrow', show(sa(max(k - 1, 1)));
            case 'pagedown', show(now_ + page * FPS);
            case 'pageup', show(now_ - page * FPS);
            case 'space', btnPlay.Value = ~btnPlay.Value; if btnPlay.Value, onPlay(btnPlay); end
        end
    end
end

function s = row_(name, c, j, at)
if any(isnan(c(j, :))), s = "   " + name + "   없음"; return; end
s = "   " + name + sprintf("  %6.2f / %6.2f / %6.2f   C1 %6.3f", c(j, 1), at(c, 3.5), at(c, 5), c(j, 2));
end

function s = num_(v)
if isnan(v), s = "없음"; else, s = string(sprintf('%.1f', v)); end
end

function s = pick_(a, i), s = a(i); end

function out = wrap_(s, n)
c = char(s); out = strings(0, 1);
while numel(c) > n
    k = find(c(1:n) == ' ', 1, 'last'); if isempty(k), k = n; end
    out(end + 1, 1) = "      " + strtrim(c(1:k)); c = c(k + 1:end); %#ok<AGROW>
end
out(end + 1, 1) = "      " + strtrim(c);
end

function [u, v] = project_(p)
% 지면 3차식 → 카메라 화면 (높이 1.1 m · 피치 0.6도, view_segments 와 같은 값)
u = NaN; v = NaN;
if any(isnan(p)), return; end
X = (2.35:0.1:7)'; Y = p(1) + p(2) * X + p(3) * X .^ 2 + p(4) * X .^ 3;
pit = 0.6 * pi / 180; z = X * cos(pit) + 1.1 * sin(pit);
u = 331.5627 + 516.9537 * (-Y ./ z) + 1; v = 191.5408 + 516.8018 * ((-X * sin(pit) + 1.1 * cos(pit)) ./ z) + 1;
out = u < 1 | u > 672 | v < 1 | v > 384; u(out) = NaN; v(out) = NaN;
end
