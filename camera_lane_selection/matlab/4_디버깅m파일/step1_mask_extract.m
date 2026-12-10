function step1_mask_extract(src, root, varargin)
% 최신화: 2026-12-07 23:00 — 단계별 디버깅 1단계 (확률맵 추출)
% STEP1_MASK_EXTRACT  [1단계 추론] RGB 영상·이미지 → 차선 모델(lane_perception 'prob') → 차선 확률맵 저장.
%   입력 src : 표준영상 mp4 (파일 하나 또는 셀 배열) · PNG/JPG 폴더 · 이미지 파일 하나.  생략하면 표준영상 2개(000100~007400)
%              mp4 의 프레임 번호는 파일 이름의 "_000100-003750_" 앞 숫자부터 1씩. 이미지는 이름 끝 숫자.
%   출력 <root>/01_prob/
%     <프레임6자리>_rgb.png  : 입력 RGB (384x672). 다음 단계 그림 배경
%     <프레임6자리>_prob.png : 차선 확률 uint16 (= 확률 × 65535). lane_cand 와 같은 16비트 양자화라 다음 단계 결과가 실차 코드와 같음
%     prob_stats.csv         : 프레임별 최대 확률, 확률 > 0.5 픽셀 비율(%), 차선 픽셀 수(확률 > 0.5, lane_cand 기준)
%     _fig_lane_px.png       : 그림 저장본 (아래)
%   그림 (Show): 프레임별 차선 픽셀 수 시간축 선 그래프 (처리한 프레임 전부, 끊긴 구간은 선을 끊음)
% 사용:
%   step1_mask_extract                                          % 표준영상에서 무작위 100장 (Seed 1)
%   step1_mask_extract([], [], 'Range', [3600 3700], 'Sample', 0) % 연속 구간 전부 (6단계 state 를 보려면 연속 구간으로)
%   step1_mask_extract('~/Desktop/MATLAB/RGB', [], 'Sample', 0)
% 옵션: 'Range' [최소 최대] 프레임 번호 · 'Sample'(100, 0 = 전부) 무작위 장수 · 'Seed'(1) · 'Every'(1) 간격 · 'Show'(true) 그림
%       'Frames' [번호 ...] 이 프레임만 처리 (step2~5 에 없는 프레임을 주면 자동으로 이 옵션으로 불림)
    H = getenv('HOME'); here = fileparts(mfilename('fullpath')); addpath(fullfile(here, '엔진'));
    if nargin < 1 || isempty(src)
        v = fullfile(H, 'github', 'camera_ai', '표준영상');
        src = {fullfile(v, '표준데이터_20261204_0801_교내1바퀴_1of2_000100-003750_5fps.mp4'), fullfile(v, '표준데이터_20261204_0801_교내1바퀴_2of2_003751-007400_5fps.mp4')};
    end
    if nargin < 2 || isempty(root), root = fullfile(H, 'Desktop', 'MATLAB', '디버깅_결과'); end
    ip = inputParser; ip.addParameter('Range', []); ip.addParameter('Sample', 100); ip.addParameter('Seed', 1); ip.addParameter('Every', 1); ip.addParameter('Show', true); ip.addParameter('Frames', []); ip.parse(varargin{:}); o = ip.Results;

    E = list_(src);                                                                  % 입력 목록: kind(1 영상 / 2 이미지) · 파일 · 영상 안 순번 · 프레임 번호
    if ~isempty(o.Range), E = E([E.frame] >= o.Range(1) & [E.frame] <= o.Range(2)); end
    E = E(1:o.Every:end);
    if isempty(E), error('입력 프레임이 없습니다'); end
    if ~isempty(o.Frames)                                                             % 지정 프레임만 (기존 결과에 추가)
        miss = setdiff(o.Frames, [E.frame]); if ~isempty(miss), error('입력에 없는 프레임: %s (표준영상은 100~7400)', mat2str(miss)); end
        E = E(ismember([E.frame], o.Frames)); o.Sample = 0;
    end
    if o.Sample > 0 && numel(E) > o.Sample, rng(o.Seed); E = E(sort(randperm(numel(E), o.Sample))); fprintf('무작위 %d장 (Seed %d)\n', o.Sample, o.Seed); end

    out = fullfile(root, '01_prob'); if ~isfolder(out), mkdir(out); end
    st = zeros(numel(E), 4); vr = containers.Map(); tic;
    for n = 1:numel(E)
        e = E(n);
        if e.kind == 1
            if ~isKey(vr, e.file), vr(e.file) = VideoReader(e.file); end
            rgb = read(vr(e.file), e.idx);
        else
            rgb = imread(e.file); if size(rgb, 3) == 1, rgb = repmat(rgb, 1, 1, 3); end
        end
        rgb = rgb(:, :, 1:3);
        if ~isequal(size(rgb, [1 2]), [384 672]), error('%d: 이미지가 384x672 가 아닙니다 (%s)', e.frame, mat2str(size(rgb))); end
        prob = lane_perception('prob', rgb);                                         % 모델 추론 (확률 0~1)
        imwrite(rgb, fullfile(out, sprintf('%06d_rgb.png', e.frame)));
        imwrite(uint16(round(prob * 65535)), fullfile(out, sprintf('%06d_prob.png', e.frame)));
        st(n, :) = [e.frame max(prob(:)) 100 * mean(prob(:) > 0.5) nnz(prob > 0.5)];
        if n == 1 || mod(n, 50) == 0, fprintf('%d/%d 프레임 %d (%.1f s)\n', n, numel(E), e.frame, toc); end
    end
    T = array2table(st, 'VariableNames', {'frame', 'prob_max', 'pct_over_0p5', 'lane_px'}); sf = fullfile(out, 'prob_stats.csv');
    if ~isempty(o.Frames) && isfile(sf), T0 = readtable(sf); T = [T0(~ismember(T0.frame, T.frame), :); T]; T = sortrows(T, 'frame'); end   % 지정 프레임 추가면 기존 통계와 합침
    writetable(T, sf);
    fprintf('완료: %d장 → %s (%.1f s)\n', numel(E), out, toc);
    if o.Show
        st = sortrows(st); [x, y] = gap_(st(:, 1), st(:, 4));
        fg = figure('Name', 'step1 차선 픽셀 수', 'Color', 'w', 'Position', [80 80 1300 420]); try, theme(fg, 'light'); catch, end
        plot(x, y, '-', 'Color', [0.1 0.3 0.8], 'LineWidth', 1.5);
        xlabel('프레임'); ylabel('차선 픽셀 수 (확률 > 0.5)'); grid on; xlim([min(st(:, 1)) - 1, max(st(:, 1)) + 1]);
        title(sprintf('프레임별 차선 픽셀 수 · %d프레임 · 평균 %.0f px (전체 384×672 = 258,048 px)', size(st, 1), mean(st(:, 4))));
        exportgraphics(fg, fullfile(out, '_fig_lane_px.png'));
    end
