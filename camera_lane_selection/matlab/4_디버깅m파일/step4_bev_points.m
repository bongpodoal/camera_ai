function step4_bev_points(frames, root, varargin)
% 최신화: 2026-12-07 22:59 — 단계별 디버깅 4단계 (후보 점)
% STEP4_BEV_POINTS  [2단계-② 후보 점] BEV 확률 > 0.5 인 행별 선분 중심을 후보 점으로 (lane_cand('points') 그대로).
%   행 간격 0.08 m · 도색 폭 0.03~0.45 m · 같은 행 0.35 m 안 두 선분은 차량 축에서 먼 쪽 하나 · 최대 512개.
%   입력 <root>/03_bev/*_bevprob.png  →  출력 <root>/04_points/
%     points.mat           : frame(N) · pts(N×512×2, [X Y] m) · pw(N×512, 점 평균 확률) · nPts(N)
%     points.csv           : frame, X, Y, pw (점마다 한 줄)
%     <프레임>_points.png  : BEV 확률(회색, 0.5 넘는 곳 밝게) 위 후보 점(빨강)
%     _fig_points.png      : 그림 저장본
%   그림 (Show): frames 를 주면 그 프레임, 없으면 무작위 4프레임 — BEV(1~3단계) 위에 후보 점
% 사용:
%   step4_bev_points                      % 처리 + 무작위 4프레임 그림
%   step4_bev_points([3600 3650])         % 처리 + 지정 프레임(1~4개) 그림. 처리 안 된 프레임은 자동으로 추론부터
%   step4_bev_points([], [], 'Show', false)
    if nargin < 1, frames = []; end
    if nargin < 2 || isempty(root), root = fullfile(getenv('HOME'), 'Desktop', 'MATLAB', '디버깅_결과'); end
    ip = inputParser; ip.addParameter('Show', true); ip.parse(varargin{:}); o = ip.Results;
    here = fileparts(mfilename('fullpath')); addpath(fullfile(here, '엔진'));
    frames = dbg_frames(root, frames, 4);                                          % 지정 프레임(1~4개)이 앞 단계에 없으면 그 프레임만 처리
    dbg_need(root, 3);                                                               % 1~3단계 결과가 없으면 먼저 실행
    in = fullfile(root, '03_bev'); out = fullfile(root, '04_points'); if ~isfolder(out), mkdir(out); end
    f = dir(fullfile(in, '*_bevprob.png')); fr = sort(cellfun(@(s) str2double(erase(s, '_bevprob.png')), {f.name}));
    if isempty(fr), error('BEV 확률맵이 없습니다: %s (step3_bev_transform 먼저)', in); end
    sel = pick_(fr, frames, 4);
    N = numel(fr); pts = zeros(N, 512, 2); pw = zeros(N, 512); nPts = zeros(N, 1); rows = zeros(0, 4);
    for n = 1:N
        B = double(imread(fullfile(in, sprintf('%06d_bevprob.png', fr(n))))) / 65535;
        [p, w, k] = lane_cand('points', B);                                          % 엔진 그대로
        pts(n, :, :) = p; pw(n, :) = w; nPts(n) = k; rows = [rows; repmat(fr(n), k, 1) p(1:k, :) w(1:k)]; %#ok<AGROW>
        g = 0.35 * B + 0.4 * (B > 0.5); img = uint8(255 * repmat(min(g, 1), 1, 1, 3));
        img = dots_(img, p(1:k, :), [255 40 40]);
        imwrite(img, fullfile(out, sprintf('%06d_points.png', fr(n))));
    end
    frame = fr(:); save(fullfile(out, 'points.mat'), 'frame', 'pts', 'pw', 'nPts');
    writetable(array2table(rows, 'VariableNames', {'frame', 'X', 'Y', 'pw'}), fullfile(out, 'points.csv'));
    fprintf('완료: %d장, 점 평균 %.0f개 → %s\n', N, mean(nPts), out);
    if ~o.Show, return; end
    fg = figure('Name', 'step4 후보 점', 'Color', 'w', 'Position', [60 60 380 * numel(sel) + 100 520]); try, theme(fg, 'light'); catch, end, t = tiledlayout(1, numel(sel), 'TileSpacing', 'compact', 'Padding', 'compact');
    for i = 1:numel(sel)
        q = find(fr == sel(i)); k = nPts(q); p = squeeze(pts(q, 1:k, :)); if k == 1, p = p(:)'; end
        nexttile; bevshow_(fullfile(in, sprintf('%06d_bev.png', sel(i)))); hold on;
        if k > 0, scatter(p(:, 2), p(:, 1), 18, pw(q, 1:k)', 'filled', 'MarkerEdgeColor', 'k'); end
        colormap(gca, autumn); clim([0.5 1]); title(sprintf('%d  후보 점 %d개', sel(i), k));
    end
    cb = colorbar; cb.Layout.Tile = 'east'; cb.Label.String = '점 평균 확률';
    title(t, 'step4: BEV(1~3단계) 위 후보 점 (확률 > 0.5 행별 선분 중심, 0.08 m 간격)');
    exportgraphics(fg, fullfile(out, '_fig_points.png'));
end

function bevshow_(file)                                                              % BEV 이미지를 지면 좌표(m) 축으로
    imshow(imread(file), 'XData', [3 -3], 'YData', [7 2.35]); axis on; set(gca, 'YDir', 'normal', 'XDir', 'reverse');
    xlabel('Y (m, 왼쪽 +)'); ylabel('X (m, 전방)');
end

function sel = pick_(fr, want, k)
    if ~isempty(want)
        miss = setdiff(want, fr); if ~isempty(miss), error('처리되지 않은 프레임: %s (있는 범위 %d~%d, %d장. step1 을 그 프레임 포함해 다시 실행)', mat2str(miss), min(fr), max(fr), numel(fr)); end
        sel = want(:)';
    else
        sel = fr(sort(randperm(numel(fr), min(k, numel(fr)))));
    end
end

function img = dots_(img, P, col)
    for q = 1:size(P, 1)
        r = round((7 - P(q, 1)) / 0.02) + 1; c = round((3 - P(q, 2)) / 0.02) + 1;
        for dr = -1:1, for dc = -1:1
            a = r + dr; b = c + dc; if a >= 1 && a <= size(img, 1) && b >= 1 && b <= size(img, 2), img(a, b, :) = reshape(uint8(col), 1, 1, 3); end
        end, end
    end
end
