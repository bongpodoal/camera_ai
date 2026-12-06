function out = lane_video_ver02_4(runDir, frames, fps)
%LANE_VIDEO_VER02_4  상태기 ver02_4 (확정) 결과를 RGB 원본 전체 영상으로 저장
%   lane_video_ver02_4                       → 가장 최근 *_표준데이터전체_ver02_4 폴더, 전체 2502~7007, 5 fps (실제 속도: 1프레임 = 0.2 s)
%   lane_video_ver02_4(runDir, 3000:3300)    → 그 프레임만
%   lane_video_ver02_4(runDir, [], 10)       → 10 fps (2배속)
%   저장: runDir/결과_matlab/영상_ver02_4_<처음>-<끝>.mp4 (mp4 를 못 쓰면 .avi)
%   화면: 왼쪽 위 RGB + 차선 (보라 점선 T7 · 파랑/주황 후처리 왼/오 · 초록 경로 · 테두리 = 상태)
%         오른쪽 위 상태 · 신뢰도 · 조건 점수 · 전환 · 점수를 정한 조건 · 차선 종류
%         아래 신뢰도(검정)·조건 점수(회색) 그래프, 배경 = 상태, 앞뒤 150프레임(30 s) 창이 따라감
if nargin < 1 || isempty(runDir)
    dd = dir(fullfile(fileparts(fileparts(mfilename('fullpath'))), '*_표준데이터전체_ver02_4*')); dd = dd([dd.isdir]);
    assert(~isempty(dd), '표준데이터전체_ver02_4 실행 폴더가 없음'); [~, k] = max([dd.datenum]); runDir = dd(k).name;
end
if nargin < 2, frames = []; end
if nargin < 3 || isempty(fps), fps = 5; end
S = style_ver02(runDir); CAM.h = 1.1; CAM.pitch = 2.4;
RGBDIR = fullfile(getenv('HOME'), 'Desktop', 'ayolom_matlab', 'RGB');
opts = detectImportOptions(fullfile(S.data, '표준데이터_전체_프레임별_ver02_4.csv'), 'Encoding', 'UTF-8', 'VariableNamingRule', 'preserve');
opts = setvartype(opts, {'transition', 'condition', 'cond_level'}, 'string');
T = readtable(fullfile(S.data, '표준데이터_전체_프레임별_ver02_4.csv'), opts);
hh = T.status_l == 1 & T.status_r == 1; oneh = xor(T.status_l == 1, T.status_r == 1) & T.path_state ~= 0;
[st, tr] = lane_state_machine_ver02_4(T.score_raw, T.valid == 1, hh, oneh);
assert(all(st == T.state_py), 'MATLAB 상태기와 Python 결과가 다름');
x = T.frame; N = numel(x);
if isempty(frames), sel = 1:N; else, sel = find(ismember(x, frames))'; end
TRTXT = {'D1 Good → Normal (신뢰도 85 미만 2프레임 연속)', 'D2 Normal → Bad (신뢰도 60 미만 3프레임 연속)', 'U1 Bad → Normal (신뢰도 75 이상 5프레임 연속)', ...
         'U2 Normal → Good (신뢰도 95 이상 5프레임 연속)', 'HH 양쪽 H → Good (신뢰도 100)', 'T0 후처리 결과 2프레임 안 옴 → Bad'};
LANETYPE = {'X 없음', 'H 카메라', 'L 예측', 'V_H 가상(반대쪽 실측)', 'V_L 가상(반대쪽 예측)'};
PATHST = {'0 없음', '1 유효', '2 유지 (직전 경로)', '3 직진 보정', '4 H 차선으로 확정'};
lastTr = zeros(N, 1); k = 0; for i = 1:N, if tr(i) > 0, k = i; end; lastTr(i) = k; end

fig = figure('Visible', 'off', 'Color', 'w', 'Units', 'pixels', 'Position', [0 0 1600 900], 'Resize', 'off');
axImg = axes(fig, 'Units', 'pixels', 'Position', [20 330 880 503]); axis(axImg, 'off');
axTxt = axes(fig, 'Units', 'pixels', 'Position', [920 330 670 560]); axis(axTxt, 'off'); axTxt.XLim = [0 1]; axTxt.YLim = [0 1];
axS = axes(fig, 'Units', 'pixels', 'Position', [70 50 1500 240]); hold(axS, 'on'); box(axS, 'on');
state_band_ver02(axS, x, st, S);
plot(axS, x, T.score_raw, '-', 'Color', [0.6 0.6 0.6], 'LineWidth', 0.8); plot(axS, x, T.score, 'k-', 'LineWidth', 1.6);
for y = [95 85 75 60], yline(axS, y, ':', 'Color', [0.35 0.35 0.35]); end
axS.YLim = [-3 103]; ylabel(axS, '신뢰도 (검정) · 조건 점수 (회색)'); xlabel(axS, '프레임 (1프레임 = 0.2 s)');
cur = xline(axS, x(1), 'k-', 'LineWidth', 2);
title(axImg, ''); hTitle = annotation(fig, 'textbox', [0.012 0.935 0.98 0.06], 'String', '', 'EdgeColor', 'none', 'FontSize', 15, 'FontWeight', 'bold', 'FontName', S.font, 'Interpreter', 'none');
im0 = zeros(384, 672, 3, 'uint8'); hImg = image(axImg, im0); axis(axImg, 'image'); axis(axImg, 'off'); hold(axImg, 'on');
hTxt = text(axTxt, 0, 1, '', 'VerticalAlignment', 'top', 'FontSize', 13, 'FontName', S.font, 'Interpreter', 'none');

