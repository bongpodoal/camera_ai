function app = lane_frame_viewer_ver02_5(runDir, startFrame, saveFrames)
%LANE_FRAME_VIEWER_VER02_5  프레임마다 RGB 영상 + 그 프레임의 상태(Good/Normal/Bad)·점수·이유 + C0 그래프를 같이 보기
%   lane_frame_viewer_ver02_5                                → 가장 최근 *_표준데이터전체_ver02_5 실행 폴더 (RGB 원본 2502~7007 · 상태기 ver02_5: ver02_3 + 한쪽이라도 H 또는 L 이면 하한 60 · Bad 아님)
%   lane_frame_viewer_ver02_5('20261203_2358_표준데이터전체_ver02_5')
%   lane_frame_viewer_ver02_5(runDir, 2650)                 → 2650 프레임부터
%   lane_frame_viewer_ver02_5(runDir, [], [2650 3400 5200])  → 창 없이 그 프레임들을 그림으로 저장 (runDir/결과_matlab/프레임보기/)
%
%   영상 위: 보라 점선 = T7 차선(후처리 입력) · 파랑 = 후처리 왼쪽 · 주황 = 후처리 오른쪽 · 초록 굵은 선 = 경로(AURIX 로 보냄)
%            영상 테두리 색 = 상태 (초록 Good · 주황 Normal · 빨강 Bad)
%   아래 그래프: 배경 = 상태, 세로 검은 선 = 지금 프레임.  그래프를 클릭하면 그 프레임으로 이동
%   조작: 슬라이더 · ◀ ▶ (1프레임) · ◀◀ ▶▶ (10프레임) · 재생/정지 · 다음 전환 · 다음 Bad · 프레임 번호 입력 · 그림 저장
%         키보드 ← → (1프레임), Shift+← → (10프레임), 스페이스 = 재생/정지
%   RGB: ~/Desktop/ayolom_matlab/RGB/00xxxx.png (이번 시뮬레이션 입력과 같은 영상)
%   영상 위 차선 투영: 카메라 높이 1.1 m · 피치 2.4° (실차 live_params 와 같음, lane_cand.cpp 의 투영식)
if nargin < 1 || isempty(runDir)
    dd = dir(fullfile(fileparts(fileparts(mfilename('fullpath'))), '*_표준데이터전체_ver02_5*')); dd = dd([dd.isdir]);
    assert(~isempty(dd), '표준데이터전체_ver02_5 실행 폴더가 없음 (state_machine_ver02/export_full_run_ver02_5.py 먼저)');
    [~, k] = max([dd.datenum]); runDir = dd(k).name;
end
S = style_ver02(runDir);
if nargin < 2 || isempty(startFrame), startFrame = []; end
if nargin < 3, saveFrames = []; end
CAM.h = 1.1; CAM.pitch = 2.4;
RGBDIR = fullfile(getenv('HOME'), 'Desktop', 'ayolom_matlab', 'RGB');

opts = detectImportOptions(fullfile(S.data, '표준데이터_전체_프레임별_ver02_5.csv'), 'Encoding', 'UTF-8', 'VariableNamingRule', 'preserve');
opts = setvartype(opts, {'transition', 'condition', 'cond_level'}, 'string');
T = readtable(fullfile(S.data, '표준데이터_전체_프레임별_ver02_5.csv'), opts);
[st, tr, cm] = lane_state_machine_ver02_5(T.score_raw, T.valid == 1, T.status_l == 1 & T.status_r == 1, (ismember(T.status_l, [1 2]) | ismember(T.status_r, [1 2])) & T.path_state ~= 0);
nDiff = sum(st ~= T.state_py); if nDiff > 0, warning('MATLAB 상태기와 Python 결과가 %d프레임 다름', nDiff); else, fprintf('MATLAB 상태기 = Python 결과 (%d프레임 모두 같음, 신뢰도 차이 최대 %.3g)\n', numel(st), max(abs(cm - T.score))); end
x = T.frame; N = numel(x);
TRTXT = {'D1 신뢰도 85 미만 2프레임 연속 → Normal', 'D2 신뢰도 60 미만 3프레임 연속 → Bad', 'U1 신뢰도 75 이상 5프레임 연속 → Normal', ...
         'U2 신뢰도 95 이상 5프레임 연속 → Good', 'HH 왼쪽·오른쪽 모두 H → 신뢰도 100 · Good', 'T0 후처리 결과 2프레임 안 옴 → Bad', 'KEEP 한쪽이라도 H 또는 L (경로 있음) → Bad 에서 Normal'};
