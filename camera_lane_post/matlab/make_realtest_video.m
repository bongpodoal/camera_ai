function make_realtest_video(outDir, varargin)
% MAKE_REALTEST_VIDEO  실전 시험 최종 영상: RGB + C차선(CAN 0x320 으로 실제 나간 C0~C3) + 조향 ref(Pure Pursuit, canpc 와 같은 계산).
%   입력: run_realtest.sh 결과 폴더 (candump.log · can_tx.csv · post.csv · chip.csv) + 원본 RGB (~/Desktop/ayolom_matlab/RGB/<프레임>.png)
%   각 영상 프레임 = 그 프레임의 후처리 값으로 처음 나간 0x320 프레임을 풀어 그림 (realtest_can_frames).
%   화면: 왼쪽 = RGB 위에 C차선 (Request 2 = 초록 굵은 선 · 0 = 회색 점선), 주시점(노랑 ○, X = 주시거리), 위쪽 글자(프레임·Request·Confidence·status·지연)
%         오른쪽 위 = 위에서 본 그림 (C차선 · 주시점 · Pure Pursuit 원호) · 오른쪽 아래 = 조향각 게이지 (왼쪽 +) · 아래 = 조향각 시간축 (빨간 선 = 지금)
%   출력: <outDir>/영상/실전_RGB_C차선_조향ref.avi (Motion JPEG, 기본 5 fps = 실시간)
% 사용: make_realtest_video('ros2_ws/out/realtest_300')      make_realtest_video(dir, 'Wheelbase', 1.04, 'FPS', 5)
    ip = inputParser; ip.addParameter('Wheelbase', 1.0); ip.addParameter('Lookahead', 5.0); ip.addParameter('FPS', 5); ip.addParameter('RGBDir', fullfile(getenv('HOME'), 'Desktop', 'ayolom_matlab', 'RGB'));
    ip.addParameter('MaxFrames', inf); ip.parse(varargin{:}); o = ip.Results;
    here = fileparts(mfilename('fullpath')); if ~isfolder(outDir), outDir = fullfile(here, outDir); end
    [~, PF] = realtest_can_frames(outDir, o.Wheelbase, o.Lookahead);
    P = readtable(fullfile(outDir, 'post.csv')); P = P(P.valid == 1, :);
    lat = nan(height(PF), 1); if isfile(fullfile(outDir, 'chip.csv')), Cc = readtable(fullfile(outDir, 'chip.csv')); [~, ia, ib] = intersect(PF.frame, Cc.frame(Cc.dropped == 0)); l = Cc.latency_ms(Cc.dropped == 0); lat(ia) = l(ib); end
    n = min(height(PF), o.MaxFrames); fr = PF.frame; tt = (fr - fr(1)) * 0.2;
    cam = struct('fx', 516.9537, 'fy', 516.8018, 'cx', 331.5627, 'cy', 191.5408, 'H', 0.98, 'pitchDeg', 2.4); pp = deg2rad(cam.pitchDeg);
    proj = @(X, Y) deal(cam.cx + cam.fx * (-Y ./ (X * cos(pp) + cam.H * sin(pp))), cam.cy + cam.fy * ((-X * sin(pp) + cam.H * cos(pp)) ./ (X * cos(pp) + cam.H * sin(pp))));
    ev = @(c, x) c(1) + c(2) * x + c(3) * x .^ 2 + c(4) * x .^ 3; Xs = (2.5:0.1:7)'; Xb = (0:0.1:7)'; x = o.Lookahead; stn = {'Good', 'Normal', 'Bad'};
    cG = [0.10 0.85 0.25]; cY = [1 0.85 0]; cS = [0.20 0.65 0.30; 0.98 0.72 0.10; 0.85 0.15 0.15];
    f = figure('Visible', 'off', 'Color', 'w', 'Units', 'pixels', 'Position', [0 0 1280 720]);
    axI = axes(f, 'Position', [0.01 0.27 0.64 0.71]); hImg = image(axI, zeros(384, 672, 3, 'uint8')); axis(axI, 'image', 'off'); hold(axI, 'on'); xlim(axI, [0.5 672.5]); ylim(axI, [0.5 384.5]); axI.Clipping = 'on';
    hC = plot(axI, NaN, NaN, '-', 'Color', cG, 'LineWidth', 4); hLa = plot(axI, NaN, NaN, 'o', 'MarkerSize', 14, 'LineWidth', 3, 'Color', cY);
    hTop = text(axI, 8, 12, '', 'Color', 'w', 'FontSize', 12, 'FontWeight', 'bold', 'BackgroundColor', [0 0 0 0.6], 'VerticalAlignment', 'top', 'Interpreter', 'none');
    hSt = text(axI, 664, 12, '', 'Color', 'w', 'FontSize', 15, 'FontWeight', 'bold', 'HorizontalAlignment', 'right', 'VerticalAlignment', 'top', 'Margin', 5, 'Interpreter', 'none');
    axB = axes(f, 'Position', [0.70 0.47 0.28 0.50], 'XDir', 'reverse'); hold(axB, 'on'); grid(axB, 'on'); box(axB, 'on'); xlim(axB, [-3 3]); ylim(axB, [0 7.6]);
    xlabel(axB, 'Y (m, 왼쪽 +)'); ylabel(axB, 'X 전방 (m)'); title(axB, 'C차선 · 주시점 · Pure Pursuit 원호');
    hBC = plot(axB, NaN, NaN, '-', 'Color', cG, 'LineWidth', 3); hBA = plot(axB, NaN, NaN, '--', 'Color', [0.9 0.2 0.2], 'LineWidth', 1.6); hBL = plot(axB, NaN, NaN, 'o', 'MarkerSize', 9, 'LineWidth', 2.5, 'Color', [0.85 0.6 0]);
    plot(axB, [-0.5 0.5 0.5 -0.5 -0.5], [0 0 0.8 0.8 0], '-', 'Color', [0.4 0.4 0.4]);
    axG = axes(f, 'Position', [0.70 0.27 0.28 0.15]); hold(axG, 'on'); axis(axG, 'equal', 'off'); th = linspace(-pi / 2, pi / 2, 100); plot(axG, sin(th), cos(th), '-', 'Color', [0.6 0.6 0.6], 'LineWidth', 2);
    for a = -30:10:30, s = -sind(a * 3); c = cosd(a * 3); plot(axG, [0.88 1] * s, [0.88 1] * c, '-', 'Color', [0.5 0.5 0.5]); text(axG, 1.15 * s, 1.12 * c, sprintf('%d', a), 'HorizontalAlignment', 'center', 'FontSize', 8); end
    hNeedle = plot(axG, [0 0], [0 0.95], '-', 'Color', [0.85 0.1 0.1], 'LineWidth', 4); hGT = text(axG, 0, -0.25, '', 'HorizontalAlignment', 'center', 'FontSize', 14, 'FontWeight', 'bold'); xlim(axG, [-1.3 1.3]); ylim(axG, [-0.45 1.3]);
    axT = axes(f, 'Position', [0.05 0.06 0.92 0.16]); hold(axT, 'on'); grid(axT, 'on'); box(axT, 'on');
    plot(axT, tt, PF.delta_deg, '-', 'Color', [0.85 0.1 0.1], 'LineWidth', 1); yl = max(5, ceil(max(abs(PF.delta_deg), [], 'omitnan'))); ylim(axT, [-yl yl]); xlim(axT, [tt(1) tt(end)]);
    ylabel(axT, '조향 ref δ (°)'); xlabel(axT, '시간 (초)'); hCur = xline(axT, tt(1), 'k-', 'LineWidth', 1.5);
    title(axT, sprintf('조향 ref (Pure Pursuit, 축거 %.2f m · 주시 %.1f m, 왼쪽 +) — 빈 곳 = Request 0 (명령 없음)', o.Wheelbase, x), 'FontWeight', 'normal');
    vd = fullfile(outDir, '영상'); if ~isfolder(vd), mkdir(vd); end
    vf = fullfile(vd, '실전_RGB_C차선_조향ref.avi'); vw = VideoWriter(vf, 'Motion JPEG AVI'); vw.FrameRate = o.FPS; vw.Quality = 85; open(vw); cl = onCleanup(@() close(vw));
    t0 = tic;
    for i = 1:n
        p = fullfile(o.RGBDir, sprintf('%06d.png', fr(i))); if isfile(p), hImg.CData = imread(p); end
        c = PF.c(i, :); rq = PF.req(i); d = PF.delta_deg(i); jp = find(P.frame == fr(i), 1);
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
        hCur.Value = tt(i);
        im = print(f, '-RGBImage', '-r0'); writeVideo(vw, im);
        if mod(i, 500) == 0, fprintf('  %d/%d (%.0f s)\n', i, n, toc(t0)); end
    end
    clear cl; close(f); fprintf('영상 저장: %s (%d프레임, %g fps, %.0f s 영상)\n', vf, n, o.FPS, n / o.FPS);
end

function s = pick_(c, a, b), if c, s = a; else, s = b; end, end
function s = ms_(v), if isnan(v), s = '-'; else, s = sprintf('%.0f ms (칩)', v); end, end
