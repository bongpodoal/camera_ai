function step6_state(root, varargin)
% STEP6_STATE  [3단계 state] 후보 목록에서 왼쪽(L1)·오른쪽(R1) 주행 차선을 고르고 시간축으로 추적 (엔진/lane_std_core.m 그대로, 12-07 판).
%   프레임 번호가 직전 +1 이 아니면 lane_std_core 가 상태를 초기화한다 → 무작위 표본에서는 매 장 초기화되므로 state 를 보려면
%   1단계를 연속 구간으로 돌릴 것 (예: step1_mask_extract([], [], 'Range', [3600 3700], 'Sample', 0)).
%   출력 src: 1 실측 · 2 추정(직전 선 유지) · 0 가상선(선이 있을 때) 또는 없음.  W = 차로 폭(m).
%   입력 <root>/05_cand/cand.mat, 01_prob/*_rgb.png, 03_bev/*_bev.png  →  출력 <root>/06_state/
%     state.csv           : frame, nCand, valid, srcL, srcR, tl0..tl3, tr0..tr3, W, reset(이 프레임에서 초기화 = 1)
%     <프레임>_state.png  : 왼쪽 = 카메라 화면, 오른쪽 = BEV. L1 파랑 · R1 주황 (가상선 = 점선) · 후보 = 회색 가는 선
%     _fig_a0a1.png       : 그림 저장본
%   그림 (Show): 모든 프레임의 L1·R1 a0(위, −3~3 m)·a1(아래) 비교. 실측 = 진한 점, 추정·가상 = 옅은 점, 끊긴 구간은 선을 끊음
% 사용: step6_state   ·   step6_state([], 'Speed', 1.0, 'Yaw', 0, 'Dt', 0.2)
% 옵션: 'Speed'(1.0 m/s) · 'Yaw'(0 도, 헤딩. 지금은 임시값) · 'Dt'(0.2 s) · 'Images'(true) · 'Show'(true)
    if nargin < 1 || isempty(root), root = fullfile(getenv('HOME'), 'Desktop', 'MATLAB', '디버깅_결과'); end
    ip = inputParser; ip.addParameter('Speed', 1.0); ip.addParameter('Yaw', 0); ip.addParameter('Dt', 0.2); ip.addParameter('Images', true); ip.addParameter('Show', true); ip.parse(varargin{:}); o = ip.Results;
    here = fileparts(mfilename('fullpath')); addpath(fullfile(here, '엔진'));
    S = load(fullfile(root, '05_cand', 'cand.mat')); out = fullfile(root, '06_state'); if ~isfolder(out), mkdir(out); end
    [fr, ord] = sort(S.frame(:)); N = numel(fr); rows = zeros(N, 15);
    cam = struct('fx', 516.9537, 'fy', 516.8018, 'cx', 331.5627, 'cy', 191.5408, 'H', 1.1, 'pitch', 2.4 * pi / 180);
    clear lane_std_core                                                              % 상태 초기화
    for q = 1:N
        j = ord(q); P = squeeze(S.P(j, :, :)); Xr = squeeze(S.Xr(j, :, :)); C = S.C(j, :)'; n = S.n(j);
        [valid, ~, sL, sR, tl, tr, W] = lane_std_core(fr(q), n, P, Xr, C, o.Dt, o.Speed, o.Yaw);
        rst = q == 1 || fr(q) - fr(q - 1) ~= 1;
        rows(q, :) = [fr(q) n valid sL sR tl tr W rst];
        if ~o.Images, continue; end
        rgb = imread(fullfile(root, '01_prob', sprintf('%06d_rgb.png', fr(q))));
        bf = fullfile(root, '03_bev', sprintf('%06d_bev.png', fr(q))); if isfile(bf), bev = imread(bf); else, bev = zeros(233, 301, 3, 'uint8'); end
        for i = 1:n, rgb = cam_(rgb, P(i, :), Xr(i, :), cam, [170 170 170], false, 0); bev = bev_(bev, P(i, :), Xr(i, :), [170 170 170], false, 0); end
        X = [2.35 7];
        rgb = cam_(rgb, tl, X, cam, [20 70 255], sL == 0, 1); rgb = cam_(rgb, tr, X, cam, [255 130 0], sR == 0, 1);
        bev = bev_(bev, tl, X, [20 70 255], sL == 0, 1); bev = bev_(bev, tr, X, [255 130 0], sR == 0, 1);
        img = zeros(384, 672 + 8 + 301, 3, 'uint8'); img(:, 1:672, :) = rgb; img(1:233, 681:end, :) = bev;
        rs = ''; if rst, rs = '  (reset)'; end
        try
            img = insertText(img, [4 2], sprintf('frame %d  cand %d  srcL %d srcR %d  W %.2f%s', fr(q), n, sL, sR, W, rs), 'FontSize', 13, 'BoxOpacity', 0.5, 'BoxColor', 'black', 'TextColor', 'white');
            img = insertText(img, [684 240], sprintf('L1 a0 %+.2f a1 %+.3f\nR1 a0 %+.2f a1 %+.3f\nsrc 1 meas / 2 hold / 0 virtual', tl(1), tl(2), tr(1), tr(2)), 'FontSize', 12, 'BoxOpacity', 0, 'TextColor', 'white');
        catch
        end
        imwrite(img, fullfile(out, sprintf('%06d_state.png', fr(q))));
    end
    writetable(array2table(rows, 'VariableNames', {'frame', 'nCand', 'valid', 'srcL', 'srcR', 'tl0', 'tl1', 'tl2', 'tl3', 'tr0', 'tr1', 'tr2', 'tr3', 'W', 'reset'}), fullfile(out, 'state.csv'));
    fprintf('완료: %d프레임 (초기화 %d번) → %s\n', N, sum(rows(:, 15)), out);
    if o.Show, fig_(rows, out); end
    if sum(rows(:, 15)) > N / 2, warning('프레임이 대부분 연속이 아니라 매번 초기화됨. state 를 보려면 1단계를 연속 구간으로.'); end
end

function fig_(R, out)                                                                % L1·R1 a0·a1 시간축 비교
    f = R(:, 1); sL = R(:, 4); sR = R(:, 5); cL = [0.10 0.30 0.95]; cR = [1.00 0.50 0.00];
    fg = figure('Name', 'step6 L1·R1 a0·a1', 'Color', 'w', 'Position', [60 60 1400 720]); try, theme(fg, 'light'); catch, end, t = tiledlayout(2, 1, 'TileSpacing', 'compact', 'Padding', 'compact');
    nm = {'a0 (m, 차량 위치에서 옆 거리)', 'a1 (기울기)'}; col = [6 10; 7 11];
    for k = 1:2
        ax = nexttile; hold on; grid on; yL = R(:, col(k, 1)); yR = R(:, col(k, 2));
        [x, y] = gap_(f, yL); plot(x, y, '-', 'Color', [cL 0.5], 'LineWidth', 1);
        [x, y] = gap_(f, yR); plot(x, y, '-', 'Color', [cR 0.5], 'LineWidth', 1);
        m = sL == 1; plot(f(m), yL(m), '.', 'Color', cL, 'MarkerSize', 10); plot(f(~m), yL(~m), '.', 'Color', 0.5 * cL + 0.5, 'MarkerSize', 8);
        m = sR == 1; plot(f(m), yR(m), '.', 'Color', cR, 'MarkerSize', 10); plot(f(~m), yR(~m), '.', 'Color', 0.5 * cR + 0.5, 'MarkerSize', 8);
        yline(0, 'k:'); ylabel(nm{k}); xlim([min(f) - 1, max(f) + 1]);
        if k == 1, ylim([-3 3]); else, ylim([-1 1]); end
        legend({'L1', 'R1', 'L1 실측', 'L1 추정·가상', 'R1 실측', 'R1 추정·가상'}, 'Location', 'eastoutside');
    end
    xlabel(ax, '프레임');
    title(t, sprintf('step6: L1(파랑)·R1(주황) a0·a1 · %d프레임 · 양쪽 실측 %d · 한쪽 %d · 없음 %d · 초기화 %d번', numel(f), sum(sL == 1 & sR == 1), sum(xor(sL == 1, sR == 1)), sum(sL ~= 1 & sR ~= 1), sum(R(:, 15))));
    exportgraphics(fg, fullfile(out, '_fig_a0a1.png'));
end

function [x, y] = gap_(f, v)
    x = f(1); y = v(1);
    for i = 2:numel(f), if f(i) - f(i - 1) > 1, x(end + 1) = NaN; y(end + 1) = NaN; end, x(end + 1) = f(i); y(end + 1) = v(i); end %#ok<AGROW>
end

function img = cam_(img, p, xr, cam, col, dashed, w)                                 % 지면 선 → 카메라 화면 (핀홀 + 높이·피치)
    if any(isnan(p)), return; end
    X = linspace(xr(1), xr(2), 60)'; Y = p(1) + p(2) * X + p(3) * X .^ 2 + p(4) * X .^ 3;
    sp = sin(cam.pitch); cp = cos(cam.pitch); zc = X * cp + cam.H * sp;
    u = cam.cx + cam.fx * (-Y ./ zc); v = cam.cy + cam.fy * ((-X * sp + cam.H * cp) ./ zc);
    img = poly_(img, v, u, col, dashed, w);
end

function img = bev_(img, p, xr, col, dashed, w)                                      % 지면 선 → BEV 픽셀
    if any(isnan(p)), return; end
    X = linspace(xr(1), xr(2), 60)'; Y = p(1) + p(2) * X + p(3) * X .^ 2 + p(4) * X .^ 3;
    img = poly_(img, (7 - X) / 0.02 + 1, (3 - Y) / 0.02 + 1, col, dashed, w);
end

function img = poly_(img, r, c, col, dashed, w)
    [h, wd, ~] = size(img); cnt = 0;
    for q = 1:numel(r) - 1
        m = max(2, ceil(hypot(r(q + 1) - r(q), c(q + 1) - c(q)))); rr = round(linspace(r(q), r(q + 1), m)); cc = round(linspace(c(q), c(q + 1), m));
        for t = 1:m
            cnt = cnt + 1; if dashed && mod(floor(cnt / 8), 2) == 1, continue; end
            for dr = -w:w, for dc = -w:w
                a = rr(t) + dr; b = cc(t) + dc; if a >= 1 && a <= h && b >= 1 && b <= wd, img(a, b, :) = reshape(uint8(col), 1, 1, 3); end
            end, end
        end
    end
end
