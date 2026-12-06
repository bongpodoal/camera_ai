function app = lane_condition_viewer_ver02(condId, saveN, runDir)
%LANE_CONDITION_VIEWER_VER02  상태별 조건(ver02)마다 그 조건이 점수를 정한 RGB 시나리오 프레임과 결과를 보기
%   lane_condition_viewer_ver02            → 창 열기 (왼쪽 위 조건 목록에서 조건 클릭 → 왼쪽 아래 프레임 목록 → 프레임 클릭)
%   lane_condition_viewer_ver02(120)       → 조건 120번을 고른 채로 열기 (번호 = 엑셀 Good·Normal·Bad 시트의 '조건번호(MATLAB)')
%   lane_condition_viewer_ver02(120, 6)    → 창 없이 조건 120번 프레임 6장을 그림으로 저장 (실행 폴더/결과_matlab/조건보기/)
%   runDir 생략 = 20261203_2200_전환기준_후보비교_RGB실차설정 (RGB 시나리오 162개, 카메라 1.1 m · 후보정 판정 + C0 튐 거절 3프레임)
%
%   영상: 시나리오 영상 그대로 (변형 들어간 영상). 테두리 색 = 그 프레임 상태 (초록 Good · 주황 Normal · 빨강 Bad)
%         보라 점선 T7 차선 · 파랑/주황 후처리 왼/오 · 초록 굵은 선 = 경로 · 흰 점선 = 원본(변형 없는 영상)의 경로 = 참값
%   결과: 맞음 = 경로가 5 m 앞에서 원본 경로와 0.3 m 안 · 틀림 = 0.3 m 넘게 다르거나 경로 없음 · 기준 없음 = 원본도 양쪽 차선 H 가 아님
%   아래 그래프: 그 시나리오 70프레임. 배경 = 상태 · 검은 선 = 점수 · 빨간 선 = 오차 e5 (오른쪽 축) · 회색 칸 = 영상 변형 구간
%                ◆ = 고른 조건이 점수를 정한 프레임 · 세로 선 = 지금 프레임. 그래프 클릭 = 그 프레임으로
%   조작: ◀ ▶ 시나리오 안 1프레임 · 이전/다음 해당 = 고른 조건의 이전/다음 프레임 · 그림 저장 · 키보드 ← → , PageUp/PageDown
here = fileparts(mfilename('fullpath')); base = fileparts(here);
if nargin < 3 || isempty(runDir), runDir = '20261203_2200_전환기준_후보비교_RGB실차설정'; end
if ~isfolder(runDir), runDir = fullfile(base, runDir); end
if nargin < 1, condId = []; end
if nargin < 2, saveN = []; end
D = fullfile(runDir, 'data'); OUTD = fullfile(runDir, '결과_matlab', '조건보기');
FONT = 'Noto Sans CJK KR';
BG = [0.812 0.925 0.812; 0.992 0.890 0.690; 0.965 0.788 0.788]; COL = [0.180 0.620 0.267; 0.941 0.706 0.161; 0.839 0.271 0.271];
SN = {'Good', 'Normal', 'Bad'};
TRTXT = containers.Map({'T0', 'T1', 'T2', 'T3', 'T4', 'T5'}, {'T0 후처리 결과 2프레임 안 옴 → Bad', 'T1 60점 미만 2프레임 연속 → Bad', ...
    'T2 85점 미만 → Normal', 'T3 75점 이상 5프레임 연속 → Normal', 'T4 95점 이상 3프레임 연속 → Good', 'T5 95점 이상 5프레임 연속 → Good'});
LT = containers.Map({'H', 'L', 'V_H', 'V_L', 'X', '-'}, {'H 카메라로 봄', 'L 앞 프레임으로 예측', 'V_H 가상 (반대쪽 실측)', 'V_L 가상 (반대쪽 예측)', 'X 없음', '- 결과 없음'});
PS = {'0 없음', '1 유효', '2 유지 (직전 경로)', '3 직진 보정', '4 H 확정'};
CAM.h = 1.1; CAM.pitch = 2.4;

Cd = readtable(fullfile(D, '조건목록_ver02.csv'), 'TextType', 'string', 'VariableNamingRule', 'preserve', 'Encoding', 'UTF-8');
F = readtable(fullfile(D, 'RGB시나리오_프레임별_ver02.csv'), 'TextType', 'string', 'VariableNamingRule', 'preserve', 'Encoding', 'UTF-8');
F.transition(ismissing(F.transition)) = ""; Cd.changed(ismissing(Cd.changed)) = "";
[~, lv] = ismember(Cd.level, SN); Cd = sortrows(addvars(Cd, lv, 'NewVariableNames', 'lv'), {'lv', 'frames_all'}, {'ascend', 'descend'});   % 상태 순 · 프레임 많은 순
N = height(F);

