function show_results(stage, varargin)
% 최신화: 2026-12-10 18:51 — m파일 vs ROS 오차 그림 2개(겹쳐 그리기·차이 확대), 캐시 키에서 '% 최신화:' 줄 제외
% SHOW_RESULTS  단계별 결과 이미지 3x3 창 + 표준영상 전체 L1·R1 a0·a1 그래프.
%   show_results                         % 단계마다 창 하나씩 (rgb | overlay | bev | points | cand | state, 결과가 없으면 step1~6 자동 실행)
%                                        %   + 표준영상 전체 7301프레임 a0·a1 그래프 1개
%   show_results('cand')                 % 한 단계 이미지만
%   show_results('a0a1')                 % 표준영상 전체 a0·a1 그래프만 (약 10초)
%                                        %   추론·후보 = 적용영상/_cache/cand_cache.mat, state = 1_m파일/lane_std_core.m 를 지금 다시 계산 → state 로직을 고치면 바로 반영
%   show_results('a0a1', 'Source', 'debug')   % 디버깅 결과 폴더(06_state/state.csv)의 프레임으로 a0·a1
%   show_results('err')                  % m파일(1_m파일) vs ROS(ros2_ws_src/lane_nodes/gen 생성 C++) 결과 오차 그림 (약 1분)
%                                        %   state = 표준영상 전체 7301프레임 (후보 캐시를 둘 다에 넣음), 후보 = 디버깅 결과 01_prob 의 프레임 (같은 확률맵을 둘 다에 넣음)
%                                        %   ROS 쪽 실행 파일은 ros_cmp/build.sh 로 자동 빌드 (생성 코드가 바뀌면 다시 빌드)
%   'Save', true 면 그림도 저장 (이미지 = <결과폴더>/_view_<단계>.png, 전체 그래프 = 적용영상/_fig_a0a1_<날짜_시간>.png, 오차 = <결과폴더>/_view_err_overlay.png · _view_err_zoom.png)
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
        a0a1_(o); err_(o); return
    end
    if strcmpi(stage, 'a0a1'), a0a1_(o); return; end
    if strcmpi(stage, 'err'), err_(o); return; end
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
    [cl, mf, CC] = paths_();
    R = state_m_(mf, CC, 0.2, 1.0, 0);
    stamp = char(datetime('now', 'Format', 'yyyyMMdd_HHmm'));
    out = ''; if o.Save, out = fullfile(cl, '적용영상', ['_fig_a0a1_' stamp '.png']); end
    dbg_plot_a0a1(R, out, ['표준영상 전체 (현재 lane_std_core, ' stamp ')']);
end

function [cl, mf, CC] = paths_()                                                     % camera_lane_selection 폴더 · 1_m파일 폴더 · 후보 캐시
    here = fileparts(mfilename('fullpath')); cl = fileparts(fileparts(here));
    mf = fullfile(cl, 'matlab', '1_m파일'); cf = fullfile(cl, '적용영상', '_cache', 'cand_cache.mat');
    if ~isfile(cf), error('후보 캐시가 없습니다: %s\n  make_applied_video 를 한 번 실행하면 만들어집니다 (약 12분).', cf); end
    CC = load(cf); key = [key_(fullfile(mf, 'lane_perception.m')) '|' key_(fullfile(mf, 'lane_cand.m'))];
    if ~isfield(CC, 'key') || ~strcmp(CC.key, key), warning('lane_perception.m 또는 lane_cand.m 이 캐시 이후 바뀌었습니다. 정확한 그래프는 make_applied_video 를 다시 실행한 뒤 보세요.'); end
end

