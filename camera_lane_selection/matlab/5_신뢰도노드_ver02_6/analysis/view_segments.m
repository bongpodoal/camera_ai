function ui = view_segments(startFrame, mode)
%VIEW_SEGMENTS  구간(직선 · 곡선 · 차선 없음)을 골라 그 프레임의 영상 + 후처리 결과 + 신뢰도 판정을 함께 보는 화면
%   view_segments          처음부터
%   view_segments(4064)    4064번 프레임부터
%   view_segments(4064, 'near')  3.5 m 앞 기준 시험판 (분홍 점선 = 현재 적용본(내 폭) 경로)
%   view_segments(4064, 'mine')  차로 폭을 후처리가 실측한 값으로 바꾼 결과 (분홍 점선 = 기존 T7 폭 경로)
%   조작: 구간 종류 / 구간 목록 선택, 아래 그래프 클릭 = 그 시각으로 이동, ←→ 1프레임, ↑↓ 이전·다음 구간, 스페이스 = 재생/정지
%   영상 위: 색 실선 = 후처리(파랑 왼쪽 · 주황 오른쪽 · 초록 경로), 흰 점선 = T7 원래 값
%   데이터: run_pipeline_ver02_6 의 결과(out/) 와 C:\camera_ai\표준영상
DATA = fullfile(fileparts(fileparts(mfilename('fullpath'))), 'out');
VDIR = 'C:\camera_ai\표준영상';
assert(isfile(fullfile(DATA, 'node_cache.mat')), 'run_pipeline_ver02_6 을 먼저 실행해야 함: %s', DATA);
Q = load(fullfile(DATA, 'node_cache.mat'), 'R', 'lines'); R = Q.R; lines = Q.lines;
T = readtable(fullfile(DATA, 'inputs.csv'), 'Encoding', 'UTF-8');
mine = nargin > 1 && strcmpi(mode, 'mine'); near = nargin > 1 && strcmpi(mode, 'near'); oldPath = lines{3};
RES = fullfile(fileparts(mfilename('fullpath')), '결과');
if mine || near, assert(isfile(fullfile(RES, '내폭_node_cache.mat')), '비교 모드(mine·near)는 비교 데이터(analysis/결과/*.mat)가 있어야 함'); end
if mine || near
    M = load(fullfile(RES, '내폭_node_cache.mat'), 'R', 'lines'); R = M.R; lines = M.lines;
end
if near
    oldPath = lines{3};
    M = load(fullfile(RES, '앞3p5_node_cache.mat'), 'R', 'lines'); R = M.R; lines = M.lines;
end
N = height(R); FPS = 5; t = (R.frame - R.frame(1)) / FPS;
raw = {T{:, {'tl0', 'tl1', 'tl2', 'tl3'}}, T{:, {'tr0', 'tr1', 'tr2', 'tr3'}}};
videos = {VideoReader(fullfile(VDIR, '표준데이터_20261204_0801_교내1바퀴_1of2_000100-003750_5fps.mp4')), ...
          VideoReader(fullfile(VDIR, '표준데이터_20261204_0801_교내1바퀴_2of2_003751-007400_5fps.mp4'))};
firstFrame = [100 3751];

% ---- 구간 (analyze_segments 와 같은 정의)
NAME = ["직선" "곡선" "차선 없음"]; COL = [0.55 0.75 1.00; 1.00 0.70 0.35; 0.65 0.65 0.65];
STATE = ["Good" "Normal" "Bad"]; SCOL = [0 0.55 0; 0.85 0.55 0; 0.82 0 0];
seg = 1 + (R.road_mode == 1);
d = diff([false; R.srcL ~= 1 & R.srcR ~= 1; false]); a = find(d == 1); b = find(d == -1) - 1;
for k = 1:numel(a), if b(k) - a(k) + 1 >= FPS, seg(a(k):b(k)) = 3; end, end
sa = find([true; diff(seg) ~= 0]); sb = [sa(2:end) - 1; N]; segNo = cumsum([true; diff(seg) ~= 0]);
label = strings(numel(sa), 1);
for k = 1:numel(sa)
    r = sa(k):sb(k);
    label(k) = sprintf('%3d  %s  %.0f~%.0f초 (%.1f초)  Good %.0f%% · Bad %.0f%%', k, NAME(seg(sa(k))), t(sa(k)), t(sb(k)), ...
        numel(r) / FPS, 100 * mean(R.state(r) == 1), 100 * mean(R.state(r) == 3));
