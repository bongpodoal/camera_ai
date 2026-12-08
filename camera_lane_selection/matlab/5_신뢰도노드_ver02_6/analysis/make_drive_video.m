function out = make_drive_video(frames, out)
%MAKE_DRIVE_VIDEO  구간(직선·곡선·차선 없음) · 신뢰도 · 좌우 차선 · 중앙선 · 조향각을 한 시간축으로 보는 영상 (3.5 m 판)
%   make_drive_video                 표준영상 전체 (7,301프레임, 5 fps, 약 24분) → 결과/주행분석_3p5_전체.mp4
%   make_drive_video([4000 4200])    그 프레임 구간만
%   화면(1920x1080): 왼쪽 = 흐르는 그래프 60초 (가운데 검은 선이 현재), 오른쪽 = 카메라 영상 + 수치, 아래 = 전체 구간에서의 위치
%   조향각은 진행 경로에서 계산한 값 (Pure Pursuit, 축거 1.0 m, 주시거리 5 m, 왼쪽 +). 실측이 아님
%   그래프는 한 번만 그려 두고 프레임마다 잘라 씀. 데이터·코드가 그대로면 다시 만들지 않음
FPS = 5; X0 = 3.5; WHEELBASE = 1.0; LOOKAHEAD = 5.0;
HERE = fileparts(mfilename('fullpath'));
DATA = fullfile(fileparts(fileparts(mfilename('fullpath'))), 'out');
VDIR = 'C:\camera_ai\표준영상';
cacheFile = fullfile(HERE, '결과', '앞3p5_node_cache.mat'); inFile = fullfile(DATA, 'inputs.csv');
Q = load(cacheFile); R = Q.R; L = Q.lines{1}; Rr = Q.lines{2}; P = Q.lines{3}; Cn = Q.center;
T = readtable(inFile, 'Encoding', 'UTF-8');
assert(isequal(T.frame, R.frame), '입력과 결과의 프레임이 다름');
N = height(R); t = (R.frame - R.frame(1)) / FPS;
if nargin < 1 || isempty(frames), idx = 1:N; tag = '전체'; else
    idx = find(R.frame >= frames(1) & R.frame <= frames(2)).'; tag = sprintf('%d_%d', frames); end
if nargin < 2, out = fullfile(HERE, '결과', ['주행분석_3p5_' tag '.mp4']); end
sigFile = [out(1:end-4) '_sig.txt'];
sig = [md5_(cacheFile) md5_(inFile) md5_([mfilename('fullpath') '.m'])];
if isfile(out) && isfile(sigFile) && strcmp(strtrim(fileread(sigFile)), sig)
    fprintf('바뀐 것이 없어 그대로 둠: %s\n', out); return
end

y = @(c, x) c(:, 1) + x * c(:, 2) + x ^ 2 * c(:, 3) + x ^ 3 * c(:, 4);
steer = @(c) atand(2 * WHEELBASE * y(c, LOOKAHEAD) ./ (LOOKAHEAD ^ 2 + y(c, LOOKAHEAD) .^ 2));
dPath = steer(P); dCen = steer(Cn);
raw = {T{:, {'tl0', 'tl1', 'tl2', 'tl3'}}, T{:, {'tr0', 'tr1', 'tr2', 'tr3'}}};

SEG = ["직선" "곡선" "차선 없음"]; SEGC = [0.55 0.75 1.00; 1.00 0.70 0.35; 0.65 0.65 0.65];
STATE = ["Good" "Normal" "Bad"]; SC = [0.10 0.62 0.22; 0.93 0.66 0.05; 0.85 0.12 0.10];
CL = [0.08 0.27 1]; CR = [0.95 0.47 0]; CC = [0.75 0 0.75]; CP = [0 0.6 0.2];
seg = 1 + (R.road_mode == 1);
[a, b] = runs_(R.srcL ~= 1 & R.srcR ~= 1);
for k = 1:numel(a), if b(k) - a(k) + 1 >= FPS, seg(a(k):b(k)) = 3; end, end