batch = ~isempty(saveN); vis = 'on'; if batch, vis = 'off'; end
fig = uifigure('Name', ['조건별 RGB 프레임 보기 ver02 — ' char(string(runDir))], 'Position', [30 30 1760 1000], 'Visible', vis, 'Color', 'w');
g = uigridlayout(fig, [1 2]); g.ColumnWidth = {'0.95x', '1.25x'}; g.Padding = [6 6 6 6];

% ---- 왼쪽: 조건 목록 · 프레임 목록
gl = uigridlayout(g, [4 1]); gl.RowHeight = {28, '1.25x', 24, '1x'}; gl.Padding = [0 0 0 0];
gf = uigridlayout(gl, [1 4]); gf.ColumnWidth = {60, 110, 60, '1x'}; gf.Padding = [0 0 0 0];
uilabel(gf, 'Text', '상태', 'HorizontalAlignment', 'right', 'FontName', FONT);
dd = uidropdown(gf, 'Items', {'전체', 'Good', 'Normal', 'Bad'}, 'Value', '전체', 'FontName', FONT);
uilabel(gf, 'Text', '찾기', 'HorizontalAlignment', 'right', 'FontName', FONT);
ed = uieditfield(gf, 'text', 'FontName', FONT, 'Placeholder', '조건 글 일부 (예: 차로 폭, V_H, 경로 상태 0)');
tc = uitable(gl, 'FontName', FONT, 'RowName', {}, 'SelectionType', 'row');
lblF = uilabel(gl, 'Text', '조건을 고르면 그 조건이 점수를 정한 프레임이 아래에 나옴', 'FontName', FONT, 'FontWeight', 'bold');
tf = uitable(gl, 'FontName', FONT, 'RowName', {}, 'SelectionType', 'row');

% ---- 오른쪽: 영상 · 정보 · 그래프 · 버튼
gr = uigridlayout(g, [3 1]); gr.RowHeight = {'1.3x', '0.62x', 40}; gr.Padding = [0 0 0 0];
gt = uigridlayout(gr, [1 2]); gt.ColumnWidth = {'1.45x', '1x'}; gt.Padding = [0 0 0 0];
axI = uiaxes(gt); axis(axI, 'off'); axI.Toolbar.Visible = 'off';
info = uitextarea(gt, 'Editable', 'off', 'FontName', FONT, 'FontSize', 13);
axT = uiaxes(gr); axT.FontName = FONT;
gb = uigridlayout(gr, [1 7]); gb.ColumnWidth = {50, 50, 110, 110, '1x', 100, 100}; gb.Padding = [0 0 0 0];
b1m = uibutton(gb, 'Text', '◀'); b1p = uibutton(gb, 'Text', '▶');
bPrev = uibutton(gb, 'Text', '이전 해당', 'FontName', FONT); bNext = uibutton(gb, 'Text', '다음 해당', 'FontName', FONT);
lblPos = uilabel(gb, 'Text', '', 'FontName', FONT); uilabel(gb, 'Text', '');
bSave = uibutton(gb, 'Text', '그림 저장', 'FontName', FONT);

condShown = Cd; cur = 0; matches = []; idx = 0; hImg = []; t0 = tic;
fillConds(); if batch, fprintf('조건 목록 %.1f s\n', toc(t0)); end
if isempty(condId) && height(condShown) > 0, condId = condShown.cond_id(1); end      % 처음 열면 맨 위 조건을 골라 둠
if ~isempty(condId), selectCond(condId); end
if batch, fprintf('조건 선택 %.1f s\n', toc(t0)); end

if batch
    if ~exist(OUTD, 'dir'), mkdir(OUTD); end
    n = min(saveN, numel(matches));
    pick = matches(round(linspace(1, numel(matches), n)));
    for i = pick(:)'
        show(i); drawnow; fprintf('그림 %.1f s\n', toc(t0));
        exportapp(fig, fullfile(OUTD, sprintf('조건%03d_%s_%06d.png', cur, F.sid(i), F.frame(i))));
    end
    fprintf('저장: %s (%d장)\n', OUTD, n); delete(fig); app = []; return;
end