LANETYPE = {'X 없음', 'H 카메라', 'L 예측', 'V_H 가상(반대쪽 실측)', 'V_L 가상(반대쪽 예측)'};
PATHST = containers.Map({0, 1, 2, 3, 4}, {'0 없음', '1 유효 (차선으로 만듦)', '2 유지 (직전 경로)', '3 직진 보정', '4 H 차선으로 확정'});
[~, runName] = fileparts(S.run);

% 마지막 전환 위치(이유 표시용)
lastTr = zeros(N, 1); k = 0;
for i = 1:N, if tr(i) > 0, k = i; end; lastTr(i) = k; end

batch = ~isempty(saveFrames);
vis = 'on'; if batch, vis = 'off'; end
fig = uifigure('Name', ['프레임 보기 — ' runName], 'Position', [40 40 1700 980], 'Visible', vis, 'Color', 'w');
g = uigridlayout(fig, [3 2]); g.RowHeight = {'1.15x', '1x', 44}; g.ColumnWidth = {'1.25x', '1x'}; g.Padding = [6 6 6 6];

axImg = uiaxes(g); axImg.Layout.Row = 1; axImg.Layout.Column = 1; axis(axImg, 'off'); axImg.Toolbar.Visible = 'off';
info = uitextarea(g, 'Editable', 'off', 'FontName', S.font, 'FontSize', 14); info.Layout.Row = 1; info.Layout.Column = 2;

gp = uigridlayout(g, [3 1]); gp.Layout.Row = 2; gp.Layout.Column = [1 2]; gp.Padding = [0 0 0 0]; gp.RowSpacing = 2;
axS = uiaxes(gp); axL = uiaxes(gp); axC = uiaxes(gp);
plotAxes = [axS axL axC];
for a = plotAxes, state_band_ver02(a, x, st, S); a.FontName = S.font; a.XLim = [x(1) - 0.5 x(end) + 0.5]; end
plot(axS, x, T.score_raw, '-', 'Color', [0.6 0.6 0.6], 'LineWidth', 0.5); plot(axS, x, T.score, 'k-', 'LineWidth', 1.1); for y = [95 85 75 60], yline(axS, y, ':', 'Color', [0.4 0.4 0.4]); end
axS.YLim = [-3 103]; ylabel(axS, '신뢰도 (검정) · 조건 점수 (회색)');
plot(axL, x, T.tl0, '-', 'Color', [0.608 0.188 0.851], 'LineWidth', 0.6); plot(axL, x, T.left0, '-', 'Color', [0.122 0.435 0.749], 'LineWidth', 0.9);
plot(axL, x, T.tr0, '-', 'Color', [0.608 0.188 0.851], 'LineWidth', 0.6); plot(axL, x, T.right0, '-', 'Color', [0.878 0.341 0.102], 'LineWidth', 0.9);
axL.YLim = [-3.6 4]; ylabel(axL, '좌·우 차선 C0');
plot(axC, x, T.center0, 'k-', 'LineWidth', 0.8); plot(axC, x, T.path0, '--', 'Color', [0.169 0.541 0.541], 'LineWidth', 0.8);
axC.YLim = [-1.3 1.7]; ylabel(axC, '중앙선·경로 C0'); xlabel(axC, '프레임');
cur = gobjects(3, 1);
for q = 1:3, cur(q) = xline(plotAxes(q), x(1), 'k-', 'LineWidth', 1.6); end

ctl = uigridlayout(g, [1 12]); ctl.Layout.Row = 3; ctl.Layout.Column = [1 2]; ctl.Padding = [0 0 0 0];
ctl.ColumnWidth = {50, 40, 40, 50, '1x', 50, 40, 40, 70, 90, 90, 90};
b10m = uibutton(ctl, 'Text', '◀◀'); b1m = uibutton(ctl, 'Text', '◀');
uilabel(ctl, 'Text', '프레임', 'HorizontalAlignment', 'right');
ef = uieditfield(ctl, 'numeric', 'Limits', [x(1) x(end)], 'RoundFractionalValues', 'on', 'Value', x(1));
sl = uislider(ctl, 'Limits', [x(1) x(end)], 'Value', x(1), 'MajorTicks', x(1):500:x(end));
b1p = uibutton(ctl, 'Text', '▶'); b10p = uibutton(ctl, 'Text', '▶▶'); uilabel(ctl, 'Text', '');
bPlay = uibutton(ctl, 'state', 'Text', '재생'); bTr = uibutton(ctl, 'Text', '다음 전환'); bBad = uibutton(ctl, 'Text', '다음 Bad'); bSave = uibutton(ctl, 'Text', '그림 저장');

