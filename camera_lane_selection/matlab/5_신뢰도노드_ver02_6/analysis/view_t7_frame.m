function ui = view_t7_frame(startFrame)
%VIEW_T7_FRAME  프레임 영상과 T7 · 후처리 좌우 선의 C0 · C1 그래프를 함께 보는 화면 (지금 모델, 3.5 m 판)
%   view_t7_frame          처음부터
%   view_t7_frame(1029)    1029번 프레임부터
%   조작: 그래프 클릭 = 그 프레임으로 이동 · 프레임 번호 입력 · ←→ 1프레임 · ↑↓ 25프레임 · 스페이스 = 재생/정지
%   영상 위: 흰 점선 = T7, 파랑 = 후처리 왼쪽, 주황 = 후처리 오른쪽. 그래프: 회색 = T7, 색 = 후처리, 분홍 세로선 = 지금 프레임
HERE = fileparts(mfilename('fullpath')); H = fileparts(HERE); VDIR = 'C:\camera_ai\표준영상';
T = sortrows(readtable(fullfile(H, 'out', 'inputs.csv'), 'Encoding', 'UTF-8'), 'frame'); fr = T.frame; N = height(T);
src = [T.srcL, T.srcR]; raw = {T{:, {'tl0','tl1','tl2','tl3'}}, T{:, {'tr0','tr1','tr2','tr3'}}};
S = load(fullfile(HERE, '결과', '모델3개_출력_cache_T7_fcd1223.mat'), 'R'); R = S.R{2}; post = R(1:2);
videos = {VideoReader(fullfile(VDIR, '표준데이터_20261204_0801_교내1바퀴_1of2_000100-003750_5fps.mp4')), ...
          VideoReader(fullfile(VDIR, '표준데이터_20261204_0801_교내1바퀴_2of2_003751-007400_5fps.mp4'))};
firstFrame = [100 3751];
side = ["왼쪽" "오른쪽"]; col = [0 0.447 0.741; 0.85 0.325 0.098];

f = figure('Name', '프레임 영상 + T7 · 후처리 C0 C1', 'NumberTitle', 'off', 'Color', 'w', 'Units', 'pixels', ...
    'Position', [40 60 1500 760], 'MenuBar', 'none', 'ToolBar', 'figure');
axV = axes(f, 'Position', [0.005 0.36 0.47 0.58]);
hImg = image(axV, zeros(384, 672, 3, 'uint8')); axis(axV, 'image', 'off'); hold(axV, 'on');
lc = [0.08 0.27 1; 1 0.51 0];
for s = 1:2
    hPost(s) = plot(axV, NaN, NaN, 'Color', lc(s, :), 'LineWidth', 3); %#ok<AGROW>
    hRaw(s) = plot(axV, NaN, NaN, 'w--', 'LineWidth', 1.6); %#ok<AGROW>
end
hHead = text(axV, 8, 8, '', 'FontSize', 15, 'FontWeight', 'bold', 'Color', 'w', 'BackgroundColor', 'k', 'VerticalAlignment', 'top');
tb = uitable(f, 'Units', 'normalized', 'Position', [0.03 0.08 0.42 0.23], 'FontSize', 12, ...
    'ColumnName', {'T7', '후처리', '차이'}, 'RowName', {'왼쪽 C0 [m]', '오른쪽 C0 [m]', '왼쪽 C1 [m/m]', '오른쪽 C1 [m/m]'}, ...
    'ColumnWidth', {120, 120, 120});

pos = {[0.525 0.57 0.215 0.35], [0.775 0.57 0.215 0.35]; [0.525 0.12 0.215 0.35], [0.775 0.12 0.215 0.35]};
cur = gobjects(2, 2); ax = gobjects(2, 2);
for k = 1:2
    for s = 1:2
        a = axes(f, 'Position', pos{k, s}); ax(k, s) = a; hold(a, 'on'); grid(a, 'on'); box(a, 'on');
        plot(a, fr, raw{s}(:, k), '.-', 'Color', [0.6 0.6 0.6], 'LineWidth', 1.8, 'MarkerSize', 10, 'HitTest', 'off');
        plot(a, fr, post{s}(:, k), '.-', 'Color', col(s, :), 'LineWidth', 1.2, 'MarkerSize', 10, 'HitTest', 'off');
        cur(k, s) = xline(a, fr(1), 'm', 'LineWidth', 1.5, 'HitTest', 'off');
        title(a, sprintf('%s C%d %s  (회색 T7)', side(s), k - 1, pick_(["[m]" "[m/m]"], k)));
        xlabel(a, '프레임'); a.Toolbar.Visible = 'off'; set(a, 'ButtonDownFcn', @onClick);
    end
end

uicontrol(f, 'Style', 'text', 'String', '프레임', 'Units', 'normalized', 'Position', [0.01 0.955 0.04 0.03], 'BackgroundColor', 'w');
edt = uicontrol(f, 'Style', 'edit', 'Units', 'normalized', 'Position', [0.055 0.953 0.07 0.038], 'FontSize', 11, ...
    'Callback', @(h, ~) show(str2double(h.String) - fr(1) + 1));