end

% ---- 화면
ttl = '구간별 후처리 · 신뢰도 보기'; if mine, ttl = '구간별 후처리 · 신뢰도 보기 (차로 폭: 후처리 실측)'; end
if near, ttl = '구간별 후처리 · 신뢰도 보기 (시험판: 3.5 m 앞 기준)'; end
f = figure('Name', ttl, 'NumberTitle', 'off', 'Color', 'w', 'Units', 'pixels', 'Position', [60 60 1400 820], ...
    'MenuBar', 'none', 'ToolBar', 'figure');
uicontrol(f, 'Style', 'text', 'String', '구간 종류', 'Units', 'normalized', 'Position', [0.01 0.955 0.06 0.03], 'BackgroundColor', 'w');
popKind = uicontrol(f, 'Style', 'popupmenu', 'String', {'전체', '직선', '곡선', '차선 없음'}, 'Units', 'normalized', 'Position', [0.075 0.958 0.08 0.03]);
popSeg = uicontrol(f, 'Style', 'popupmenu', 'String', cellstr(label), 'Units', 'normalized', 'Position', [0.165 0.958 0.34 0.03]);
btnPlay = uicontrol(f, 'Style', 'togglebutton', 'String', '재생', 'Units', 'normalized', 'Position', [0.52 0.955 0.06 0.035]);
sld = uicontrol(f, 'Style', 'slider', 'Min', 1, 'Max', N, 'Value', 1, 'SliderStep', [1 50] / (N - 1), 'Units', 'normalized', 'Position', [0.01 0.01 0.98 0.025]);

axV = axes(f, 'Position', [0.01 0.38 0.62 0.56]);
hImg = image(axV, zeros(384, 672, 3, 'uint8')); axis(axV, 'image', 'off'); hold(axV, 'on');
hRaw = [plot(axV, NaN, NaN, 'w--', 'LineWidth', 1.2), plot(axV, NaN, NaN, 'w--', 'LineWidth', 1.2)];
lcol = [0.08 0.27 1; 1 0.51 0; 0 0.9 0.24];
for i = 1:3, hPost(i) = plot(axV, NaN, NaN, 'Color', lcol(i, :), 'LineWidth', 3); end %#ok<AGROW>
hOld = plot(axV, NaN, NaN, 'm--', 'LineWidth', 2);
hState = text(axV, 8, 8, '', 'FontSize', 17, 'FontWeight', 'bold', 'Color', 'w', 'VerticalAlignment', 'top', 'Margin', 6);

hInfo = uicontrol(f, 'Style', 'edit', 'Max', 100, 'Min', 0, 'Enable', 'inactive', 'HorizontalAlignment', 'left', ...
    'FontName', 'Malgun Gothic', 'FontSize', 11, 'BackgroundColor', 'w', 'Units', 'normalized', 'Position', [0.645 0.38 0.345 0.56]);

% 아래: 시간 그래프 (구간 배경 + 신뢰도 · 점수 + 상태)
axP = axes(f, 'Position', [0.05 0.17 0.94 0.17]); band_(axP, [0 105]);
plot(axP, t, R.score_raw, 'Color', [0.85 0.45 0.45], 'HitTest', 'off');
plot(axP, t, R.confidence, 'k', 'LineWidth', 1.1, 'HitTest', 'off');
ylabel(axP, '점수 (검정 신뢰도)'); set(axP, 'XTickLabel', []);
axS = axes(f, 'Position', [0.05 0.075 0.94 0.08]); band_(axS, [0.5 3.5]);
stairs(axS, t, R.state, 'k', 'HitTest', 'off'); set(axS, 'YDir', 'reverse', 'YTick', 1:3, 'YTickLabel', cellstr(STATE)); xlabel(axS, '시간 (초)');
linkaxes([axP axS], 'x');
cur = [xline(axP, 0, 'm', 'LineWidth', 1.5, 'HitTest', 'off'), xline(axS, 0, 'm', 'LineWidth', 1.5, 'HitTest', 'off')];