% ================= 배치 (픽셀)
W = 1920; H = 1080; LW = 150; PW = 1140; SPAN = 60; PPS = PW / SPAN;      % 1초 = 19픽셀
TOP = 36; GH = 912; OH = H - TOP - GH;                                     % 제목 · 그래프 · 전체 위치

% ---- 그래프: 한 번 그리고 60초씩 잘라 찍어 긴 띠로 이어 붙임
fig = figure('Visible', 'off', 'Color', 'w', 'InvertHardcopy', 'off', 'PaperUnits', 'inches', ...
    'PaperPosition', [0 0 (LW + PW) / 100 GH / 100], 'Position', [0 0 LW + PW GH]);
rowH = [30 60 115 55 65 205 100 115 100]; gap = 6; top = 4;
ax = gobjects(1, 9);
for r = 1:9
    ax(r) = axes(fig, 'Position', [LW / (LW + PW), (GH - top - rowH(r)) / GH, PW / (LW + PW), rowH(r) / GH]);
    hold(ax(r), 'on'); set(ax(r), 'FontSize', 8, 'Box', 'off', 'XTickLabel', [], 'Layer', 'top', 'TickLength', [0.003 0.003]);
    top = top + rowH(r) + gap;
end
% 1 구간, 2 상태 (색 띠)
blocks_(ax(1), t, seg, SEGC, [0 1]); ylim(ax(1), [0 1]); yticks(ax(1), []);
blocks_(ax(2), t, R.state, SC, [0 1]); ylim(ax(2), [0 1]); yticks(ax(2), []);
yl = {[0 105], [-0.3 2.4], [2.5 5.5], [-4 4], [-1.5 1.5], [-8 8], [-0.4 0.4]};
for r = 3:9
    blocks_(ax(r), t, seg, 1 - 0.28 * (1 - SEGC), yl{r - 2}); ylim(ax(r), yl{r - 2});
end
line_ = @(r, v, c, w) plot(ax(r), t, v, 'Color', c, 'LineWidth', w);
dot_ = @(r, v, c) plot(ax(r), t, v, '.', 'Color', c, 'MarkerSize', 5);
line_(3, R.score_raw, [0.85 0.40 0.40], 0.8); line_(3, R.confidence, [0 0 0], 1.6);
stairs(ax(4), t, R.srcL, 'Color', CL, 'LineWidth', 1); stairs(ax(4), t, R.srcR + 0.12, 'Color', CR, 'LineWidth', 1);
yticks(ax(4), 0:2); yticklabels(ax(4), {'없음', '실측', '추정'});
line_(5, R.W, [0 0 0], 1); yline(ax(5), [3.3 4.3], ':'); yticks(ax(5), 3:5);
dot_(6, y(raw{1}, X0), [0.4 0.4 0.4]); dot_(6, y(raw{2}, X0), [0.4 0.4 0.4]);
line_(6, y(L, X0), CL, 1.3); line_(6, y(Cn, X0), CC, 1.3); line_(6, y(Rr, X0), CR, 1.3); yline(ax(6), 0, ':');
line_(7, y(Cn, X0), CC, 1); line_(7, y(P, X0), CP, 1.5); yline(ax(7), 0, ':');
line_(8, dCen, CC, 0.8); line_(8, dPath, CP, 1.5); yline(ax(8), 0, ':'); yticks(ax(8), -8:4:8);
line_(9, L(:, 2), CL, 0.8); line_(9, Rr(:, 2), CR, 0.8); line_(9, P(:, 2), CP, 1.4); yline(ax(9), [-0.07 0.07], 'r--');
ticks = 5:10:ceil(t(end));
set(ax, 'XTick', ticks);
set(ax(9), 'XTickLabel', compose('%d초', ticks));
col = @(c, s) sprintf('\\color[rgb]{%.2f %.2f %.2f}%s\\color{black}', c, s);
names = {{'구간'}, {'신뢰도 상태'}, {'신뢰도', '검정 누적', col([0.85 0.4 0.4], '빨강 프레임')}, ...
    {'T7 출처', [col(CL, '왼쪽') ' ' col(CR, '오른쪽')]}, {'차로 폭 (m)'}, ...
    {sprintf('위치 %.1f m 앞', X0), col(CL, '왼쪽 차선'), col(CC, '중앙선'), col(CR, '오른쪽 차선'), '회색 = T7'}, ...
    {sprintf('%.1f m 앞 (m)', X0), col(CC, '중앙선'), col(CP, '진행 경로')}, ...
    {'조향각 (도)', '계산값·왼쪽+', col(CP, '경로 기준'), col(CC, '중앙선 기준')}, ...
    {'방향 C1', [col(CL, '좌') ' ' col(CR, '우') ' ' col(CP, '경로')]}};
