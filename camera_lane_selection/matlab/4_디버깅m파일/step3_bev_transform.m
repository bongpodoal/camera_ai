function step3_bev_transform(frames, root, varargin)
% 최신화: 2026-12-07 22:59 — 단계별 디버깅 3단계 (BEV)
% STEP3_BEV_TRANSFORM  [2단계-① BEV] 차선 확률맵을 위에서 내려다본 지면 격자로 편다 (lane_cand('bev') 그대로).
%   격자 233x301 = X 2.35~7 m (위쪽이 먼 곳) · Y +3~−3 m (왼쪽이 차량 왼쪽) · 0.02 m/px. 가운데 세로줄(151열) = 차량 축 Y=0.
%   카메라 높이·피치는 엔진/lane_cand.m 의 cfg_ (H 1.1 m, 피치 2.4°).
%   입력 <root>/01_prob/*_prob.png, 02_overlay/*.png  →  출력 <root>/03_bev/
%     <프레임>_bevprob.png : BEV 확률 uint16 (다음 단계 입력)
%     <프레임>_bev.png     : 합성 이미지(02)를 같은 방법으로 편 것 (보기용, 1 m 간격 가로 눈금·차량 축 표시)
%     _fig_bev.png         : 그림 저장본
%   그림 (Show): 무작위 4프레임 — 위 = 원본 + 차선 확률(1·2단계), 아래 = BEV(3단계)
% 사용: step3_bev_transform   ·   step3_bev_transform([3600 3650])  (1~4개, 없는 프레임은 자동 처리)   ·   step3_bev_transform([], [], 'Show', false)
    if nargin < 1, frames = []; end
    if nargin < 2 || isempty(root), root = fullfile(getenv('HOME'), 'Desktop', 'MATLAB', '디버깅_결과'); end
    ip = inputParser; ip.addParameter('Show', true); ip.addParameter('Frames', []); ip.parse(varargin{:}); o = ip.Results;
    if isempty(frames), frames = o.Frames; end                                       % 예전 방식 'Frames', [..] 도 받음
    here = fileparts(mfilename('fullpath')); addpath(fullfile(here, '엔진'));
    frames = dbg_frames(root, frames, 3);                                          % 지정 프레임(1~4개)이 앞 단계에 없으면 그 프레임만 처리
    dbg_need(root, 2);                                                               % 1~2단계 결과가 없으면 먼저 실행
    in = fullfile(root, '01_prob'); ov = fullfile(root, '02_overlay'); out = fullfile(root, '03_bev'); if ~isfolder(out), mkdir(out); end
    f = dir(fullfile(in, '*_prob.png')); fr = sort(cellfun(@(s) str2double(erase(s, '_prob.png')), {f.name}));
    if isempty(fr), error('확률맵이 없습니다: %s (step1_mask_extract 먼저)', in); end
    for n = 1:numel(fr)
        P = double(imread(fullfile(in, sprintf('%06d_prob.png', fr(n))))) / 65535;
        B = lane_cand('bev', P);                                                     % 엔진 그대로
        imwrite(uint16(round(B * 65535)), fullfile(out, sprintf('%06d_bevprob.png', fr(n))));
        imwrite(grid_(uint8(255 * bevimg_(src_(ov, in, fr(n))))), fullfile(out, sprintf('%06d_bev.png', fr(n))));
    end
    fprintf('완료: %d장 → %s\n', numel(fr), out);
    if ~o.Show, return; end
    sel = pick_(fr, frames, 4);
    fg = figure('Name', 'step3 원본·확률 → BEV', 'Color', 'w', 'Position', [60 60 1500 700]); try, theme(fg, 'light'); catch, end, t = tiledlayout(2, numel(sel), 'TileSpacing', 'compact', 'Padding', 'normal');
    for i = 1:numel(sel), nexttile(i); imshow(imread(src_(ov, in, sel(i)))); title(sprintf('%d  원본 + 확률', sel(i))); end
    for i = 1:numel(sel)
        nexttile(numel(sel) + i); imshow(imread(fullfile(out, sprintf('%06d_bev.png', sel(i)))), 'XData', [3 -3], 'YData', [7 2.35]); axis on; set(gca, 'YDir', 'normal', 'XDir', 'reverse');
        xlabel('Y (m, 왼쪽 +)'); ylabel('X (m, 전방)'); title(sprintf('%d  BEV', sel(i)));
    end
    title(t, {'step1~3: 위 = 원본 + 차선 확률 (빨강 0.05 ~ 보라 0.95, 후보 점은 0.5 이상), 아래 = BEV', ''});
    exportgraphics(fg, fullfile(out, '_fig_bev.png'));
end

function f = src_(ov, in, k)                                                          % 합성 이미지가 없으면 원본
    f = fullfile(ov, sprintf('%06d.png', k)); if ~isfile(f), f = fullfile(in, sprintf('%06d_rgb.png', k)); end
end

function V = bevimg_(file)
    im = double(imread(file)) / 255; V = zeros(233, 301, 3); for c = 1:3, V(:, :, c) = lane_cand('bev', im(:, :, c)); end
end

function img = grid_(img)                                                            % 눈금: X 3·4·5·6·7 m 가로줄, Y=0 세로줄
    for X = 3:7, r = round((7 - X) / 0.02) + 1; if r >= 1 && r <= size(img, 1), img(r, 1:2:end, :) = 90; end, end
    img(1:2:end, 151, :) = 200;
end

function sel = pick_(fr, want, k)                                                     % 지정 프레임 (없으면 무작위 k개)
    if ~isempty(want)
        miss = setdiff(want, fr); if ~isempty(miss), error('처리되지 않은 프레임: %s (있는 범위 %d~%d, %d장)', mat2str(miss), min(fr), max(fr), numel(fr)); end
        sel = want(:)';
    else
        sel = fr(sort(randperm(numel(fr), min(k, numel(fr)))));
    end
end
