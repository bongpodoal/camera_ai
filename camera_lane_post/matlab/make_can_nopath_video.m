function make_can_nopath_video(varargin)
% MAKE_CAN_NOPATH_VIDEO  'Request Status 2 인데 경로가 없어 C0~C3 = 0' 인 프레임(표준 데이터 67프레임, 12구간)을 영상으로 만든다.
%   데이터 = ROS2 노드 출력 (ros2_ws/out/post_full_status_20261126/post.csv · inputs.csv = 4506프레임 MIL 재생 결과, m파일과 비트 단위 같음)
%   CAN 0x320 값 (2026-11-27 정한 규칙):
%     Request Status = status 가 Good·Normal 이고 center_score > 0 이면 2, 그 밖 0       Confidence = center_score × 10
%     C0~C3 = 진행 경로 path (경로가 없으면 0)                                           제어 헤더 = Request 2 이면 0xD9
%   화면: 왼쪽 = 원본 사진 위 T7 차선(보라 점선) · 후처리 왼쪽(파랑) · 오른쪽(주황) · 중앙선(흰색) · 진행 경로(초록 굵은 선, 있을 때만)
%         오른쪽 = 위에서 본 그림 (전방 7 m)      아래 = 프레임 정보 · CAN 값 · 구간 안 프레임 띠 (초록 = Req 2 + 경로, 빨강 = Req 2 + 경로 없음, 회색 = Req 0)
%         빨간 테두리 = 해당 67프레임
%   각 구간 앞 'Before' 프레임(기본 10 = 2초) · 뒤 'After' 프레임(기본 5 = 1초) 포함.  재생 속도 'FPS' (기본 2.5 = 실제의 1/2)
% 사용: make_can_nopath_video          -> 영상/CAN_경로없음_67프레임_12구간.avi  (보기: MATLAB implay 또는 동영상 플레이어)
    ip = inputParser; ip.addParameter('Before', 10); ip.addParameter('After', 5); ip.addParameter('FPS', 2.5); ip.parse(varargin{:}); o = ip.Results;
    here = fileparts(mfilename('fullpath')); od = fullfile(here, 'ros2_ws', 'out', 'post_full_status_20261126');
    T = readtable(fullfile(od, 'post.csv')); I = readtable(fullfile(od, 'inputs.csv')); n = height(T); fr = T.frame;
    lb = readtable(fullfile(here, '..', '8_T7후처리완료_MinRun1_20261126', '구간분류_새T7', '구간분류', 'frame_labels.csv'), 'TextType', 'string');
    [~, ia, ib] = intersect(fr, lb.frame); typ = strings(n, 1); typ(ia) = lb.type(ib);
    tl = [I.tl0 I.tl1 I.tl2 I.tl3]; tr = [I.tr0 I.tr1 I.tr2 I.tr3]; srcL = I.srcL; srcR = I.srcR;
    Lf = [T.left0 T.left1 T.left2 T.left3]; Rt = [T.right0 T.right1 T.right2 T.right3]; Ce = [T.center0 T.center1 T.center2 T.center3]; Pa = [T.path0 T.path1 T.path2 T.path3];
    % ---- CAN 값
    req = 2 * ((T.status == 1 | T.status == 2) & T.center_score > 0); conf = T.center_score * 10; conf(isnan(conf)) = 0;
    noPath = any(isnan(Pa), 2); can = Pa; can(noPath, :) = 0; tgt = req == 2 & noPath;
    d = diff([0; tgt; 0]); s0 = find(d == 1); e0 = find(d == -1) - 1; nr = numel(s0);
    fprintf('대상 %d프레임, 구간 %d개\n', nnz(tgt), nr);
    % ---- 화면
    cam = struct('fx', 516.9537, 'fy', 516.8018, 'cx', 331.5627, 'cy', 191.5408, 'H', 0.98, 'pitchDeg', 2.4); pp = deg2rad(cam.pitchDeg);
    proj = @(X, Y) deal(cam.cx + cam.fx * (-Y ./ (X * cos(pp) + cam.H * sin(pp))), cam.cy + cam.fy * ((-X * sin(pp) + cam.H * cos(pp)) ./ (X * cos(pp) + cam.H * sin(pp))));
    ev = @(c, x) c(1) + c(2) * x + c(3) * x .^ 2 + c(4) * x .^ 3; Xs = (2.5:0.1:7)';
    cT = [0.75 0.30 0.95]; cL = [0.15 0.55 1.00]; cR = [1.00 0.45 0.15]; cP = [0.10 0.85 0.25]; sn = {'X', 'H', 'L', 'V_H', 'V_L'}; stn = {'Good', 'Normal', 'Bad'};
    psn = {'없음', '유효', '유지', '직진 보정', 'H 확정'};
    f = figure('Visible', 'off', 'Color', 'w', 'Units', 'pixels', 'Position', [0 0 1280 720]);
    axI = axes(f, 'Position', [0.01 0.30 0.62 0.69]); hImg = image(axI, zeros(384, 672, 3, 'uint8')); axis(axI, 'image', 'off'); hold(axI, 'on'); xlim(axI, [0.5 672.5]); ylim(axI, [0.5 384.5]); axI.Clipping = 'on';
    hIT = [plot(axI, NaN, NaN, '--', 'Color', cT, 'LineWidth', 1.6), plot(axI, NaN, NaN, '--', 'Color', cT, 'LineWidth', 1.6)];
    hIP = [plot(axI, NaN, NaN, '-', 'Color', cL, 'LineWidth', 2.4), plot(axI, NaN, NaN, '-', 'Color', cR, 'LineWidth', 2.4), plot(axI, NaN, NaN, '-', 'Color', 'w', 'LineWidth', 1.8), plot(axI, NaN, NaN, '-', 'Color', cP, 'LineWidth', 4)];
    hBox = rectangle(axI, 'Position', [2 2 669 381], 'EdgeColor', 'r', 'LineWidth', 6, 'Visible', 'off');
    hTop = text(axI, 8, 12, '', 'Color', 'w', 'FontSize', 13, 'FontWeight', 'bold', 'BackgroundColor', [0 0 0 0.6], 'VerticalAlignment', 'top', 'Interpreter', 'none');
    axB = axes(f, 'Position', [0.68 0.36 0.30 0.60], 'XDir', 'reverse'); hold(axB, 'on'); grid(axB, 'on'); box(axB, 'on'); xlim(axB, [-4 4]); ylim(axB, [0 7.6]); xlabel(axB, 'Y (m, 왼쪽 +)'); ylabel(axB, 'X 전방 (m)'); title(axB, '위에서 본 그림 (전방 7 m)');
    hBT = [plot(axB, NaN, NaN, '--', 'Color', cT, 'LineWidth', 1.4, 'DisplayName', 'T7'), plot(axB, NaN, NaN, '--', 'Color', cT, 'LineWidth', 1.4, 'HandleVisibility', 'off')];
    hBP = [plot(axB, NaN, NaN, '-', 'Color', cL, 'LineWidth', 2.2, 'DisplayName', '왼쪽'), plot(axB, NaN, NaN, '-', 'Color', cR, 'LineWidth', 2.2, 'DisplayName', '오른쪽'), ...
           plot(axB, NaN, NaN, '-', 'Color', [0.2 0.2 0.2], 'LineWidth', 1.6, 'DisplayName', '중앙선'), plot(axB, NaN, NaN, '-', 'Color', cP, 'LineWidth', 3.5, 'DisplayName', '진행 경로')];
    plot(axB, [-0.9 0.9 0.9 -0.9 -0.9], [0 0 0.8 0.8 0], '-', 'Color', [0.4 0.4 0.4], 'HandleVisibility', 'off'); legend(axB, 'Location', 'southoutside', 'Orientation', 'horizontal', 'NumColumns', 3);
    axTx = axes(f, 'Position', [0 0.115 1 0.18], 'Visible', 'off'); xlim(axTx, [0 1]); ylim(axTx, [0 1]);
    hInfo = text(axTx, 0.012, 1.0, '', 'FontSize', 13, 'VerticalAlignment', 'top', 'Interpreter', 'none', 'FontName', 'Noto Sans CJK KR');
    hCan = text(axTx, 0.012, 0.36, '', 'FontSize', 14, 'FontWeight', 'bold', 'VerticalAlignment', 'top', 'Interpreter', 'none', 'FontName', 'Noto Sans CJK KR');
    axS = axes(f, 'Position', [0.012 0.03 0.976 0.05]); hold(axS, 'on'); axS.YTick = []; box(axS, 'on');
    vd = fullfile(here, '영상'); if ~isfolder(vd), mkdir(vd); end
    vf = fullfile(vd, 'CAN_경로없음_67프레임_12구간.avi'); vw = VideoWriter(vf, 'Motion JPEG AVI'); vw.FrameRate = o.FPS; vw.Quality = 90; open(vw); cleanup = onCleanup(@() close(vw));   % Linux MATLAB 은 MPEG-4 저장 불가
    rgbDir = fullfile(getenv('HOME'), 'Desktop', 'ayolom_matlab', 'RGB'); nf = 0;
    for r = 1:nr
        w = max(1, s0(r) - o.Before):min(n, e0(r) + o.After);
        cla(axS); for q = w, cc = [0.75 0.75 0.75]; if req(q) == 2 && ~noPath(q), cc = [0.25 0.7 0.3]; elseif tgt(q), cc = [0.9 0.15 0.15]; end
            patch(axS, [fr(q) - 0.5 fr(q) + 0.5 fr(q) + 0.5 fr(q) - 0.5], [0 0 1 1], cc, 'EdgeColor', 'w'); end
        xlim(axS, [fr(w(1)) - 0.5, fr(w(end)) + 0.5]); ylim(axS, [0 1]); hCur = xline(axS, fr(w(1)), 'k-', 'LineWidth', 3);
        title(axS, sprintf('구간 %d / %d (프레임 %d~%d, %d프레임) 앞뒤 포함 띠:  초록 = Request 2 + 경로   빨강 = Request 2 + 경로 없음(C0~C3 = 0)   회색 = Request 0', r, nr, fr(s0(r)), fr(e0(r)), e0(r) - s0(r) + 1), 'FontSize', 10, 'FontWeight', 'normal');
        for q = w
            p = fullfile(rgbDir, sprintf('%06d.png', fr(q))); if isfile(p), hImg.CData = imread(p); else, hImg.CData = zeros(384, 672, 3, 'uint8'); end
            setc_(hIT(1), hBT(1), tl(q, :)); setc_(hIT(2), hBT(2), tr(q, :));
            hIT(1).LineStyle = pick_(srcL(q) == 1, '--', ':'); hIT(2).LineStyle = pick_(srcR(q) == 1, '--', ':');
            cs = {Lf(q, :), Rt(q, :), Ce(q, :), Pa(q, :)}; for s = 1:4, setc_(hIP(s), hBP(s), cs{s}); end
            hIP(1).LineStyle = pick_(T.status_l(q) == 1, '-', ':'); hIP(2).LineStyle = pick_(T.status_r(q) == 1, '-', ':');
            hBox.Visible = onoff_(tgt(q)); hCur.Value = fr(q);
            hTop.String = sprintf('구간 %d/%d   프레임 %d  (%.1f 초, %s 구간)%s', r, nr, fr(q), (fr(q) - 2502) / 5, char(typ(q)), pick_(tgt(q), '   ← Request 2 인데 경로 없음', ''));
            stq = T.status(q); stS = '""'; if stq >= 1 && stq <= 3, stS = stn{stq}; end
            hInfo.String = sprintf(['T7 입력: 왼쪽 %s · 오른쪽 %s        후처리: 왼쪽 %s(%d) · 오른쪽 %s(%d) · 중앙선 %s · center_score %d\n' ...
                                    'status %s    진행 경로: %s (path_state %d, 유효 경로가 끊긴 지 %.1f s)'], ...
                src_(srcL(q), tl(q, 1)), src_(srcR(q), tr(q, 1)), sn{T.status_l(q) + 1}, T.score_l(q), sn{T.status_r(q) + 1}, T.score_r(q), pick_(any(isnan(Ce(q, :))), '없음', '있음'), T.center_score(q), ...
                stS, pick_(noPath(q), '없음', '있음'), T.path_state(q), T.path_age(q));
            hCan.String = sprintf('CAN 0x320 →  헤더 %s · Request Status %d · Confidence %d%%   C0 %.4f · C1 %.4f · C2 %.5f · C3 %.6f%s', ...
                pick_(req(q) == 2, '0xD9', '(비활성)'), req(q), conf(q), can(q, 1), can(q, 2), can(q, 3), can(q, 4), pick_(noPath(q), '   (경로 없음 → 0)', ''));
            hCan.Color = [0 0 0]; if tgt(q), hCan.Color = [0.85 0.1 0.1]; elseif req(q) == 0, hCan.Color = [0.45 0.45 0.45]; end
            im = print(f, '-RGBImage', '-r0'); im = im(1:2 * floor(size(im, 1) / 2), 1:2 * floor(size(im, 2) / 2), :);
            writeVideo(vw, im); nf = nf + 1;
        end
    end
    clear cleanup; close(f);
    fprintf('영상 저장: %s (%d프레임, %.1f fps, 약 %.0f 초)\n', vf, nf, o.FPS, nf / o.FPS);

    function setc_(hI, hB, c)
        if any(isnan(c)), hI.XData = NaN; hI.YData = NaN; hB.XData = NaN; hB.YData = NaN; return, end
        y = ev(c, Xs); [u, v] = proj(Xs, y); hI.XData = u; hI.YData = v; hB.XData = y; hB.YData = Xs;
    end
end

function s = pick_(c, a, b), if c, s = a; else, s = b; end, end
function s = onoff_(c), if c, s = 'on'; else, s = 'off'; end, end
function s = src_(src, a0), if src == 1, s = '실측'; elseif src == 2, s = '예측/유지'; elseif ~isnan(a0), s = '가상선'; else, s = '없음'; end, end