now_ = 1;
set(popKind, 'Callback', @onKind);
set(popSeg, 'Callback', @onSeg);
set(sld, 'Callback', @(h, ~) show(round(h.Value)));
set(btnPlay, 'Callback', @onPlay);
set([axP axS], 'ButtonDownFcn', @onClick);
set(f, 'KeyPressFcn', @onKey);
list = 1:numel(sa);                                    % popSeg 에 보이는 구간 번호
if nargin > 0 && ~isempty(startFrame), show(min(max(startFrame - R.frame(1) + 1, 1), N)); else, show(1); end
if nargout > 0, ui = struct('figure', f, 'goto', @(fr) show(fr - R.frame(1) + 1)); end

    function show(j)
        j = min(max(round(j), 1), N); now_ = j;
        fr = R.frame(j); ip = 1 + (fr >= firstFrame(2));
        set(hImg, 'CData', read(videos{ip}, fr - firstFrame(ip) + 1));
        for i = 1:2, [u, v] = project_(raw{i}(j, :)); set(hRaw(i), 'XData', u, 'YData', v); end
        for i = 1:3, [u, v] = project_(lines{i}(j, :)); set(hPost(i), 'XData', u, 'YData', v); end
        if mine || near, [u, v] = project_(oldPath(j, :)); set(hOld, 'XData', u, 'YData', v); end
        s = R.state(j);
        set(hState, 'String', sprintf('%s  %.0f', upper(STATE(s)), R.confidence(j)), 'BackgroundColor', SCOL(s, :));
        set(cur, 'Value', t(j));
        k = segNo(j); r = sa(k):sb(k);
        i = find(list == k, 1); if ~isempty(i), set(popSeg, 'Value', i); end
        set(sld, 'Value', j);
        srcName = ["없음/가상" "실측" "추정" "기타"]; sn = @(x) srcName(min(max(x, 0), 3) + 1);
        pathName = ["경로 없음" "정상" "직전 경로 유지" "직진 대체" "한쪽 차선으로"];
        info = [
            sprintf("프레임 %d   %.1f초", fr, t(j))
            sprintf("구간 %d: %s  (%.0f~%.0f초)", k, NAME(seg(j)), t(sa(k)), t(sb(k)))
            sprintf("   이 구간 Good %.0f%% · Normal %.0f%% · Bad %.0f%%", 100 * mean(R.state(r) == 1), 100 * mean(R.state(r) == 2), 100 * mean(R.state(r) == 3))
            sprintf("   이 구간 평균 신뢰도 %.0f", mean(R.confidence(r)))
            ""
            "■ 신뢰도 판정"
            sprintf("   상태 %s   신뢰도 %.0f   프레임 점수 %.0f", STATE(s), R.confidence(j), R.score_raw(j))
            sprintf("   상태 전환 %s", orDash_(R.transition(j)))
            "   점수를 정한 조건:"
            wrap_(string(R.condition(j)), 34)
            ""
            "■ 후처리 (C0 m)           T7 원래  →  후처리"
            sprintf("   왼쪽    %6.2f  →  %6.2f   (T7 %s)", raw{1}(j, 1), lines{1}(j, 1), sn(R.srcL(j)))
            sprintf("   오른쪽  %6.2f  →  %6.2f   (T7 %s)", raw{2}(j, 1), lines{2}(j, 1), sn(R.srcR(j)))
            sprintf("   경로            →  %6.2f   (%s)", lines{3}(j, 1), pathName(min(max(R.path_state(j), 0), 4) + 1))
            sprintf("   차로 폭 %.2f m   후보 %d개   판정 도로 %s", R.W(j), R.nCand(j), pick_(["직선" "곡선"], (R.road_mode(j) == 1) + 1))
            ];
        if mine
            info = ["★ 차로 폭: 후처리 실측값"; sprintf("   경로 C0:  T7 폭 %.2f  →  내 폭 %.2f", oldPath(j, 1), lines{3}(j, 1)); ""; info];
        end
        if near
            at35 = @(c) c(1) + 3.5 * c(2) + 3.5^2 * c(3) + 3.5^3 * c(4);
            info = ["★ 시험판: 3.5 m 앞 기준"; sprintf("   3.5 m 앞 경로:  현재 %.2f  →  시험 %.2f", at35(oldPath(j, :)), at35(lines{3}(j, :))); ""; info];
        end
        set(hInfo, 'String', cellstr(info));
        drawnow limitrate
    end

    function onKind(h, ~)
        kind = h.Value - 1;
        if kind == 0, list = 1:numel(sa); else, list = find(seg(sa) == kind).'; end
        set(popSeg, 'Value', 1, 'String', cellstr(label(list)));
        show(sa(list(1)));
    end
    function onSeg(h, ~), show(sa(list(h.Value))); end
    function onClick(ax, ~), p = ax.CurrentPoint; show(round(p(1, 1) * FPS) + 1); end
    function onPlay(h, ~)
        h.String = '정지';
        while isvalid(h) && h.Value && now_ < N
            show(now_ + 1); pause(0.1);
        end
        if isvalid(h), h.Value = 0; h.String = '재생'; end
    end
    function onKey(~, e)
        switch e.Key
            case 'rightarrow', show(now_ + 1);
            case 'leftarrow', show(now_ - 1);
            case {'downarrow', 'uparrow'}
                i = find(list == segNo(now_), 1); if isempty(i), i = 1; end
                i = i + 1 - 2 * strcmp(e.Key, 'uparrow'); show(sa(list(min(max(i, 1), numel(list)))));
            case 'space', btnPlay.Value = ~btnPlay.Value; if btnPlay.Value, onPlay(btnPlay); end
        end
    end
    function band_(ax, yl)
        hold(ax, 'on');
        for q = 1:3
            m = find(seg(sa) == q);
            if isempty(m), continue; end
            x = [t(sa(m)) t(sb(m)) + 0.2 t(sb(m)) + 0.2 t(sa(m))].';
            patch(ax, x, repmat(yl([1 1 2 2]).', 1, numel(m)), COL(q, :), 'EdgeColor', 'none', 'FaceAlpha', 0.35, 'HitTest', 'off');
        end
        xlim(ax, [0 t(end)]); ylim(ax, yl); box(ax, 'on');
        ax.Toolbar.Visible = 'off';
    end
end

function [u, v] = project_(p)
% 지면 3차식 → 카메라 화면 (높이 1.1 m · 피치 0.6도, run_pipeline_ver02_6 과 같은 값)
u = NaN; v = NaN;
if any(isnan(p)), return; end
X = (2.35:0.1:7)'; Y = p(1) + p(2) * X + p(3) * X .^ 2 + p(4) * X .^ 3;
pit = 0.6 * pi / 180; z = X * cos(pit) + 1.1 * sin(pit);
u = 331.5627 + 516.9537 * (-Y ./ z) + 1; v = 191.5408 + 516.8018 * ((-X * sin(pit) + 1.1 * cos(pit)) ./ z) + 1;
out = u < 1 | u > 672 | v < 1 | v > 384; u(out) = NaN; v(out) = NaN;
end

function s = orDash_(x)
s = string(x); if ismissing(s) || strlength(s) == 0, s = "없음"; end
end

function s = pick_(a, i), s = a(i); end

function out = wrap_(s, n)
% 긴 조건 문장을 n 글자씩 줄바꿈
c = char(s); out = strings(0, 1);
while numel(c) > n
    k = find(c(1:n) == ' ', 1, 'last'); if isempty(k), k = n; end
    out(end + 1, 1) = "      " + strtrim(c(1:k)); c = c(k + 1:end); %#ok<AGROW>
end
out(end + 1, 1) = "      " + strtrim(c);
end
