function make_realtest_video_lr(outDir, varargin)
% MAKE_REALTEST_VIDEO_LR  실전 시험 영상 + 좌·우 차선: make_realtest_video 화면에 후처리 최종 왼쪽·오른쪽 차선(/lane/post left·right)과 차선 상태를 더함.
%   좌·우 차선 (post.csv left0~3 · right0~3, status_l · status_r):
%     실측 H = 실선,  유지 L · 가상 V_H · V_L = 점선 (2026-11-27 사용자 요청으로 L 도 점선),  X(없음) = 안 그림.   왼쪽 = 파랑, 오른쪽 = 주황.  C차선(CAN 0x320) = 초록 (기존과 같음)
%   화면: 왼쪽 = RGB 위에 좌·우 차선 + C차선 + 주시점, 위 글자(프레임·CAN 값), 오른쪽 위 = 종합 status · 왼쪽/오른쪽 차선 상태·점수
%         오른쪽 위 그림 = 위에서 본 그림 (좌·우 차선 · C차선 · 주시점 · Pure Pursuit 원호) · 오른쪽 아래 = 조향각 게이지 (왼쪽 +)
%         아래 = 조향각 시간축 + 좌·우 차선 상태 띠 (검은 선 = 지금)
%   출력: <outDir>/영상/실전_RGB_좌우차선_C차선_조향ref.avi (Motion JPEG, 기본 5 fps = 실시간)
% 사용: make_realtest_video_lr('ros2_ws/out/realtest_full_20261127')
%       make_realtest_video_lr(dir, 'Preview', [3028 4301], 'PreviewDir', '/tmp/x')   -> 그 프레임만 PNG 로 저장 (영상 안 만듦)
%       make_realtest_video_lr(dir, 'PostFile', 'post_newrule.csv', 'SimCAN', true, 'TimeRange', [60 90], 'OutName', 'x.avi', 'Note', '...')
%         -> 다시 계산한 후처리(recompute_realtest_post)로 0x320 값을 can_0x320_pack 으로 계산해 그림 (실제 CAN 기록 대신), 영상 60~90 s 구간만
%   옵션: PostFile (기본 post.csv) · SimCAN (false = candump 실제 기록, true = PostFile 로 계산한 기대 바이트) · TimeRange [시작 끝) 초 · OutName · Note (화면 아래 빨간 글자)
    ip = inputParser; ip.addParameter('Wheelbase', 1.0); ip.addParameter('Lookahead', 5.0); ip.addParameter('FPS', 5); ip.addParameter('RGBDir', fullfile(getenv('HOME'), 'Desktop', 'ayolom_matlab', 'RGB'));
    ip.addParameter('MaxFrames', inf); ip.addParameter('Preview', []); ip.addParameter('PreviewDir', '');
    ip.addParameter('PostFile', 'post.csv'); ip.addParameter('SimCAN', false); ip.addParameter('TimeRange', []); ip.addParameter('OutName', '실전_RGB_좌우차선_C차선_조향ref.avi'); ip.addParameter('Note', '');
    ip.parse(varargin{:}); o = ip.Results;
    here = fileparts(mfilename('fullpath')); if ~isfolder(outDir), outDir = fullfile(here, outDir); end
    P = readtable(fullfile(outDir, o.PostFile)); P = P(P.valid == 1, :);
    if o.SimCAN, PF = sim_can_0x320(P, o.Wheelbase, o.Lookahead); else, [~, PF] = realtest_can_frames(outDir, o.Wheelbase, o.Lookahead); end
    lat = nan(height(PF), 1); if isfile(fullfile(outDir, 'chip.csv')), Cc = readtable(fullfile(outDir, 'chip.csv')); [~, ia, ib] = intersect(PF.frame, Cc.frame(Cc.dropped == 0)); l = Cc.latency_ms(Cc.dropped == 0); lat(ia) = l(ib); end
    n = min(height(PF), o.MaxFrames); fr = PF.frame; tt = (fr - fr(1)) * 0.2;
    [~, jpAll] = ismember(fr, P.frame);                                                % 영상 프레임 → post.csv 행 (0 = 없음)
    holdK = hold_count_(P);                                                            % Bad 복귀 대기 k (1·2 = 이번 판정은 Good·Normal 이지만 Bad 유지 중, 0 = 아님)
    sL = nan(numel(fr), 1); sR = sL; sL(jpAll > 0) = P.status_l(jpAll(jpAll > 0)); sR(jpAll > 0) = P.status_r(jpAll(jpAll > 0));
    cam = struct('fx', 516.9537, 'fy', 516.8018, 'cx', 331.5627, 'cy', 191.5408, 'H', 0.98, 'pitchDeg', 2.4); pp = deg2rad(cam.pitchDeg);
    proj = @(X, Y) deal(cam.cx + cam.fx * (-Y ./ (X * cos(pp) + cam.H * sin(pp))), cam.cy + cam.fy * ((-X * sin(pp) + cam.H * cos(pp)) ./ (X * cos(pp) + cam.H * sin(pp))));
    ev = @(c, x) c(1) + c(2) * x + c(3) * x .^ 2 + c(4) * x .^ 3; Xs = (2.5:0.1:7)'; Xb = (0:0.1:7)'; x = o.Lookahead; stn = {'Good', 'Normal', 'Bad'};
    cG = [0.10 0.85 0.25]; cY = [1 0.85 0]; cS = [0.20 0.65 0.30; 0.98 0.72 0.10; 0.85 0.15 0.15];
    cL = [0.15 0.55 1.00]; cR = [1.00 0.50 0.05]; cX = [0.45 0.45 0.45];                % 왼쪽 파랑 · 오른쪽 주황 · 없음 회색
    lsn = {'X', 'H', 'L', 'V_H', 'V_L'}; lsd = {'없음', '실측 · 실선', '유지 · 점선', '가상 · 점선', '가상 · 점선'};   % 상태 코드 0~4
    cBand = [0.80 0.80 0.80; 0.10 0.55 0.20; 0.55 0.85 0.45; 0.50 0.25 0.80; 0.78 0.62 0.95];   % 띠 색: X 회색 · H 진녹 · L 연녹 · V_H 보라 · V_L 연보라
    f = figure('Visible', 'off', 'Color', 'w', 'Units', 'pixels', 'Position', [0 0 1280 720]);
    axI = axes(f, 'Position', [0.01 0.27 0.64 0.71]); hImg = image(axI, zeros(384, 672, 3, 'uint8')); axis(axI, 'image', 'off'); hold(axI, 'on'); xlim(axI, [0.5 672.5]); ylim(axI, [0.5 384.5]); axI.Clipping = 'on';
    hL = plot(axI, NaN, NaN, '-', 'Color', cL, 'LineWidth', 3.5); hR = plot(axI, NaN, NaN, '-', 'Color', cR, 'LineWidth', 3.5);
    hC = plot(axI, NaN, NaN, '-', 'Color', cG, 'LineWidth', 4); hLa = plot(axI, NaN, NaN, 'o', 'MarkerSize', 14, 'LineWidth', 3, 'Color', cY);
    hTop = text(axI, 8, 12, '', 'Color', 'w', 'FontSize', 12, 'FontWeight', 'bold', 'BackgroundColor', [0 0 0 0.6], 'VerticalAlignment', 'top', 'Interpreter', 'none');
    hSt = text(axI, 664, 12, '', 'Color', 'w', 'FontSize', 15, 'FontWeight', 'bold', 'HorizontalAlignment', 'right', 'VerticalAlignment', 'top', 'Margin', 5, 'Interpreter', 'none');
    hSL = text(axI, 664, 48, '', 'Color', 'w', 'FontSize', 13, 'FontWeight', 'bold', 'HorizontalAlignment', 'right', 'VerticalAlignment', 'top', 'Margin', 4, 'Interpreter', 'none');
    hSR = text(axI, 664, 76, '', 'Color', 'w', 'FontSize', 13, 'FontWeight', 'bold', 'HorizontalAlignment', 'right', 'VerticalAlignment', 'top', 'Margin', 4, 'Interpreter', 'none');
    if ~isempty(o.Note), text(axI, 8, 378, o.Note, 'Color', 'w', 'FontSize', 11, 'FontWeight', 'bold', 'BackgroundColor', [0.75 0.1 0.1], 'VerticalAlignment', 'bottom', 'Margin', 3, 'Interpreter', 'none'); end
    axB = axes(f, 'Position', [0.70 0.47 0.28 0.50], 'XDir', 'reverse'); hold(axB, 'on'); grid(axB, 'on'); box(axB, 'on'); xlim(axB, [-3 3]); ylim(axB, [0 7.6]);
    xlabel(axB, 'Y (m, 왼쪽 +)'); ylabel(axB, 'X 전방 (m)'); title(axB, '좌·우 차선 · C차선 · 주시점 · Pure Pursuit 원호');
    hBLl = plot(axB, NaN, NaN, '-', 'Color', cL, 'LineWidth', 2.5); hBRr = plot(axB, NaN, NaN, '-', 'Color', cR, 'LineWidth', 2.5);
    hBC = plot(axB, NaN, NaN, '-', 'Color', cG, 'LineWidth', 3); hBA = plot(axB, NaN, NaN, '--', 'Color', [0.9 0.2 0.2], 'LineWidth', 1.6); hBL = plot(axB, NaN, NaN, 'o', 'MarkerSize', 9, 'LineWidth', 2.5, 'Color', [0.85 0.6 0]);
    plot(axB, [-0.5 0.5 0.5 -0.5 -0.5], [0 0 0.8 0.8 0], '-', 'Color', [0.4 0.4 0.4]);
    axG = axes(f, 'Position', [0.70 0.27 0.28 0.15]); hold(axG, 'on'); axis(axG, 'equal', 'off'); th = linspace(-pi / 2, pi / 2, 100); plot(axG, sin(th), cos(th), '-', 'Color', [0.6 0.6 0.6], 'LineWidth', 2);
    for a = -30:10:30, s = -sind(a * 3); c = cosd(a * 3); plot(axG, [0.88 1] * s, [0.88 1] * c, '-', 'Color', [0.5 0.5 0.5]); text(axG, 1.15 * s, 1.12 * c, sprintf('%d', a), 'HorizontalAlignment', 'center', 'FontSize', 8); end
    hNeedle = plot(axG, [0 0], [0 0.95], '-', 'Color', [0.85 0.1 0.1], 'LineWidth', 4); hGT = text(axG, 0, -0.25, '', 'HorizontalAlignment', 'center', 'FontSize', 14, 'FontWeight', 'bold'); xlim(axG, [-1.3 1.3]); ylim(axG, [-0.45 1.3]);
    axT = axes(f, 'Position', [0.05 0.135 0.92 0.105]); hold(axT, 'on'); grid(axT, 'on'); box(axT, 'on');
    plot(axT, tt, PF.delta_deg, '-', 'Color', [0.85 0.1 0.1], 'LineWidth', 1); yl = max(5, ceil(max(abs(PF.delta_deg), [], 'omitnan'))); ylim(axT, [-yl yl]); xlim(axT, [tt(1) tt(end)]); axT.XTickLabel = [];
    ylabel(axT, 'δ (°)'); hCur = xline(axT, tt(1), 'k-', 'LineWidth', 1.5);
    title(axT, sprintf('조향 ref (Pure Pursuit, 축거 %.2f m · 주시 %.1f m, 왼쪽 +) — 빈 곳 = Request 0 (명령 없음)', o.Wheelbase, x), 'FontWeight', 'normal');
    axS = axes(f, 'Position', [0.05 0.06 0.92 0.06]); band = ones(2, numel(fr), 3);
    for r = 1:2, s = sL; if r == 2, s = sR; end, for k = 0:4, m = s == k; for q = 1:3, band(r, m, q) = cBand(k + 1, q); end, end, end
    image(axS, 'XData', [tt(1) tt(end)], 'YData', [1 2], 'CData', band); hold(axS, 'on'); xlim(axS, [tt(1) tt(end)]); ylim(axS, [0.5 2.5]); axS.YDir = 'reverse';
    axS.YTick = [1 2]; axS.YTickLabel = {'왼쪽', '오른쪽'}; box(axS, 'on'); hCurS = xline(axS, tt(1), 'k-', 'LineWidth', 1.5);
    lg = '시간 (초)          좌·우 차선 상태:'; for k = [2 3 4 5 1], lg = sprintf('%s   \\color[rgb]{%.2f,%.2f,%.2f}■\\color{black} %s', lg, cBand(k, :), strrep(lsn{k}, '_', '\_')); end
    xlabel(axS, [lg '   (H 실측 = 실선,  L 유지 · V\_H · V\_L 가상 = 점선)'], 'Interpreter', 'tex');
    if isempty(o.Preview)
        vd = fullfile(outDir, '영상'); if ~isfolder(vd), mkdir(vd); end
        vf = fullfile(vd, o.OutName); vw = VideoWriter(vf, 'Motion JPEG AVI'); vw.FrameRate = o.FPS; vw.Quality = 85; open(vw); cl = onCleanup(@() close(vw));
        idx = 1:n; if ~isempty(o.TimeRange), idx = find(tt(1:n) >= o.TimeRange(1) & tt(1:n) < o.TimeRange(2))'; end
    else
        idx = arrayfun(@(q) find(fr == q, 1), o.Preview); if ~isfolder(o.PreviewDir), mkdir(o.PreviewDir); end
    end
    t0 = tic;
    for ii = 1:numel(idx)
        i = idx(ii);
        p = fullfile(o.RGBDir, sprintf('%06d.png', fr(i))); if isfile(p), hImg.CData = imread(p); end
        c = PF.c(i, :); rq = PF.req(i); d = PF.delta_deg(i); jp = jpAll(i); if jp == 0, jp = []; end
        % 좌·우 차선 (H 실선 · L·V_H·V_L 점선 · X 안 그림)
        for side = 1:2
            if side == 1, hI = hL; hB = hBLl; hT = hSL; col = cL; nm = '왼쪽'; else, hI = hR; hB = hBRr; hT = hSR; col = cR; nm = '오른쪽'; end
            st = NaN; cc = nan(1, 4); sc = NaN;
            if ~isempty(jp)
                if side == 1, st = P.status_l(jp); cc = [P.left0(jp) P.left1(jp) P.left2(jp) P.left3(jp)]; sc = P.score_l(jp);
                else, st = P.status_r(jp); cc = [P.right0(jp) P.right1(jp) P.right2(jp) P.right3(jp)]; sc = P.score_r(jp); end
            end
            if isfinite(st) && st >= 1 && all(isfinite(cc))
                yv = ev(cc, Xs); [u, v] = proj(Xs, yv); hI.XData = u; hI.YData = v; hB.XData = ev(cc, Xb); hB.YData = Xb;
                if st == 1, ls = '-'; else, ls = '--'; end, hI.LineStyle = ls; hB.LineStyle = ls;
            else, hI.XData = NaN; hI.YData = NaN; hB.XData = NaN; hB.YData = NaN; end
            if isfinite(st) && st >= 0 && st <= 4
                if st == 0, hT.String = sprintf('%s  X  없음', nm); hT.BackgroundColor = cX;
                else, hT.String = sprintf('%s  %s  %s · 점수 %g', nm, lsn{st + 1}, lsd{st + 1}, sc); hT.BackgroundColor = col; end
            else, hT.String = ''; hT.BackgroundColor = 'none'; end
        end
        % C차선 · 주시점 · 조향 (기존 make_realtest_video 와 같음)
        if all(isfinite(c))
            y = ev(c, Xs); [u, v] = proj(Xs, y); hC.XData = u; hC.YData = v; yb = ev(c, Xb); hBC.XData = yb; hBC.YData = Xb;
            ya = ev(c, x); [u, v] = proj(x, ya); hLa.XData = u; hLa.YData = v; hBL.XData = ya; hBL.YData = x;
        else, hC.XData = NaN; hC.YData = NaN; hBC.XData = NaN; hBC.YData = NaN; hLa.XData = NaN; hLa.YData = NaN; hBL.XData = NaN; hBL.YData = NaN; ya = NaN; end
        if rq == 2, hC.LineStyle = '-'; hC.Color = cG; hBC.Color = cG; else, hC.LineStyle = ':'; hC.Color = [0.7 0.7 0.7]; hBC.Color = [0.7 0.7 0.7]; end
        if isfinite(d) && isfinite(ya) && abs(ya) > 1e-6                              % Pure Pursuit 원호: 원점에서 X 축에 접하고 목표점을 지나는 원 (반지름 (x²+y²)/(2y))
            r = (x ^ 2 + ya ^ 2) / (2 * ya); ph = linspace(0, 2 * atan2(ya, x), 50); hBA.XData = r * (1 - cos(ph)); hBA.YData = r * sin(ph);   % 호의 중심각 = 2·atan(y/x)
        elseif isfinite(d), hBA.XData = [0 0]; hBA.YData = [0 x]; else, hBA.XData = NaN; hBA.YData = NaN; end
        if isfinite(d), hNeedle.XData = [0 -0.95 * sind(d * 3)]; hNeedle.YData = [0 0.95 * cosd(d * 3)]; hNeedle.Color = [0.85 0.1 0.1]; hGT.String = sprintf('δ = %+.2f°  (%s)', d, pick_(d >= 0, '왼쪽', '오른쪽'));
        else, hNeedle.XData = [0 0]; hNeedle.YData = [0 0.95]; hNeedle.Color = [0.7 0.7 0.7]; hGT.String = '명령 없음 (Request 0)'; end
        src = '-'; if ~isempty(jp), if all(isfinite([P.path0(jp) P.path1(jp) P.path2(jp) P.path3(jp)])), src = '진행 경로'; elseif rq == 2, src = '중앙선'; else, src = '없음 (0)'; end, end
        stc = NaN; if ~isempty(jp), stc = P.status(jp); end
        hTop.String = sprintf('프레임 %d  (%.1f s)   칩→CAN 지연 %s\nCAN 0x320: Request %d · Confidence %d%% · C차선 = %s\nC0 %+.3f  C1 %+.4f  C2 %+.5f  C3 %+.6f', fr(i), tt(i), ms_(lat(i)), rq, PF.conf(i), src, c(1), c(2), c(3), c(4));
        if stc >= 1 && stc <= 3, hSt.String = sprintf('status  %s', stn{stc}); hSt.BackgroundColor = cS(stc, :); else, hSt.String = ''; end
        if ~isempty(jp) && holdK(jp) > 0, hSt.String = sprintf('status  Bad  (복귀 대기 %d/3)', holdK(jp)); end
        hCur.Value = tt(i); hCurS.Value = tt(i);
        im = print(f, '-RGBImage', '-r0');
        if isempty(o.Preview), writeVideo(vw, im); else, imwrite(im, fullfile(o.PreviewDir, sprintf('%d.png', fr(i)))); end
        if mod(ii, 500) == 0, fprintf('  %d/%d (%.0f s)\n', ii, numel(idx), toc(t0)); end
    end
    if isempty(o.Preview), clear cl; fprintf('영상 저장: %s (%d프레임 = 프레임 %d~%d, %g fps, %.0f s 영상)\n', vf, numel(idx), fr(idx(1)), fr(idx(end)), o.FPS, numel(idx) / o.FPS);
    else, fprintf('미리보기 %d장: %s\n', numel(idx), o.PreviewDir); end
    close(f);
end

function k = hold_count_(P)
% 각 행(후처리를 부른 순서)의 'Bad 복귀 대기' 횟수: status_l·status_r 로 이번 프레임 판정(raw)을 다시 내고, 출력이 Bad 인데 raw 가 Good·Normal 이면 연속 횟수 (lane_post_entry 규칙과 같음)
    n = height(P); k = zeros(n, 1); nx = 0; run = 0;
    for i = 1:n
        sl = P.status_l(i); sr = P.status_r(i); if sl == 0 && sr == 0, nx = nx + 1; else, nx = 0; end
        if sl == 2 && sr == 2, raw = 3; elseif any(sl == [1 2]) && any(sr == [1 2]), raw = 1; elseif any(sl == [3 4]) || any(sr == [3 4]), raw = 2; elseif nx >= 3, raw = 3; else, raw = 2; end
        if P.status(i) == 3 && raw ~= 3, run = run + 1; k(i) = run; else, run = 0; end
    end
end

function s = pick_(c, a, b), if c, s = a; else, s = b; end, end
function s = ms_(v), if isnan(v), s = '-'; else, s = sprintf('%.0f ms (칩)', v); end, end