for r = 1:9
    p = ax(r).Position;
    bot = max(p(2) - 0.02, 0); hi = min(p(2) + p(4) + 0.02, 1);
    annotation(fig, 'textbox', [0, bot, 112 / (LW + PW), hi - bot], 'String', names{r}, 'EdgeColor', 'none', ...
        'FontSize', 8.5, 'VerticalAlignment', 'middle', 'HorizontalAlignment', 'left', 'Interpreter', 'tex', 'Margin', 2, 'FitBoxToText', 'off');
end
xlim_(ax, [0 SPAN]);
I = shot_(fig, LW + PW, GH); labels = I(:, 1:LW, :);
for r = 1:9, ax(r).YAxis.Visible = 'off'; end
pad = SPAN / 2 * PPS;                                                       % 앞뒤 30초 여백 (현재 시각을 가운데에)
nChunk = ceil((t(end) + 0.2) / SPAN);
strip = 255 * ones(GH, 2 * pad + nChunk * PW, 3, 'uint8');
for k = 1:nChunk
    xlim_(ax, [(k - 1) * SPAN, k * SPAN]);
    I = shot_(fig, LW + PW, GH);
    strip(:, pad + (k - 1) * PW + (1:PW), :) = I(:, LW + 1:end, :);
end
close(fig);

% ---- 아래: 전체 구간에서의 위치
fig = figure('Visible', 'off', 'Color', 'w', 'InvertHardcopy', 'off', 'PaperUnits', 'inches', ...
    'PaperPosition', [0 0 (LW + PW) / 100 OH / 100], 'Position', [0 0 LW + PW OH]);
oy = [88 54 8]; oh = [22 28 42]; onm = {'전체: 구간', '전체: 상태', '전체: 신뢰도'};
for r = 1:3
    a = axes(fig, 'Position', [LW / (LW + PW), oy(r) / OH, PW / (LW + PW), oh(r) / OH]); hold(a, 'on');
    if r == 1, blocks_(a, t, seg, SEGC, [0 1]); ylim(a, [0 1]);
    elseif r == 2, blocks_(a, t, R.state, SC, [0 1]); ylim(a, [0 1]);
    else, plot(a, t, R.confidence, 'k'); ylim(a, [0 105]); end
    xlim(a, [0 t(end)]); set(a, 'XTick', [], 'YTick', [], 'Box', 'on');
    annotation(fig, 'textbox', [0, oy(r) / OH, LW / (LW + PW), oh(r) / OH], 'String', onm{r}, 'EdgeColor', 'none', ...
        'FontSize', 8.5, 'VerticalAlignment', 'middle', 'Margin', 2, 'FitBoxToText', 'off');
end
overview = shot_(fig, LW + PW, OH); close(fig);

% ---- 변하지 않는 바탕
base = 255 * ones(H, W, 3, 'uint8');
base(TOP + (1:GH), 1:LW, :) = labels;
base(TOP + GH + (1:OH), 1:LW + PW, :) = overview;
base = text_(base, {'차선 후처리 · 신뢰도 분석 (3.5 m 판)  —  표준영상 교내 1바퀴, 2026-12-04'}, [12 4], 20, [0 0 0]);
lx = 760;
for q = 1:3
    base(10:26, lx + (0:17), :) = repmat(reshape(uint8(255 * SEGC(q, :)), 1, 1, 3), 17, 18);
    base = text_(base, {char(SEG(q))}, [lx + 22 7], 15, [0 0 0]); lx = lx + 40 + 15 * strlength(SEG(q));