od = S.out; fn = fullfile(od, sprintf('영상_ver02_4_%d-%d', x(sel(1)), x(sel(end))));
try
    vw = VideoWriter([fn '.mp4'], 'MPEG-4'); vw.Quality = 90; out = [fn '.mp4'];
catch
    vw = VideoWriter([fn '.avi'], 'Motion JPEG AVI'); vw.Quality = 75; out = [fn '.avi'];
end
vw.FrameRate = fps; open(vw); t0 = tic;
for n = 1:numel(sel)
    i = sel(n); f = x(i);
    p = fullfile(RGBDIR, sprintf('%06d.png', f));
    if isfile(p), im = imread(p); else, im = 255 * ones(384, 672, 3, 'uint8'); end
    hImg.CData = im; delete(findobj(axImg, 'Tag', 'ov')); c = S.col(st(i), :);
    rectangle(axImg, 'Position', [1 1 size(im, 2) - 1 size(im, 1) - 1], 'EdgeColor', c, 'LineWidth', 8, 'Tag', 'ov');
    lane(T{i, {'tl0', 'tl1', 'tl2', 'tl3'}}, [0.608 0.188 0.851], ':', 2);
    lane(T{i, {'tr0', 'tr1', 'tr2', 'tr3'}}, [0.608 0.188 0.851], ':', 2);
    lane(T{i, {'left0', 'left1', 'left2', 'left3'}}, [0.122 0.435 0.749], '-', 2);
    lane(T{i, {'right0', 'right1', 'right2', 'right3'}}, [0.878 0.341 0.102], '-', 2);
    lane(T{i, {'path0', 'path1', 'path2', 'path3'}}, [0.1 0.75 0.3], '-', 3.2);
    axImg.XLim = [0.5 672.5]; axImg.YLim = [0.5 384.5];
    text(axImg, 12, 24, sprintf('%s  신뢰도 %d', S.name{st(i)}, round(T.score(i))), 'Color', 'w', 'BackgroundColor', c * 0.85, ...
         'FontSize', 16, 'FontWeight', 'bold', 'FontName', S.font, 'Tag', 'ov');
    hTitle.String = sprintf('상태기 ver02_4 (확정) · RGB 원본 프레임 %d  (%d / %d) · %.1f s', f, i, N, (i - 1) * 0.2);
    nowTr = '없음'; if tr(i) > 0, nowTr = TRTXT{tr(i)}; end
    if lastTr(i) > 0, j = lastTr(i); why = sprintf('%s\n      (프레임 %d, %.1f s 전)', TRTXT{tr(j)}, x(j), (i - j) * 0.2); else, why = '시작 상태 Good'; end
    cond = T.condition(i); if ismissing(cond), cond = "(감점 조건 없음)"; end
    rule = '';
    if hh(i), rule = '양쪽 H → 신뢰도 100 · Good';
    elseif oneh(i), rule = '한쪽 H (경로 있음) → 신뢰도 하한 60';
    end
    hTxt.String = sprintf(['상태          %s\n신뢰도        %d   (조건 점수 %d점)\n적용 규칙     %s\n이 프레임 전환  %s\n지금 상태가 된 이유\n      %s\n\n' ...
        '조건 점수를 정한 조건 (가장 낮은 점수)\n%s\n\n왼쪽 차선    %s\n오른쪽 차선  %s\n경로          %s'], ...
        S.name{st(i)}, round(T.score(i)), round(T.score_raw(i)), ifelse(rule), nowTr, why, wrapTxt(char(cond), 46), ...
        LANETYPE{min(max(T.status_l(i), 0), 4) + 1}, LANETYPE{min(max(T.status_r(i), 0), 4) + 1}, PATHST{min(max(T.path_state(i), 0), 4) + 1});
    hTxt.Color = [0.1 0.1 0.1];
    cur.Value = f; axS.XLim = [f - 150, f + 150];
    writeVideo(vw, getframe(fig));
    if mod(n, 500) == 0, fprintf('%d / %d  (%.0f s)\n', n, numel(sel), toc(t0)); end
end
close(vw); close(fig); fprintf('저장: %s (%d프레임, %d fps, %.0f s 걸림)\n', out, numel(sel), fps, toc(t0));

    function lane(C, col, ls, lw)
        if any(~isfinite(C)), return; end
        X = linspace(2.5, 12, 60); Y = C(1) + C(2) * X + C(3) * X.^2 + C(4) * X.^3;
        pr = deg2rad(CAM.pitch); zc = X * cos(pr) + CAM.h * sin(pr);
        u = 516.9537 * (-Y ./ zc) + 331.5627; v = 516.8018 * ((-X * sin(pr) + CAM.h * cos(pr)) ./ zc) + 191.5408;
        ok = u > -50 & u < 722 & v > -50 & v < 434; u(~ok) = NaN;
        plot(axImg, u, v, ls, 'Color', col, 'LineWidth', lw, 'Tag', 'ov', 'Clipping', 'on');
    end
end

function s = ifelse(r)
if isempty(r), s = '기본 (1프레임 1점씩 내려감 · 5점씩 올라감 · 100점이면 바로 100)'; else, s = r; end
end

function s = wrapTxt(t, w)
s = ''; line = '';
for k = 1:numel(t)
    line = [line t(k)]; %#ok<AGROW>
    if numel(line) >= w && t(k) == ' ', s = [s '  ' strtrim(line) newline]; line = ''; end %#ok<AGROW>
end
s = [s '  ' strtrim(line)];
end