end

function [x, y] = gap_(f, v)                                                         % 프레임이 끊긴 곳에 NaN 을 넣어 선을 끊음
    x = f(1); y = v(1);
    for i = 2:numel(f), if f(i) - f(i - 1) > 1, x(end + 1) = NaN; y(end + 1) = NaN; end, x(end + 1) = f(i); y(end + 1) = v(i); end %#ok<AGROW>
end

function E = list_(src)
    if ischar(src) || isstring(src), src = {char(src)}; end
    E = struct('kind', {}, 'file', {}, 'idx', {}, 'frame', {});
    for s = 1:numel(src)
        p = char(src{s}); if startsWith(p, '~'), p = [getenv('HOME') p(2:end)]; end
        [~, nm, ext] = fileparts(p);
        if isfolder(p)
            d = [dir(fullfile(p, '*.png')); dir(fullfile(p, '*.jpg')); dir(fullfile(p, '*.jpeg'))]; [~, ix] = sort({d.name}); d = d(ix);
            for q = 1:numel(d)
                f = str2double(regexp(d(q).name, '\d+(?=\.\w+$)', 'match', 'once')); if isnan(f), f = q; end
                E(end + 1) = struct('kind', 2, 'file', fullfile(d(q).folder, d(q).name), 'idx', 1, 'frame', f); %#ok<AGROW>
            end
        elseif any(strcmpi(ext, {'.mp4', '.avi', '.mov'}))
            v = VideoReader(p); f0 = str2double(regexp(nm, '_(\d+)-\d+_', 'tokens', 'once')); if isnan(f0), f0 = 1; end
            for q = 1:v.NumFrames, E(end + 1) = struct('kind', 1, 'file', p, 'idx', q, 'frame', f0 + q - 1); end %#ok<AGROW>
        elseif isfile(p)
            f = str2double(regexp(nm, '\d+$', 'match', 'once')); if isnan(f), f = 1; end
            E(end + 1) = struct('kind', 2, 'file', p, 'idx', 1, 'frame', f); %#ok<AGROW>
        else
            error('입력을 찾을 수 없습니다: %s', p);
        end
    end
end