btnPlay = uicontrol(f, 'Style', 'togglebutton', 'String', '재생', 'Units', 'normalized', 'Position', [0.135 0.953 0.06 0.038], 'Callback', @onPlay);
uicontrol(f, 'Style', 'text', 'String', '그래프 폭', 'Units', 'normalized', 'Position', [0.52 0.955 0.06 0.03], 'BackgroundColor', 'w');
pop = uicontrol(f, 'Style', 'popupmenu', 'String', {'앞뒤 5초', '앞뒤 10초', '앞뒤 30초', '앞뒤 2분'}, 'Value', 2, ...
    'Units', 'normalized', 'Position', [0.585 0.958 0.09 0.03], 'Callback', @(~, ~) show(now_));
HALF = [25 50 150 600];
sld = uicontrol(f, 'Style', 'slider', 'Min', 1, 'Max', N, 'Value', 1, 'SliderStep', [1 50] / (N - 1), ...
    'Units', 'normalized', 'Position', [0.01 0.01 0.98 0.025], 'Callback', @(h, ~) show(h.Value));
set(f, 'KeyPressFcn', @onKey);

now_ = 1;
if nargin > 0 && ~isempty(startFrame), show(startFrame - fr(1) + 1); else, show(1); end
if nargout > 0, ui = struct('figure', f, 'goto', @(x) show(x - fr(1) + 1)); end

    function show(j)
        if ~isfinite(j), j = now_; end
        j = min(max(round(j), 1), N); now_ = j; x = fr(j);
        ip = 1 + (x >= firstFrame(2));
        set(hImg, 'CData', read(videos{ip}, x - firstFrame(ip) + 1));
        D = NaN(4, 3);
        for q = 1:2
            [u, v] = project_(raw{q}(j, :)); set(hRaw(q), 'XData', u, 'YData', v);
            [u, v] = project_(post{q}(j, :)); set(hPost(q), 'XData', u, 'YData', v);
            for k = 1:2, D(2 * (k - 1) + q, :) = [raw{q}(j, k), post{q}(j, k), post{q}(j, k) - raw{q}(j, k)]; end
        end
        set(tb, 'Data', D);
        sn = ["없음/가상" "실측" "추정" "기타"]; nm = @(z) sn(min(max(z, 0), 3) + 1);
        st = ["Good" "Normal" "Bad"]; rd = ["직선" "곡선"];
        set(hHead, 'String', sprintf(' %d 프레임 · %s · %s %.0f · T7 왼쪽 %s / 오른쪽 %s ', x, rd(1 + (R{15}(j) == 1)), ...
            st(R{6}(j)), R{7}(j), nm(src(j, 1)), nm(src(j, 2))));
        half = HALF(pop.Value); lo = x - half; hi = x + half; w = fr >= lo & fr <= hi;
        for k = 1:2
            for q = 1:2
                set(ax(k, q), 'XLim', [lo hi]); cur(k, q).Value = x;
                v = [raw{q}(w, k); post{q}(w, k)]; v = v(isfinite(v));
                if isempty(v), continue, end
                pad = max(0.1 * (max(v) - min(v)), 0.02);
                set(ax(k, q), 'YLim', [min(v) - pad, max(v) + pad]);
            end
        end
        set(edt, 'String', sprintf('%d', x)); set(sld, 'Value', j);
        drawnow limitrate
    end
    function onClick(a, ~), p = a.CurrentPoint; show(round(p(1, 1)) - fr(1) + 1); end
    function onPlay(h, ~)
        if ~h.Value, h.String = '재생'; return, end
        h.String = '정지';
        while isvalid(h) && h.Value && now_ < N, show(now_ + 1); pause(0.1); end
        if isvalid(h), h.Value = 0; h.String = '재생'; end
    end
    function onKey(~, e)
        switch e.Key
            case 'rightarrow', show(now_ + 1);
            case 'leftarrow', show(now_ - 1);
            case 'uparrow', show(now_ + 25);
            case 'downarrow', show(now_ - 25);
            case 'space', btnPlay.Value = ~btnPlay.Value; onPlay(btnPlay);
        end
    end
end

function [u, v] = project_(p)
% 지면 3차식 → 카메라 화면 (view_segments 와 같은 값)
u = NaN; v = NaN;
if any(isnan(p)), return; end
X = (2.35:0.1:7)'; Y = p(1) + p(2) * X + p(3) * X .^ 2 + p(4) * X .^ 3;
pit = 0.6 * pi / 180; z = X * cos(pit) + 1.1 * sin(pit);
u = 331.5627 + 516.9537 * (-Y ./ z) + 1; v = 191.5408 + 516.8018 * ((-X * sin(pit) + 1.1 * cos(pit)) ./ z) + 1;
out = u < 1 | u > 672 | v < 1 | v > 384; u(out) = NaN; v(out) = NaN;
end

function s = pick_(a, i), s = a(i); end