function R = state_m_(mf, CC, dt, sp, yaw)                                         % 1_m파일/lane_std_core 로 state 계산 (프레임 100~7400 이어서). R = [frame n valid srcL srcR tl(4) tr(4) W]
    addpath(mf); clear lane_std_core; N = numel(CC.n); R = nan(N, 14); tic;
    for j = 1:N
        fr = 99 + j; [valid, ~, sL, sR, tl, tr, W] = lane_std_core(fr, CC.n(j), squeeze(CC.P(j, :, :)), squeeze(CC.Xr(j, :, :)), CC.C(j, :)', dt, sp, yaw);
        R(j, :) = [fr CC.n(j) valid sL sR tl tr W];
    end
    fprintf('state 계산 (m파일) %d프레임 %.1f s\n', N, toc);
end

% ================================================================ m파일 vs ROS 생성 C++ 오차
function err_(o)
    [cl, mf, CC] = paths_(); exe = ros_build_(fileparts(mfilename('fullpath')), cl);
    % ---- state: 후보 캐시 7301프레임을 둘 다에 넣음 (dt·속도·요 = NaN, lane_state_node 기본과 같음) ----
    Rm = state_m_(mf, CC, NaN, NaN, NaN); N = size(Rm, 1);
    In = [Rm(:, 1) CC.n reshape(CC.P, N, 32) reshape(CC.Xr, N, 16) CC.C];          % CC.P(j,:,:) = 8×4 → 열 우선 32개 (생성 코드 candP 와 같은 순서)
    tic; Rr = ros_run_(exe.std, 'std', In, 13); fprintf('state 계산 (ROS C++) %d프레임 %.1f s\n', N, toc);
    Rr = [Rr(:, 2) CC.n Rr(:, [1 3:13])];                                            % m 과 같은 열 순서 [frame n valid srcL srcR tl tr W]
    dL = cdiff_(Rm(:, 6:9), Rr(:, 6:9)); dR = cdiff_(Rm(:, 10:13), Rr(:, 10:13)); dW = cdiff_(Rm(:, 14), Rr(:, 14));
    bad = any(Rm(:, 3:5) ~= Rr(:, 3:5), 2);                                          % valid·srcL·srcR 이 다른 프레임
    % ---- 후보: 디버깅 결과 01_prob 의 확률맵을 둘 다에 넣음 ----
    f = dir(fullfile(o.Root, '01_prob', '*_prob.png')); fc = sort(cellfun(@(x) str2double(erase(x, '_prob.png')), {f.name})); fc = fc(~isnan(fc));
    Cm = nan(numel(fc), 57); Pin = zeros(numel(fc), 1 + 384 * 672);
    if ~isempty(fc)
        addpath(mf); clear lane_cand; tic;
        for q = 1:numel(fc)
            P = double(imread(fullfile(o.Root, '01_prob', sprintf('%06d_prob.png', fc(q))))) / 65535; Pin(q, :) = [fc(q) P(:)'];
            [n, cP, cX, cC] = lane_cand('run', P, fc(q)); Cm(q, :) = [n cP(:)' cX(:)' cC(:)'];
        end
        fprintf('후보 계산 (m파일) %d프레임 %.1f s\n', numel(fc), toc);
        tic; Cr = ros_run_(exe.cand, 'cand', Pin, 57); fprintf('후보 계산 (ROS C++) %d프레임 %.1f s\n', numel(fc), toc);
        dC = max([cdiff_(Cm(:, 2:33), Cr(:, 2:33)) cdiff_(Cm(:, 34:49), Cr(:, 34:49)) cdiff_(Cm(:, 50:57), Cr(:, 50:57))], [], 2); nBad = Cm(:, 1) ~= Cr(:, 1);
    else
        warning('디버깅 결과 01_prob 이 없어 후보 비교는 건너뜁니다 (step1_mask_extract 를 먼저 실행): %s', o.Root); dC = []; nBad = [];
    end
    % ---- 그림 1: 겹쳐 그리기 (m파일 = 굵은 옅은 선, ROS = 가는 진한 점선) → 눈에 보이는 오차가 있는지 ----
    fr = Rm(:, 1); cL = [0.10 0.30 0.95]; cR = [1.00 0.50 0.00]; nm = {'a0 (m)', 'a1'}; col = [6 10; 7 11];
    fg1 = figure('Name', 'm파일 vs ROS: L1·R1 a0·a1 겹쳐 그리기', 'Color', 'w', 'Position', [60 60 1400 760]); try, theme(fg1, 'light'); catch, end
    t1 = tiledlayout(2, 1, 'TileSpacing', 'compact', 'Padding', 'compact'); ax1 = gobjects(2, 1);
    for k = 1:2
        ax1(k) = nexttile; hold on; grid on;
        plot(fr, Rm(:, col(k, 1)), '-', 'Color', [cL 0.35], 'LineWidth', 3, 'DisplayName', 'L1 m파일');
        plot(fr, Rr(:, col(k, 1)), ':', 'Color', 0.6 * cL, 'LineWidth', 1, 'DisplayName', 'L1 ROS');
        plot(fr, Rm(:, col(k, 2)), '-', 'Color', [cR 0.35], 'LineWidth', 3, 'DisplayName', 'R1 m파일');
        plot(fr, Rr(:, col(k, 2)), ':', 'Color', 0.6 * cR, 'LineWidth', 1, 'DisplayName', 'R1 ROS');
        yline(0, 'k:', 'HandleVisibility', 'off'); ylabel(nm{k}); legend('Location', 'eastoutside');
        if k == 1, ylim([-3 3]); else, ylim([-1 1]); end
    end
    linkaxes(ax1, 'x'); xlim(ax1(1), [min(fr) - 1, max(fr) + 1]); xlabel(ax1(2), '프레임');
    title(t1, sprintf('L1·R1 a0·a1: m파일(굵은 옅은 선) vs ROS(가는 점선) · %d프레임 · 선이 겹치면 눈에 보이는 오차 없음 (확대: 돋보기 도구)', N), 'Interpreter', 'none');
    % ---- 그림 2: 확대 = 차이(ROS − m파일)를 그 크기에 맞춘 축으로 ----
    fg2 = figure('Name', 'm파일 vs ROS: 차이 확대', 'Color', 'w', 'Position', [90 90 1400 900]); try, theme(fg2, 'light'); catch, end
    t2 = tiledlayout(3, 2, 'TileSpacing', 'compact', 'Padding', 'compact'); ax2 = gobjects(0);
    item = {'L1 a0', 6, cL; 'R1 a0', 10, cR; 'L1 a1', 7, cL; 'R1 a1', 11, cR};
    for k = 1:4
        ax2(end + 1) = nexttile; d = Rr(:, item{k, 2}) - Rm(:, item{k, 2}); one = xor(isnan(Rr(:, item{k, 2})), isnan(Rm(:, item{k, 2})));
        zoom_(fr, d, one, item{k, 3}, sprintf('%s 차이 (ROS − m파일)', item{k, 1}));
    end
    ax2(end + 1) = nexttile; d = Rr(:, 14) - Rm(:, 14); zoom_(fr, d, xor(isnan(Rr(:, 14)), isnan(Rm(:, 14))), [0.2 0.6 0.2], '폭 W 차이 (ROS − m파일)');
    if any(bad), hold on; plot(fr(bad), zeros(sum(bad), 1), 'rx', 'MarkerSize', 7); end
    linkaxes(ax2, 'x'); xlim(ax2(1), [min(fr) - 1, max(fr) + 1]);
    nexttile;
    if ~isempty(fc)
        stem(fc, dC, 'filled', 'Color', [0.5 0.1 0.6], 'MarkerSize', 3); hold on; grid on;
        if any(nBad), plot(fc(nBad), zeros(sum(nBad), 1), 'rx', 'MarkerSize', 8); end
        ylim([0 max([dC(isfinite(dC)); eps]) * 1.2]); xlabel('프레임'); ylabel('|ROS − m파일| 최대');
        title({sprintf('후보 (lane_cand) %d프레임 · 개수 다른 프레임 %d', numel(fc), sum(nBad)), sprintf('계수·X범위·신뢰도 최대 |차이| %.2g', max(dC))}, 'Interpreter', 'none');
    else
        axis off; text(0.5, 0.5, '후보 비교 없음 (01_prob 없음)', 'HorizontalAlignment', 'center');
    end
    title(t2, sprintf('차이 확대 (세로축은 차이 크기에 맞춤, ×10^n 표시 확인) · state %d프레임 · valid·src 다른 프레임 %d (빨간 ×) · 한쪽만 NaN 은 빨간 ○', N, sum(bad)), 'Interpreter', 'none');
    fprintf('[오차] state %d프레임: 계수 최대 L %.3g R %.3g W %.3g, valid·src 다름 %d\n', N, max(dL), max(dR), max(dW), sum(bad));
    if ~isempty(fc), fprintf('[오차] 후보 %d프레임: 최대 %.3g, 개수 다름 %d\n', numel(fc), max(dC), sum(nBad)); end
    if o.Save, exportgraphics(fg1, fullfile(o.Root, '_view_err_overlay.png')); exportgraphics(fg2, fullfile(o.Root, '_view_err_zoom.png')); end
end

function zoom_(fr, d, one, c, ttl)                                                   % 차이를 선으로, 세로축을 최대 |차이| 에 맞춰 확대
    plot(fr, d, '-', 'Color', c, 'LineWidth', 0.5); hold on; grid on; yline(0, 'k:');
    if any(one), plot(fr(one), zeros(sum(one), 1), 'ro', 'MarkerSize', 6); end
    m = max(abs(d(isfinite(d)))); if isempty(m) || m == 0, m = 1e-15; end
    ylim([-1.2 1.2] * m); xlabel('프레임');
    title(sprintf('%s · 최대 |차이| %.2g · 0 인 프레임 %d / %d', ttl, max([abs(d(isfinite(d))); 0]), sum(d == 0 | (isnan(d) & ~one)), numel(d)), 'Interpreter', 'none');
end

function d = cdiff_(a, b)                                                           % 행별 최대 |a − b| (둘 다 NaN = 0, 한쪽만 NaN = Inf)
    e = abs(a - b); e(isnan(a) & isnan(b)) = 0; e(xor(isnan(a), isnan(b))) = Inf; d = max(e, [], 2);
end

function exe = ros_build_(here, cl)                                                  % 생성 코드나 ros_cmp.cpp 가 실행 파일보다 새것이면 다시 빌드
    b = fullfile(here, 'ros_cmp'); exe.std = fullfile(b, 'bin', 'ros_cmp_std'); exe.cand = fullfile(b, 'bin', 'ros_cmp_cand');
    g = fullfile(cl, 'ros2_ws_src', 'lane_nodes', 'gen'); src = [dir(fullfile(g, 'std', '*.*')); dir(fullfile(g, 'cand', '*.*')); dir(fullfile(b, 'ros_cmp.cpp'))];
    t0 = -inf; if isfile(exe.std) && isfile(exe.cand), t0 = min([dir(exe.std).datenum dir(exe.cand).datenum]); end
    if max([src.datenum]) > t0
        fprintf('ROS 생성 코드로 ros_cmp 빌드...\n'); [st, out] = system(sprintf('bash "%s"', fullfile(b, 'build.sh')));
        if st ~= 0, error('ros_cmp 빌드 실패:\n%s', out); end
    end
end

function Y = ros_run_(exe, mode, X, nOut)                                             % 입력 행렬(행 = 프레임)을 이진 파일로 넘기고 결과를 읽음
    fi = [tempname '.bin']; fo = [tempname '.bin']; c = onCleanup(@() delete_(fi, fo));
    fid = fopen(fi, 'w'); fwrite(fid, X', 'double'); fclose(fid);
    [st, out] = system(sprintf('"%s" %s "%s" "%s"', exe, mode, fi, fo)); if st ~= 0, error('%s 실패:\n%s', exe, out); end
    fid = fopen(fo, 'r'); Y = fread(fid, [nOut inf], 'double')'; fclose(fid);
    if size(Y, 1) ~= size(X, 1), error('%s: 입력 %d프레임, 출력 %d프레임', exe, size(X, 1), size(Y, 1)); end
end
function delete_(varargin), for i = 1:nargin, if isfile(varargin{i}), delete(varargin{i}); end, end, end

function k = key_(f)                                                                 % 파일이 바뀌었는지 판단: 파일 내용의 MD5 (수정 시각이 바뀌어도 내용이 같으면 같은 키)
    fid = fopen(f, 'r'); b = fread(fid, inf, '*uint8'); fclose(fid);
    s = native2unicode(b', 'UTF-8'); b = unicode2native(regexprep(s, '(?m)^%[ \t]*최신화:[^\n]*\n', ''), 'UTF-8')';   % '% 최신화:' 줄은 빼고 비교 (날짜만 바꿔도 캐시 유지)
    md = java.security.MessageDigest.getInstance('MD5'); h = typecast(md.digest(b), 'uint8');
    [~, nm, ex] = fileparts(f); k = [nm ex ':' lower(reshape(dec2hex(h)', 1, []))];
end