dd.ValueChangedFcn = @(~, ~) fillConds(); ed.ValueChangedFcn = @(~, ~) fillConds();
% 표 클릭: R2026b 의 행 선택(SelectionType 'row')은 SelectionChangedFcn 으로 옴. 예전 버전 대비 CellSelectionCallback 도 같이 씀
tc.CellSelectionCallback = @onCond; tf.CellSelectionCallback = @onFrame;
if isprop(tc, 'SelectionChangedFcn'), tc.SelectionChangedFcn = @onCond; tf.SelectionChangedFcn = @onFrame; end
b1m.ButtonPushedFcn = @(~, ~) step(-1); b1p.ButtonPushedFcn = @(~, ~) step(1);
bPrev.ButtonPushedFcn = @(~, ~) jump(-1); bNext.ButtonPushedFcn = @(~, ~) jump(1);
bSave.ButtonPushedFcn = @(~, ~) saveNow();
fig.KeyPressFcn = @keyPress;
app = fig;

    function r = pickedRow(e)
        r = [];
        if isprop(e, 'Selection') || (isstruct(e) && isfield(e, 'Selection')), r = e.Selection; end
        if isempty(r) && (isprop(e, 'Indices') || (isstruct(e) && isfield(e, 'Indices'))), r = e.Indices; end
        if ~isempty(r), r = r(1, 1); end
    end

    function onCond(~, e)
        r = pickedRow(e); if isempty(r) || r > height(condShown), return; end
        if condShown.cond_id(r) ~= cur, selectCond(condShown.cond_id(r)); end
    end

    function onFrame(~, e)
        r = pickedRow(e); if isempty(r) || r > numel(matches), return; end
        if matches(r) ~= idx, show(matches(r)); end
    end

    function fillConds()
        m = true(height(Cd), 1);
        if ~strcmp(dd.Value, '전체'), m = m & Cd.level == dd.Value; end
        if strlength(string(ed.Value)) > 0, m = m & contains(Cd.condition, string(ed.Value)); end
        condShown = Cd(m, :);
        tc.Data = table(condShown.cond_id, condShown.level, condShown.score, condShown.frames_all, condShown.wrong_pct, ...
            condShown.state_good, condShown.state_normal, condShown.state_bad, condShown.changed, condShown.condition, ...
            'VariableNames', {'번호', '수준', '점수', '프레임', '틀림%', '→Good', '→Normal', '→Bad', '바뀜', '조건'});
        tc.ColumnWidth = {42, 58, 42, 52, 48, 56, 66, 50, 86, 'auto'};
        removeStyle(tc);
        for s = 1:3
            r = find(condShown.level == SN{s});
            if ~isempty(r), addStyle(tc, uistyle('BackgroundColor', BG(s, :)), 'cell', [r(:) 2 * ones(numel(r), 1)]); end
        end
    end

    function selectCond(c)
        cur = c; r = Cd(Cd.cond_id == c, :);
        if isempty(r), return; end
        matches = find(F.cond_id == c);
        res = strings(numel(matches), 1);
        res(F.ref_ok(matches) == 0) = "기준 없음"; res(F.ref_ok(matches) == 1 & F.wrong(matches) == 1) = "틀림"; res(F.ref_ok(matches) == 1 & F.wrong(matches) == 0) = "맞음";
        e5 = F.e5(matches); e5(e5 >= 99) = NaN;
        tf.Data = table(F.sid(matches), F.expect(matches), F.name(matches), F.frame(matches), F.k(matches), string(SN(F.state(matches))'), round(F.score(matches)), res, round(e5, 2), ...
            'VariableNames', {'시나리오', '기대', '이름', '프레임', 'k', '상태', '점수', '결과', '오차e5(m)'});
        tf.ColumnWidth = {62, 54, 'auto', 60, 40, 60, 44, 70, 72};
        removeStyle(tf);
        for s = 1:3
            q = find(F.state(matches) == s);
            if ~isempty(q), addStyle(tf, uistyle('BackgroundColor', BG(s, :)), 'cell', [q(:) 6 * ones(numel(q), 1)]); end
        end
        q = find(res == "틀림"); if ~isempty(q), addStyle(tf, uistyle('FontColor', [0.75 0 0], 'FontWeight', 'bold'), 'cell', [q(:) 8 * ones(numel(q), 1)]); end
        lblF.Text = sprintf('조건 %d (%s · %g점): %d프레임 — %s', c, r.level, r.score, numel(matches), r.condition);
        if ~isempty(matches), show(matches(1)); end
    end

    function show(i)
        idx = max(1, min(N, i)); sid = F.sid(idx); fr = F.frame(idx);
        fn = fullfile(D, 'RGB_시나리오', sid, sprintf('%06d.jpg', fr));
        if isfile(fn), im = imread(fn); else, im = 255 * ones(384, 672, 3, 'uint8'); end
        if isempty(hImg) || ~isvalid(hImg)
            cla(axI); hImg = image(axI, im); axis(axI, 'image'); axis(axI, 'off'); hold(axI, 'on');
        else
            hImg.CData = im; delete(findobj(axI, 'Tag', 'ov'));
        end
        s = F.state(idx); c = COL(s, :);
        rectangle(axI, 'Position', [1 1 size(im, 2) - 1 size(im, 1) - 1], 'EdgeColor', c, 'LineWidth', 9, 'Tag', 'ov');
        lane(coef('ref'), [1 1 1], '--', 2.6);
        lane(coef('tl'), [0.608 0.188 0.851], ':', 2.2); lane(coef('tr'), [0.608 0.188 0.851], ':', 2.2);
        lane(coef('left'), [0.122 0.435 0.749], '-', 2.2); lane(coef('right'), [0.878 0.341 0.102], '-', 2.2);
        lane(coef('path'), [0.1 0.75 0.3], '-', 3.5);
        axI.XLim = [0.5 size(im, 2) + 0.5]; axI.YLim = [0.5 size(im, 1) + 0.5];
        text(axI, 12, 26, sprintf('%s  %d   %s   %d점   %s', sid, fr, SN{s}, round(F.score(idx)), resultText(idx)), 'Color', 'w', ...
            'BackgroundColor', c * 0.85, 'FontSize', 14, 'FontWeight', 'bold', 'FontName', FONT, 'Tag', 'ov', 'Interpreter', 'none');
        timeline(sid);
        info.Value = infoText(idx);
        k = find(matches == idx, 1);
        if isempty(k), lblPos.Text = '(고른 조건이 점수를 정한 프레임 아님)'; else, lblPos.Text = sprintf('해당 %d / %d', k, numel(matches)); end
        drawnow limitrate;
    end

    function C = coef(p)
        C = [F.([p '0'])(idx), F.([p '1'])(idx), F.([p '2'])(idx), F.([p '3'])(idx)];
    end

    function lane(C, col, ls, lw)
        if any(~isfinite(C)), return; end
        X = linspace(2.5, 12, 60); Y = C(1) + C(2) * X + C(3) * X.^2 + C(4) * X.^3;
        p = deg2rad(CAM.pitch); zc = X * cos(p) + CAM.h * sin(p);
        u = 516.9537 * (-Y ./ zc) + 331.5627; v = 516.8018 * ((-X * sin(p) + CAM.h * cos(p)) ./ zc) + 191.5408;
        ok = u > -50 & u < 722 & v > -50 & v < 434; u(~ok) = NaN;
        plot(axI, u, v, ls, 'Color', col, 'LineWidth', lw, 'Tag', 'ov', 'Clipping', 'on');
    end

    function timeline(sid)
        r = find(F.sid == sid); x = F.frame(r); st = F.state(r);
        cla(axT, 'reset'); hold(axT, 'on'); axT.FontName = FONT;
        yyaxis(axT, 'left'); cla(axT);
        j = 1;
        while j <= numel(r)
            k = j; while k < numel(r) && st(k + 1) == st(j), k = k + 1; end
            patch(axT, [x(j) - 0.5 x(k) + 0.5 x(k) + 0.5 x(j) - 0.5], [-5 -5 105 105], BG(st(j), :), 'EdgeColor', 'none', 'HitTest', 'off');
            j = k + 1;
        end
        on = find(F.on(r) == 1);
        if ~isempty(on), patch(axT, [x(on(1)) - 0.5 x(on(end)) + 0.5 x(on(end)) + 0.5 x(on(1)) - 0.5], [-5 -5 3 3], [0.45 0.45 0.45], 'EdgeColor', 'none', 'HitTest', 'off'); end
        plot(axT, x, F.score(r), 'k-', 'LineWidth', 1.2, 'HitTest', 'off');
        for y = [95 85 75 60], yline(axT, y, ':', 'Color', [0.4 0.4 0.4], 'HitTest', 'off'); end
        hit = r(F.cond_id(r) == cur);
        if ~isempty(hit), plot(axT, F.frame(hit), F.score(hit), 'd', 'MarkerSize', 7, 'MarkerFaceColor', [0.15 0.15 0.15], 'MarkerEdgeColor', 'w', 'HitTest', 'off'); end
        trI = r(F.transition(r) ~= "");
        for t = trI(:)', text(axT, F.frame(t), 101, F.transition(t), 'FontSize', 9, 'HorizontalAlignment', 'center', 'VerticalAlignment', 'bottom', 'HitTest', 'off'); end
        axT.YLim = [-5 112]; ylabel(axT, '점수'); axT.YColor = [0 0 0];
        yyaxis(axT, 'right'); cla(axT);
        e = F.e5(r); e(e >= 99) = 1.5; e(F.ref_ok(r) == 0) = NaN;
        plot(axT, x, e, '-', 'Color', [0.85 0.1 0.1], 'LineWidth', 1.1, 'HitTest', 'off');
        yline(axT, 0.3, '--', 'Color', [0.85 0.1 0.1], 'HitTest', 'off');
        axT.YLim = [0 1.6]; ylabel(axT, '오차 e5 (m, 1.5 = 경로 없음)'); axT.YColor = [0.85 0.1 0.1];
        xline(axT, F.frame(idx), 'k-', 'LineWidth', 1.8, 'HitTest', 'off');
        axT.XLim = [x(1) - 0.5 x(end) + 0.5]; xlabel(axT, sprintf('프레임   (%s · %s · 기대 %s · 회색 칸 = 영상 변형 구간)', sid, F.name(idx), F.expect(idx)));
        axT.ButtonDownFcn = @(~, ev) show(r(1) + max(0, min(numel(r) - 1, round(ev.IntersectionPoint(1)) - x(1))));
    end

    function s = resultText(i)
        if F.ref_ok(i) == 0, s = '기준 없음';
        elseif F.wrong(i) == 1
            if F.e5(i) >= 99, s = '틀림 (경로 없음)'; else, s = sprintf('틀림 %.2f m', F.e5(i)); end
        else, s = sprintf('맞음 %.2f m', F.e5(i)); end
    end

    function s = infoText(i)
        cid = F.cond_id(i); r = Cd(Cd.cond_id == cid, :);
        if isempty(r), cs = "(감점 조건 없음)"; else, cs = sprintf('%d번 (%s 수준 · %g점)\n  %s', cid, r.level, r.score, r.condition); end
        rr = find(F.sid == F.sid(i)); j = rr(rr <= i & F.transition(rr) ~= "");
        if isempty(j), why = '시나리오 시작 상태 Good (아직 전환 없음)';
        else, j = j(end); why = sprintf('%s (프레임 %d, %d프레임 전)', TRTXT(char(F.transition(j))), F.frame(j), i - j); end
        nowTr = '없음'; if F.transition(i) ~= "", nowTr = TRTXT(char(F.transition(i))); end
        onTxt = '아니오 (원본 영상)'; if F.on(i) == 1, onTxt = sprintf('예 (k = %d, 원본 영상 프레임 %d 사용)', F.k(i), F.src(i)); end
        s = {sprintf('시나리오 %s   %s   (기대 %s · %s)', F.sid(i), F.name(i), F.expect(i), F.kind(i))
             sprintf('프레임 %d   k = %d   영상 변형 중: %s', F.frame(i), F.k(i), onTxt); ''
             sprintf('상태      %s', SN{F.state(i)})
             sprintf('점수      %d점', round(F.score(i)))
             sprintf('이 프레임 전환   %s', nowTr)
             sprintf('지금 상태가 된 이유   %s', why); ''
             '점수를 정한 조건 (가장 낮은 점수 조건)'
             sprintf('  %s', cs); ''
             sprintf('결과      %s   (경로 5 m 앞 vs 원본 경로, 0.3 m 넘으면 틀림)', resultText(i))
             sprintf('왼쪽 차선    %s', LT(char(F.lane_l(i))))
             sprintf('오른쪽 차선  %s', LT(char(F.lane_r(i))))
             sprintf('경로         %s', PS{min(max(F.path_state(i), 0), 4) + 1}); ''
             '영상: 흰 점선 원본 경로(참값) · 초록 경로 · 파랑/주황 후처리 왼/오 · 보라 점선 T7 · 테두리 = 상태'};
    end

    function step(n)
        if idx == 0, return; end
        j = idx + n; if j < 1 || j > N || F.sid(j) ~= F.sid(idx), return; end
        show(j);
    end

    function jump(n)
        if isempty(matches), return; end
        if n > 0, j = matches(find(matches > idx, 1)); else, j = matches(find(matches < idx, 1, 'last')); end
        if ~isempty(j), show(j); end
    end

    function saveNow()
        if ~exist(OUTD, 'dir'), mkdir(OUTD); end
        fn = fullfile(OUTD, sprintf('조건%03d_%s_%06d.png', cur, F.sid(idx), F.frame(idx))); exportapp(fig, fn);
        uialert(fig, fn, '저장함', 'Icon', 'success');
    end

    function keyPress(~, e)
        switch e.Key
            case 'rightarrow', step(1);
            case 'leftarrow', step(-1);
            case 'pagedown', jump(1);
            case 'pageup', jump(-1);
        end
    end
end
