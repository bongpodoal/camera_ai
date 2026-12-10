function step2_mask_overlay(frames, root, varargin)
% 최신화: 2026-12-07 22:59 — 단계별 디버깅 2단계 (확률 합성)
% STEP2_MASK_OVERLAY  [1단계 확인용] 원본 RGB 위에 차선 확률을 임계값 0.05~0.95(10단계) 무지개색으로 합성한다.
%   빨강 = 0.05 이상 ... 보라 = 0.95 이상. 다음 단계(lane_cand)는 확률 > 0.5 만 쓴다 (초록~하늘색 이상).
%   입력 <root>/01_prob/*_rgb.png, *_prob.png  →  출력 <root>/02_overlay/<프레임>.png, _legend.png, _fig_overlay.png
%   그림 (Show): frames 를 주면 그 프레임, 없으면 무작위 4프레임 — 원본 위 무지개 차선
% 사용:
%   step2_mask_overlay                          % 합성 + 무작위 4프레임 그림
%   step2_mask_overlay([3650 3700])             % 합성 + 지정 프레임(1~4개) 그림. 처리 안 된 프레임은 자동으로 추론부터
%   step2_mask_overlay([], [], 'MinProb', 0.5, 'Alpha', 0.8, 'Show', false)
    if nargin < 1, frames = []; end
    if nargin < 2 || isempty(root), root = fullfile(getenv('HOME'), 'Desktop', 'MATLAB', '디버깅_결과'); end
    ip = inputParser; ip.addParameter('MinProb', 0.05); ip.addParameter('Alpha', 0.8); ip.addParameter('Show', true); ip.parse(varargin{:}); o = ip.Results;
    frames = dbg_frames(root, frames, 2);                                          % 지정 프레임(1~4개)이 앞 단계에 없으면 그 프레임만 처리
    dbg_need(root, 1);                                                               % 1단계 결과가 없으면 먼저 실행
    in = fullfile(root, '01_prob'); out = fullfile(root, '02_overlay'); if ~isfolder(out), mkdir(out); end
    fr = frames_(in, '_prob.png'); if isempty(fr), error('확률맵이 없습니다: %s (step1_mask_extract 먼저)', in); end
    sel = pick_(fr, frames, 4);
    thr = 0.05:0.10:0.95; N = numel(thr); cmap = hsv2rgb([linspace(0, 0.78, N)' ones(N, 2)]);
    for n = 1:numel(fr)
        rgb = imread(fullfile(in, sprintf('%06d_rgb.png', fr(n)))); P = double(imread(fullfile(in, sprintf('%06d_prob.png', fr(n))))) / 65535;
        band = zeros(size(P)); for k = 1:N, band = band + (P >= thr(k)); end
        band(P < o.MinProb) = 0; img = double(rgb);
        for k = 1:N
            m = band == k; if ~any(m(:)), continue; end
            for c = 1:3, ch = img(:, :, c); ch(m) = (1 - o.Alpha) * ch(m) + o.Alpha * 255 * cmap(k, c); img(:, :, c) = ch; end
        end
        imwrite(uint8(img), fullfile(out, sprintf('%06d.png', fr(n))));
    end
    leg = uint8(30 * ones(40, 10 + 62 * N, 3));
    for k = 1:N, x0 = 10 + (k - 1) * 62; leg(8:32, x0:x0 + 55, :) = repmat(reshape(uint8(round(cmap(k, :) * 255)), 1, 1, 3), 25, 56, 1); end
    try, for k = 1:N, leg = insertText(leg, [12 + (k - 1) * 62, 12], sprintf('%.2f', thr(k)), 'FontSize', 11, 'BoxOpacity', 0, 'TextColor', 'black'); end, catch, end
    imwrite(leg, fullfile(out, '_legend.png'));
    fprintf('완료: %d장 → %s\n', numel(fr), out);
    if ~o.Show, return; end
    nc = min(2, numel(sel)); nr = ceil(numel(sel) / nc);
    fg = figure('Name', 'step2 무지개 차선', 'Color', 'w', 'Position', [60 60 1400 330 * nr + 80]); try, theme(fg, 'light'); catch, end
    t = tiledlayout(nr, nc, 'TileSpacing', 'compact', 'Padding', 'compact');
    for i = 1:numel(sel)
        nexttile; imshow(imread(fullfile(out, sprintf('%06d.png', sel(i)))));
        P = double(imread(fullfile(in, sprintf('%06d_prob.png', sel(i))))) / 65535;
        title(sprintf('%d  ·  차선 픽셀(확률 > 0.5) %d개', sel(i), nnz(P > 0.5)));
    end
    colormap(fg, cmap); cb = colorbar; cb.Layout.Tile = 'east'; clim([0.05 1.05]); cb.Ticks = thr; cb.TickLabels = arrayfun(@(v) sprintf('%.2f', v), thr, 'UniformOutput', false);   % 색 k = 확률 thr(k) 이상 thr(k+1) 미만
    cb.Label.String = '차선 확률 (이 값 이상)';
    title(t, 'step2: 원본 위 차선 확률 (빨강 0.05 ~ 보라 0.95, 다음 단계는 0.5 이상만 사용)');
    exportgraphics(fg, fullfile(out, '_fig_overlay.png'));
end

function fr = frames_(d, suffix)
    f = dir(fullfile(d, ['*' suffix])); fr = sort(cellfun(@(s) str2double(erase(s, suffix)), {f.name}));
end

function sel = pick_(fr, want, k)                                                     % 지정 프레임 (없으면 무작위 k개)
    if ~isempty(want)
        miss = setdiff(want, fr); if ~isempty(miss), error('처리되지 않은 프레임: %s (있는 범위 %d~%d, %d장. step1 을 그 프레임 포함해 다시 실행)', mat2str(miss), min(fr), max(fr), numel(fr)); end
        sel = want(:)';
    else
        sel = fr(sort(randperm(numel(fr), min(k, numel(fr)))));
    end
end