end
lx = lx + 30;
for q = 1:3
    base(10:26, lx + (0:17), :) = repmat(reshape(uint8(255 * SC(q, :)), 1, 1, 3), 17, 18);
    base = text_(base, {char(STATE(q))}, [lx + 22 7], 15, [0 0 0]); lx = lx + 100;
end

% ================= 영상 쓰기
videos = {fullfile(VDIR, '표준데이터_20261204_0801_교내1바퀴_1of2_000100-003750_5fps.mp4'), ...
          fullfile(VDIR, '표준데이터_20261204_0801_교내1바퀴_2of2_003751-007400_5fps.mp4')};
vr = {VideoReader(videos{1}), VideoReader(videos{2})}; firstFrame = [100 3751];
if isfile(sigFile), delete(sigFile); end
vw = VideoWriter(out, 'MPEG-4'); vw.FrameRate = FPS; vw.Quality = 80; open(vw);
RX = LW + PW; RW = W - RX; CH = round(384 * RW / 672);
pathName = ["경로 없음" "정상" "직전 경로 유지" "직진 대체" "한쪽 차선으로"]; srcName = ["없음/가상" "실측" "추정" "기타"];
vc = {CL, CC, CR, CP};
t0 = tic; done = 0;
for j = idx
    img = base;
    % 흐르는 그래프
    c = pad + round(t(j) * PPS);
    img(TOP + (1:GH), LW + (1:PW), :) = strip(:, c - PW / 2 + (1:PW), :);
    img(TOP + (1:GH - 22), LW + PW / 2 + (0:1), :) = 0;
    % 전체 위치
    ox = LW + 1 + round(t(j) / t(end) * (PW - 3));
    img(TOP + GH + (6:OH - 4), ox + (0:2), :) = 0;
    % 카메라 + 선
    fr = R.frame(j); ip = 1 + (fr >= firstFrame(2));
    cam = read(vr{ip}, fr - firstFrame(ip) + 1);
    drawn = {L(j, :), Cn(j, :), Rr(j, :), P(j, :)};
    for i = 1:4
        pts = project_(drawn{i});
        if numel(pts) >= 4, cam = insertShape(cam, 'line', pts, 'Color', uint8(255 * vc{i}), 'LineWidth', 4 - (i == 2), 'Opacity', 1); end
    end
    img(TOP + (1:CH), RX + 1:W, :) = imresize(cam, [CH RW]);
    % 상태 큰 표시
    s = R.state(j); y0 = TOP + CH + 8;
    img(y0 + (0:57), RX + 11:W - 10, :) = repmat(reshape(uint8(255 * SC(s, :)), 1, 1, 3), 58, RW - 20);
    img = text_(img, {sprintf('%s    신뢰도 %.0f', upper(STATE(s)), R.confidence(j))}, [RX + 24 y0 + 8], 28, [1 1 1]);
    y1 = y0 + 70; lh = 27;
    lines = {
        sprintf('프레임 %d    %.1f초 / %.0f초', fr, t(j), t(end))
        sprintf('구간: %s      판정 도로: %s', SEG(seg(j)), pick_(["직선" "곡선"], (R.road_mode(j) == 1) + 1))
        sprintf('프레임 점수 %.0f      T7 차로 폭 %.2f m', R.score_raw(j), R.W(j))
        '점수를 정한 조건:'};
    w = [wrap_(string(R.condition(j)), 33); repmat(" ", 3, 1)];          % 항상 세로 3줄
    lines = [lines; cellstr(w(1:3))];
    lines = [lines; {
        ' '
        sprintf('좌우 위치 (m, 왼쪽 +)    차 바로 앞 / %.1f m 앞', X0)
        [row_('왼쪽 차선', L(j, :), X0) '    T7 ' char(srcName(min(max(R.srcL(j), 0), 3) + 1))]
        row_('중앙선', Cn(j, :), X0)
        [row_('오른쪽 차선', Rr(j, :), X0) '    T7 ' char(srcName(min(max(R.srcR(j), 0), 3) + 1))]
        [row_('진행 경로', P(j, :), X0) '    ' char(pathName(min(max(R.path_state(j), 0), 4) + 1))]
        ' '
        sprintf('조향각 (계산값, 실측 아님):  경로 %s°   중앙선 %s°', num_(dPath(j)), num_(dCen(j)))
        sprintf('Pure Pursuit, 축거 %.1f m, 주시거리 %g m, 왼쪽 +', WHEELBASE, LOOKAHEAD)}];
    posT = [repmat(RX + 14, numel(lines), 1), y1 + (0:numel(lines) - 1).' * lh];
    img = text_(img, lines, posT, 15, [0 0 0]);
    writeVideo(vw, img);
    done = done + 1;
    if mod(done, 500) == 0, fprintf('%d / %d  (%.0f초)\n', done, numel(idx), toc(t0)); end
end
close(vw);
fid = fopen(sigFile, 'w'); fwrite(fid, sig); fclose(fid);
fprintf('저장: %s  (%d프레임, %.0f초 걸림)\n', out, done, toc(t0));
end

function I = shot_(fig, w, h)
I = print(fig, '-RGBImage', '-r100');
if size(I, 1) ~= h || size(I, 2) ~= w, I = imresize(I, [h w]); end
end

function xlim_(ax, xl)
for k = 1:numel(ax), xlim(ax(k), xl); end
end

function blocks_(ax, t, val, col, yl)
% 같은 값이 이어지는 구간을 색 블록으로
sa = find([true; diff(val) ~= 0]); sb = [sa(2:end) - 1; numel(val)];
for q = 1:size(col, 1)
    m = find(val(sa) == q);
    if isempty(m), continue; end
    x = [t(sa(m)) t(sb(m)) + 0.2 t(sb(m)) + 0.2 t(sa(m))].';
    patch(ax, x, repmat(yl([1 1 2 2]).', 1, numel(m)), col(q, :), 'EdgeColor', 'none');
end
end

function img = text_(img, str, pos, sz, color)
img = insertText(img, pos, str, 'Font', 'Malgun Gothic', 'FontSize', sz, 'TextColor', uint8(255 * color), 'BoxOpacity', 0);
end

function s = row_(name, c, x)
if any(isnan(c)), s = sprintf('%s:  없음', name); return; end
s = sprintf('%s:  %.2f / %.2f', name, c(1), c(1) + x * c(2) + x ^ 2 * c(3) + x ^ 3 * c(4));
end

function s = num_(v)
if isnan(v), s = '-'; else, s = sprintf('%.1f', v); end
end

function s = pick_(a, i), s = a(i); end

function out = wrap_(s, n)
c = char(s); out = strings(0, 1);
while numel(c) > n
    k = find(c(1:n) == ' ', 1, 'last'); if isempty(k), k = n; end
    out(end + 1, 1) = "  " + strtrim(c(1:k)); c = c(k + 1:end); %#ok<AGROW>
end
out(end + 1, 1) = "  " + strtrim(c);
end

function pts = project_(p)
% 지면 3차식 → 카메라 화면 [u1 v1 u2 v2 ...] (높이 1.1 m · 피치 0.6도, view_segments 와 같은 값)
pts = [];
if any(isnan(p)), return; end
X = (2.35:0.1:7)'; Y = p(1) + p(2) * X + p(3) * X .^ 2 + p(4) * X .^ 3;
pit = 0.6 * pi / 180; z = X * cos(pit) + 1.1 * sin(pit);
u = 331.5627 + 516.9537 * (-Y ./ z) + 1; v = 191.5408 + 516.8018 * ((-X * sin(pit) + 1.1 * cos(pit)) ./ z) + 1;
in = u >= 1 & u <= 672 & v >= 1 & v <= 384;
pts = reshape([u(in) v(in)].', 1, []);
end

function [a, b] = runs_(mask)
d = diff([false; mask(:); false]); a = find(d == 1); b = find(d == -1) - 1;
end

function h = md5_(file)
md = java.security.MessageDigest.getInstance('MD5');
fid = fopen(file, 'r'); d = fread(fid, inf, '*uint8'); fclose(fid);
md.update(typecast(d, 'int8')); h = sprintf('%02x', typecast(md.digest(), 'uint8'));
end