idx = 1;
if ~isempty(startFrame), idx = max(1, min(N, startFrame - x(1) + 1)); end
hImg = []; tmr = [];
show(idx);

if batch
    od = fullfile(S.out, '프레임보기'); if ~exist(od, 'dir'), mkdir(od); end
    for f = saveFrames(:)'
        show(max(1, min(N, f - x(1) + 1))); drawnow;
        exportapp(fig, fullfile(od, sprintf('프레임_%06d.png', f)));
    end
    fprintf('저장: %s (%d장)\n', od, numel(saveFrames)); delete(fig); app = []; return;
end

% 버튼은 누를 때의 idx 를 써야 함 (익명 함수 @() show(idx + 1) 은 만들 때의 idx 를 기억해서 늘 같은 프레임으로 감)
b1m.ButtonPushedFcn = @(~, ~) stepBy(-1);  b1p.ButtonPushedFcn = @(~, ~) stepBy(1);
b10m.ButtonPushedFcn = @(~, ~) stepBy(-10); b10p.ButtonPushedFcn = @(~, ~) stepBy(10);
ef.ValueChangedFcn = @(s, ~) show(s.Value - x(1) + 1);
sl.ValueChangedFcn = @(s, ~) show(round(s.Value) - x(1) + 1);
sl.ValueChangingFcn = @(~, e) show(round(e.Value) - x(1) + 1);
bTr.ButtonPushedFcn = @(~, ~) show(nextOf(find(tr > 0)));
bBad.ButtonPushedFcn = @(~, ~) show(nextOf(find(st == 3 & [true; st(1:end - 1) ~= 3])));
bSave.ButtonPushedFcn = @(~, ~) saveNow();
bPlay.ValueChangedFcn = @(s, ~) play(s.Value);
for a = plotAxes, a.ButtonDownFcn = @(s, e) show(round(e.IntersectionPoint(1)) - x(1) + 1); set(a.Children, 'HitTest', 'off'); end
fig.KeyPressFcn = @keyPress;
fig.CloseRequestFcn = @(~, ~) closeAll();
app = fig;

    function show(i)
        idx = max(1, min(N, round(i))); f = x(idx);
        fn = fullfile(RGBDIR, sprintf('%06d.png', f));
        if isfile(fn), im = imread(fn); else, im = 255 * ones(384, 672, 3, 'uint8'); end
        if isempty(hImg) || ~isvalid(hImg)
            cla(axImg); hImg = image(axImg, im); axis(axImg, 'image'); axis(axImg, 'off'); hold(axImg, 'on');
        else
            hImg.CData = im; delete(findobj(axImg, 'Tag', 'ov'));
        end
        c = S.col(st(idx), :);
        rectangle(axImg, 'Position', [1 1 size(im, 2) - 1 size(im, 1) - 1], 'EdgeColor', c, 'LineWidth', 9, 'Tag', 'ov');
        lane(T{idx, {'tl0', 'tl1', 'tl2', 'tl3'}}, [0.608 0.188 0.851], ':', 2.2);
        lane(T{idx, {'tr0', 'tr1', 'tr2', 'tr3'}}, [0.608 0.188 0.851], ':', 2.2);
        lane(T{idx, {'left0', 'left1', 'left2', 'left3'}}, [0.122 0.435 0.749], '-', 2.2);
        lane(T{idx, {'right0', 'right1', 'right2', 'right3'}}, [0.878 0.341 0.102], '-', 2.2);
        lane(T{idx, {'path0', 'path1', 'path2', 'path3'}}, [0.1 0.75 0.3], '-', 3.5);
        axImg.XLim = [0.5 size(im, 2) + 0.5]; axImg.YLim = [0.5 size(im, 1) + 0.5];
        text(axImg, 12, 26, sprintf('%d   %s   신뢰도 %d', f, S.name{st(idx)}, round(T.score(idx))), 'Color', 'w', ...
             'BackgroundColor', c * 0.85, 'FontSize', 15, 'FontWeight', 'bold', 'FontName', S.font, 'Tag', 'ov');
        for q = 1:3, cur(q).Value = f; end
        ef.Value = f; sl.Value = f;
        info.Value = infoText(idx);
        drawnow limitrate;
    end

    function stepBy(n)
        show(idx + n);
    end

    function lane(C, col, ls, lw)
        if any(~isfinite(C)), return; end
        X = linspace(2.5, 12, 60); Y = C(1) + C(2) * X + C(3) * X.^2 + C(4) * X.^3;
        p = deg2rad(CAM.pitch); zc = X * cos(p) + CAM.h * sin(p);
        u = 516.9537 * (-Y ./ zc) + 331.5627; v = 516.8018 * ((-X * sin(p) + CAM.h * cos(p)) ./ zc) + 191.5408;
        ok = u > -50 & u < 722 & v > -50 & v < 434; u(~ok) = NaN;
        plot(axImg, u, v, ls, 'Color', col, 'LineWidth', lw, 'Tag', 'ov', 'Clipping', 'on');
    end

    function s = infoText(i)
        sv = @(v) LANETYPE{min(max(v, 0), 4) + 1};
        ps = 'NaN'; if isKey(PATHST, T.path_state(i)), ps = PATHST(T.path_state(i)); end
        if lastTr(i) > 0
            j = lastTr(i); why = sprintf('%s  (프레임 %d, %d프레임 전)', TRTXT{tr(j)}, x(j), i - j);
        else
            why = '시작 상태 Good (아직 전환 없음)';
        end
        nowTr = '없음'; if tr(i) > 0, nowTr = TRTXT{tr(i)}; end
        cond = T.condition(i); if ismissing(cond) || cond == "", cond = "(감점 조건 없음 = 100점)"; end
        s = {sprintf('프레임 %d   (%d / %d)', x(i), i, N); ''
             sprintf('상태      %s', S.name{st(i)})
             sprintf('신뢰도    %d  (H/H = 100 · 그 밖에는 1프레임 1점씩 내려가고 5점씩 올라감 · 조건 점수 100 이면 바로 100 · 한쪽이라도 H 또는 L 이고 경로 있으면 하한 60 · Bad 아님)', round(T.score(i)))
             sprintf('조건 점수 %d점  (이 프레임 조건만 본 점수)', round(T.score_raw(i)))
             sprintf('고치기 전 ver02 상태  %s · ver02_3 상태  %s', S.name{T.state_ver02(i)}, S.name{T.state_ver02_3(i)})
             sprintf('이 프레임 전환   %s', nowTr)
             sprintf('지금 상태가 된 이유   %s', why); ''
             '조건 점수를 정한 조건 (가장 낮은 점수 조건)'
             sprintf('  %s', cond)
             sprintf('  (이 조건 수준: %s · 85점 이상 Good · 60~84 Normal · 60 미만 Bad 수준)', T.cond_level(i)); ''
             sprintf('왼쪽 차선    %s', sv(T.status_l(i)))
             sprintf('오른쪽 차선  %s', sv(T.status_r(i)))
             sprintf('경로         %s', ps); ''
             sprintf('C0 (m)   T7 왼 %.2f · 오 %.2f   후처리 왼 %.2f · 오 %.2f', T.tl0(i), T.tr0(i), T.left0(i), T.right0(i))
             sprintf('         중앙선 %.2f · 경로 %.2f', T.center0(i), T.path0(i)); ''
             '영상: 보라 점선 T7 · 파랑/주황 후처리 왼/오 · 초록 경로 · 테두리 = 상태'};
    end

    function j = nextOf(list)
        j = list(find(list > idx, 1)); if isempty(j), j = idx; end
    end

    function saveNow()
        od = fullfile(S.out, '프레임보기'); if ~exist(od, 'dir'), mkdir(od); end
        fn = fullfile(od, sprintf('프레임_%06d.png', x(idx))); exportapp(fig, fn);
        uialert(fig, fn, '저장함', 'Icon', 'success');
    end

    function play(on)
        if on
            bPlay.Text = '정지';
            tmr = timer('Period', 0.2, 'ExecutionMode', 'fixedRate', 'TimerFcn', @(~, ~) step());   % 0.2 s = 1프레임 (5 fps)
            start(tmr);
        else
            bPlay.Text = '재생'; stopTimer();
        end
    end
    function step()
        if ~isvalid(fig), stopTimer(); return; end
        if idx >= N, bPlay.Value = false; play(false); return; end
        show(idx + 1);
    end
    function stopTimer()
        if ~isempty(tmr) && isvalid(tmr), stop(tmr); delete(tmr); end; tmr = [];
    end

    function keyPress(~, e)
        n = 1; if any(strcmp(e.Modifier, 'shift')), n = 10; end
        switch e.Key
            case 'rightarrow', show(idx + n);
            case 'leftarrow',  show(idx - n);
            case 'space', bPlay.Value = ~bPlay.Value; play(bPlay.Value);
        end
    end

    function closeAll()
        stopTimer(); delete(fig);
    end
end
