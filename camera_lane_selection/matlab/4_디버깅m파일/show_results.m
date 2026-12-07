function show_results(stage, varargin)
% SHOW_RESULTS  단계별 결과 이미지 3x3 창 + 표준영상 전체 L1·R1 a0·a1 그래프.
%   show_results                         % 단계마다 창 하나씩 (rgb | overlay | bev | points | cand | state, 결과가 없으면 step1~6 자동 실행)
%                                        %   + 표준영상 전체 7301프레임 a0·a1 그래프 1개
%   show_results('cand')                 % 한 단계 이미지만
%   show_results('a0a1')                 % 표준영상 전체 a0·a1 그래프만 (약 10초)
%                                        %   추론·후보 = 적용영상/_cache/cand_cache.mat, state = 1_m파일/lane_std_core.m 를 지금 다시 계산 → state 로직을 고치면 바로 반영
%   show_results('a0a1', 'Source', 'debug')   % 디버깅 결과 폴더(06_state/state.csv)의 프레임으로 a0·a1
%   'Save', true 면 그림도 저장 (이미지 = <결과폴더>/_view_<단계>.png, 전체 그래프 = 적용영상/_fig_a0a1_<날짜_시간>.png)
%   show_results('state', 'Frames', [3600 3610 3620])   % 번호 지정 (남는 칸은 고르게 채움)
%   show_results('bev', 'Pick', 'random', 'Seed', 3)    % 무작위 9장
%   show_results('cand', 'Save', true)                  % <결과폴더>/_view_cand.png 로도 저장
%   show_results('cand', 'Root', 'D:/결과')            % 결과 폴더 (기본 ~/Desktop/MATLAB/디버깅_결과)
    ip = inputParser; ip.addParameter('Root', fullfile(getenv('HOME'), 'Desktop', 'MATLAB', '디버깅_결과')); ip.addParameter('Frames', []);
    ip.addParameter('Pick', 'even'); ip.addParameter('Seed', 1); ip.addParameter('Save', false); ip.addParameter('Source', 'full'); ip.parse(varargin{:}); o = ip.Results;
    st = {'rgb', '01_prob', '_rgb.png'; 'overlay', '02_overlay', '.png'; 'bev', '03_bev', '_bev.png'; 'points', '04_points', '_points.png'; 'cand', '05_cand', '_cand.png'; 'state', '06_state', '_state.png'};
    if nargin < 1 || isempty(stage)
        dbg_need(o.Root, 5);                                                             % 1~5단계 결과가 없으면 먼저 실행
        if isempty(dir(fullfile(o.Root, '06_state', '0*_state.png'))), step6_state([], o.Root, 'Show', false); end
        for s = 1:size(st, 1), show_results(st{s, 1}, varargin{:}); end
        a0a1_(o); return
    end
    if strcmpi(stage, 'a0a1'), a0a1_(o); return; end
    s = find(strcmpi(st(:, 1), stage)); if isempty(s), error('단계 이름: %s', strjoin(st(:, 1)', ' | ')); end
    d = fullfile(o.Root, st{s, 2}); f = dir(fullfile(d, ['*' st{s, 3}])); f = f(~startsWith({f.name}, '_'));
    fr = sort(cellfun(@(x) str2double(regexp(x, '^\d+', 'match', 'once')), {f.name})); fr = fr(~isnan(fr));
    if isempty(fr), error('결과가 없습니다: %s', d); end
    pick = intersect(o.Frames, fr, 'stable'); rest = setdiff(fr, pick); k = 9 - numel(pick);
    if k > 0 && ~isempty(rest)
        if strcmpi(o.Pick, 'random'), rng(o.Seed); rest = rest(sort(randperm(numel(rest), min(k, numel(rest))))); else, rest = rest(unique(round(linspace(1, numel(rest), min(k, numel(rest)))))); end
        pick = [pick(:)' rest(:)'];
    end
    fg = figure('Name', sprintf('%s (%s)', stage, d), 'Color', 'w', 'Position', [50 50 1500 900]); try, theme(fg, 'light'); catch, end, t = tiledlayout(3, 3, 'TileSpacing', 'compact', 'Padding', 'compact');
    for i = 1:min(9, numel(pick))
        nexttile; imshow(imread(fullfile(d, sprintf('%06d%s', pick(i), st{s, 3})))); title(sprintf('%d', pick(i)));
    end
    title(t, sprintf('%s · %d장 중 %d장', stage, numel(fr), min(9, numel(pick))));
    if o.Save, exportgraphics(fg, fullfile(o.Root, sprintf('_view_%s.png', stage))); end
end

function a0a1_(o)                                                                    % L1·R1 a0·a1 시간축 (step6 과 같은 그림)
    if strcmpi(o.Source, 'debug')                                                    % 디버깅 결과 폴더의 프레임
        sf = fullfile(o.Root, '06_state', 'state.csv');
        if ~isfile(sf), step6_state([], o.Root, 'Images', false, 'Show', false); end      % 없으면 step6 (앞 단계도 자동)
        out = ''; if o.Save, out = fullfile(o.Root, '_view_a0a1.png'); end
        dbg_plot_a0a1(readtable(sf), out, 'show_results (디버깅 결과)'); return
    end
    here = fileparts(mfilename('fullpath')); cl = fileparts(fileparts(here));      % camera_lane_selection
    mf = fullfile(cl, 'matlab', '1_m파일'); cf = fullfile(cl, '적용영상', '_cache', 'cand_cache.mat');
    if ~isfile(cf), error('후보 캐시가 없습니다: %s\n  make_applied_video 를 한 번 실행하면 만들어집니다 (약 12분).', cf); end
    CC = load(cf); key = [key_(fullfile(mf, 'lane_perception.m')) '|' key_(fullfile(mf, 'lane_cand.m'))];
    if ~isfield(CC, 'key') || ~strcmp(CC.key, key), warning('lane_perception.m 또는 lane_cand.m 이 캐시 이후 바뀌었습니다. 정확한 그래프는 make_applied_video 를 다시 실행한 뒤 보세요.'); end
    addpath(mf); clear lane_std_core; N = numel(CC.n); R = nan(N, 14); tic;
    for j = 1:N                                                                      % state 만 다시 계산 (프레임 100~7400 이어서)
        fr = 99 + j; [valid, ~, sL, sR, tl, tr, W] = lane_std_core(fr, CC.n(j), squeeze(CC.P(j, :, :)), squeeze(CC.Xr(j, :, :)), CC.C(j, :)', 0.2, 1.0, 0);
        R(j, :) = [fr CC.n(j) valid sL sR tl tr W];
    end
    fprintf('state 계산 %d프레임 %.1f s\n', N, toc);
    stamp = char(datetime('now', 'Format', 'yyyyMMdd_HHmm'));
    out = ''; if o.Save, out = fullfile(cl, '적용영상', ['_fig_a0a1_' stamp '.png']); end
    dbg_plot_a0a1(R, out, ['표준영상 전체 (현재 lane_std_core, ' stamp ')']);
end

function k = key_(f)                                                                 % 파일이 바뀌었는지 판단: 파일 내용의 MD5 (수정 시각이 바뀌어도 내용이 같으면 같은 키)
    fid = fopen(f, 'r'); b = fread(fid, inf, '*uint8'); fclose(fid);
    md = java.security.MessageDigest.getInstance('MD5'); h = typecast(md.digest(b), 'uint8');
    [~, nm, ex] = fileparts(f); k = [nm ex ':' lower(reshape(dec2hex(h)', 1, []))];
end
