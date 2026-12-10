function step5_bev_fit(frames, root, varargin)
% 최신화: 2026-12-07 23:54 — 단계별 디버깅 5단계 (RANSAC·피팅)
% STEP5_BEV_FIT  [2단계-③④⑤ 후보 차선] 후보 점에서 순차 RANSAC 으로 차선을 최대 8개 찾고 검증 → 후보 목록 → (12-07) 한쪽만 잡히면 0.3 재탐색
%   (lane_cand 'ransac'→'fit'→'validate'→'collect'→'retry' 그대로 = lane_cand('run') 과 같은 결과).
%   = lane_cand('run') 과 같은 결과. 차선 Y = a0 + a1 X + a2 X^2 + a3 X^3 (X 전방, Y 왼쪽 +, m).
%   RANSAC 400회 · 인라이어 0.12 m · 점 12개 이상 · 길이 1.0 m 이상 · |a1| < 0.8 · |a2| < 0.15 · 잔차 < 0.12 m · 1.8 m 미만은 직선.
%   신뢰도 = 점 평균 확률 × min(1, 길이/8 m).  후보 번호는 X = 3 m 에서 왼쪽부터 1, 2, ...
%   입력 <root>/04_points/points.mat  →  출력 <root>/05_cand/
%     cand.mat  : frame(N) · n(N) · P(N×8×4) · Xr(N×8×2) · C(N×8)   (6단계 입력, state 캐시와 같은 형식)
%     cand.csv  : frame, idx(후보 번호), a0..a3, xmin, xmax, conf, nPoints
%     tried.csv : RANSAC 이 찾은 선 전부 (탈락 포함): frame, k(찾은 순서), ok, nPoints, a0..a3(피팅), xmin, xmax, valid, idx(후보 번호, 탈락 0)
%     <프레임>_cand.png : BEV 위 점(선별 색) · 채택 선(실선, 번호) · 탈락 선(회색 점선)
%     _fig_cand.png     : 그림 저장본
%   그림 (Show): frames 를 주면 그 프레임, 없으면 무작위 4프레임 — BEV(1~3단계) + 후보 점(4단계) + RANSAC 선(5단계)
% 사용:
%   step5_bev_fit                      % 처리 + 무작위 4프레임 그림
%   step5_bev_fit([3600 3650])         % 처리 + 지정 프레임(1~4개) 그림. 처리 안 된 프레임은 자동으로 추론부터
%   step5_bev_fit([], [], 'Show', false)
    if nargin < 1, frames = []; end
    if nargin < 2 || isempty(root), root = fullfile(getenv('HOME'), 'Desktop', 'MATLAB', '디버깅_결과'); end
    ip = inputParser; ip.addParameter('Show', true); ip.parse(varargin{:}); o = ip.Results;
    here = fileparts(mfilename('fullpath')); addpath(fullfile(here, '엔진'));
    frames = dbg_frames(root, frames, 5);                                          % 지정 프레임(1~4개)이 앞 단계에 없으면 그 프레임만 처리
    dbg_need(root, 4);                                                               % 1~4단계 결과가 없으면 먼저 실행
    S = load(fullfile(root, '04_points', 'points.mat')); bevd = fullfile(root, '03_bev'); out = fullfile(root, '05_cand'); if ~isfolder(out), mkdir(out); end
    N = numel(S.frame); sel = pick_(S.frame(:)', frames, 4); keep = cell(N, 1); n = zeros(N, 1); P = zeros(N, 8, 4); Xr = zeros(N, 8, 2); C = zeros(N, 8); rc = zeros(0, 10); rt = zeros(0, 12);
    col = [40 120 255; 255 140 0; 0 200 90; 230 40 200; 0 220 230; 250 220 0; 160 90 255; 255 80 80];
    warning('off', 'MATLAB:rankDeficientMatrix'); warning('off', 'MATLAB:singularMatrix'); warning('off', 'MATLAB:nearlySingularMatrix');
    for q = 1:N
        fr = S.frame(q); pts = squeeze(S.pts(q, :, :)); pw = S.pw(q, :)'; nP = S.nPts(q);
        left = ones(512, 1); alive = 1; L = zeros(8, 9); T = zeros(8, 11); II = zeros(512, 8);
        for k = 1:8                                                                  % 엔진 lane_cand 의 run_ 과 같은 순서
            [best, ok] = lane_cand('ransac', k, pts, pw, nP, left, alive, fr); alive = ok;
            [ii, cf, xr, m] = lane_cand('fit', pts, best, ok);
            [L(k, :), left] = lane_cand('validate', pts, pw, ii, cf, xr, m, left, ok);
            T(k, :) = [k ok m cf xr L(k, 1) 0]; II(:, k) = ii;
        end
        [nc, cp, cx, cc] = lane_cand('collect', L(1, :), L(2, :), L(3, :), L(4, :), L(5, :), L(6, :), L(7, :), L(8, :));
        n(q) = nc; P(q, :, :) = cp; Xr(q, :, :) = cx; C(q, :) = cc;
        for k = 1:8, if L(k, 1) > 0, T(k, 11) = find(all(cp(1:nc, :) == L(k, 2:5), 2), 1); end, end
        rt = [rt; repmat(fr, nnz(T(:, 2)), 1) T(T(:, 2) > 0, :)]; %#ok<AGROW>
        B = double(imread(fullfile(bevd, sprintf('%06d_bevprob.png', fr)))) / 65535;
        [n2, cp2, cx2, cc2, did] = lane_cand('retry', B, fr, nc, cp, cx, cc);           % ⑤ (12-07) 한쪽만 잡히면 빠진 쪽을 문턱 0.3 으로 다시 (lane_cand('run') 과 같게)
        n(q) = n2; P(q, :, :) = cp2; Xr(q, :, :) = cx2; C(q, :) = cc2;                   % 다음 단계(state)로 가는 후보 = 재탐색 반영
        keep{q} = struct('T', T, 'L', L, 'II', II, 'pts', pts(1:nP, :), 'cc1', cc, 'did', did, 'n2', n2, 'P2', cp2, 'X2', cx2, 'C2', cc2);
        if ~did, for i = 1:nc, rc(end + 1, :) = [fr i cp(i, :) cx(i, :) cc(i) L(find(T(:, 11) == i, 1), 9)]; end %#ok<AGROW>
        else, for i = 1:n2, rc(end + 1, :) = [fr i cp2(i, :) cx2(i, :) cc2(i) NaN]; end, end   %#ok<AGROW> 재탐색 프레임은 점 수 NaN
        % ---- 그림 (RANSAC 1차 = 문턱 0.5, 재탐색 후 후보 = 흰 선) ----
        img = uint8(255 * repmat(0.25 * B + 0.25 * (B > 0.5), 1, 1, 3));
        img = dots_(img, pts(1:nP, :), [110 110 110]);
        for k = 1:8
            if T(k, 2) <= 0, continue; end
            if L(k, 1) > 0, c = col(T(k, 11), :); else, c = [150 150 150]; end
            img = dots_(img, pts(II(:, k) > 0, :), c);
            if L(k, 1) > 0, img = curve_(img, L(k, 2:5), L(k, 6:7), c, false); else, img = curve_(img, T(k, 4:7), T(k, 8:9), c, true); end
        end
        if did, for i = 1:n2, img = curve_(img, cp2(i, :), cx2(i, :), [255 255 255], true); end, end
        try
            for k = 1:8
                if L(k, 1) <= 0, continue; end, i = T(k, 11); x = min(7, L(k, 7)); y = polyval(fliplr(L(k, 2:5)), x);
                img = insertText(img, [min(max(round((3 - y) / 0.02) + 4, 1), 240), max(round((7 - x) / 0.02) + 1, 18)], sprintf('%d c%.2f', i, cc(i)), 'FontSize', 10, 'BoxOpacity', 0.5, 'BoxColor', 'black', 'TextColor', col(i, :));
            end
            img = insertText(img, [2 2], sprintf('%d  cand %d%s', fr, n2, repmat(' (0.3 retry)', 1, did)), 'FontSize', 11, 'BoxOpacity', 0.5, 'BoxColor', 'black', 'TextColor', 'white');
        catch
        end
        imwrite(img, fullfile(out, sprintf('%06d_cand.png', fr)));
    end
    frame = S.frame(:); save(fullfile(out, 'cand.mat'), 'frame', 'n', 'P', 'Xr', 'C');
    writetable(array2table(rc, 'VariableNames', {'frame', 'idx', 'a0', 'a1', 'a2', 'a3', 'xmin', 'xmax', 'conf', 'nPoints'}), fullfile(out, 'cand.csv'));
    writetable(array2table(rt, 'VariableNames', {'frame', 'k', 'ok', 'nPoints', 'a0', 'a1', 'a2', 'a3', 'xmin', 'xmax', 'valid', 'idx'}), fullfile(out, 'tried.csv'));
    fprintf('완료: %d장, 후보 평균 %.2f개 → %s\n', N, mean(n), out);
    if ~o.Show, return; end
    fg = figure('Name', 'step5 후보 차선', 'Color', 'w', 'Position', [60 60 400 * numel(sel) + 60 560]); try, theme(fg, 'light'); catch, end, t = tiledlayout(1, numel(sel), 'TileSpacing', 'compact', 'Padding', 'compact');
    for i = 1:numel(sel)
        q = find(S.frame == sel(i)); K = keep{q}; nexttile;
        imshow(imread(fullfile(bevd, sprintf('%06d_bev.png', sel(i)))), 'XData', [3 -3], 'YData', [7 2.35]); axis on; set(gca, 'YDir', 'normal', 'XDir', 'reverse'); hold on;
        xlabel('Y (m, 왼쪽 +)'); ylabel('X (m, 전방)');
        if ~isempty(K.pts), plot(K.pts(:, 2), K.pts(:, 1), '.', 'Color', [0.55 0.55 0.55], 'MarkerSize', 8); end
        lg = {};
        for k = 1:8
            if K.T(k, 2) <= 0, continue; end
            ok = K.L(k, 1) > 0; ii = K.II(1:size(K.pts, 1), k) > 0;
            if ok, c = col(K.T(k, 11), :) / 255; p = K.L(k, 2:5); xr = K.L(k, 6:7); else, c = [0.6 0.6 0.6]; p = K.T(k, 4:7); xr = K.T(k, 8:9); end
            plot(K.pts(ii, 2), K.pts(ii, 1), 'o', 'MarkerSize', 4, 'MarkerFaceColor', c, 'MarkerEdgeColor', 'none', 'HandleVisibility', 'off');
            X = linspace(xr(1), xr(2), 100); Y = p(1) + p(2) * X + p(3) * X .^ 2 + p(4) * X .^ 3;
            if ok
                plot(Y, X, '-', 'Color', c, 'LineWidth', 2.5); i0 = K.T(k, 11);
                lg{end + 1} = sprintf('%d: a0 %+.2f a1 %+.2f c %.2f', i0, p(1), p(2), K.cc1(i0)); %#ok<AGROW>
            else
                plot(Y, X, '--', 'Color', c, 'LineWidth', 1.5); lg{end + 1} = sprintf('탈락 (점 %d, %.1f m)', K.T(k, 3), xr(2) - xr(1)); %#ok<AGROW>
            end
        end
        if K.did                                                                      % 재탐색 후 최종 후보 (state 로 가는 것)
            for r = 1:K.n2
                X = linspace(K.X2(r, 1), K.X2(r, 2), 100); p = K.P2(r, :); plot(p(1) + p(2) * X + p(3) * X .^ 2 + p(4) * X .^ 3, X, '-.', 'Color', 'k', 'LineWidth', 2);
                lg{end + 1} = sprintf('재탐색 후 %d: a0 %+.2f 길이 %.1f c %.2f', r, p(1), diff(K.X2(r, :)), K.C2(r)); %#ok<AGROW>
            end
        end
        xlim([-3 3]); ylim([2.35 7]); title(sprintf('%d  후보 %d개%s', sel(i), n(q), repmat(' (0.3 재탐색)', 1, K.did)));
        if ~isempty(lg), legend([{'후보 점'} lg], 'Location', 'southoutside', 'FontSize', 8); end
    end
    title(t, 'step5: BEV + 후보 점 + RANSAC 선 (실선 = 채택 후보, 번호 = 왼쪽부터 / 회색 점선 = 검증 탈락 / 검정 점쇄선 = 0.3 재탐색 후 최종 후보)');
    exportgraphics(fg, fullfile(out, '_fig_cand.png'));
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

function img = curve_(img, p, xr, col, dashed)
    X = linspace(xr(1), xr(2), 300); Y = p(1) + p(2) * X + p(3) * X .^ 2 + p(4) * X .^ 3;
    for q = 1:numel(X)
        if dashed && mod(floor(q / 12), 2) == 1, continue; end
        r = round((7 - X(q)) / 0.02) + 1; c = round((3 - Y(q)) / 0.02) + 1;
        for d = -1:0, b = c + d; if r >= 1 && r <= size(img, 1) && b >= 1 && b <= size(img, 2), img(r, b, :) = reshape(uint8(col), 1, 1, 3); end, end
    end
end
