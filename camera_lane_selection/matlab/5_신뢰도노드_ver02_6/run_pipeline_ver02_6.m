function R = run_pipeline_ver02_6(nMax, makeVideo)
% 최신화: 2026-12-10 18:51 — 캐시 키에서 '% 최신화:' 줄 제외 (이전: 2026-12-08 22:55 파이프라인 캐시)
%RUN_PIPELINE_VER02_6  표준영상 → 앞단(../1_m파일 최신본) → 신뢰도 노드(lane_node_ver02_6.slx) 를 이어서 실행
%   앞단: lane_perception('prob') → lane_cand('run') → lane_std_core (속도 1.0 m/s · 요 0 · 0.2 s, 팀 적용영상과 같은 값)
%   결과는 out/ 에 저장: inputs.csv(노드 입력 11개) · result.csv(상태·점수) · state_1.mp4, state_2.mp4
%   run_pipeline_ver02_6              전체 7,301프레임 + 영상
%   run_pipeline_ver02_6(inf, 0)      영상 없이
%   run_pipeline_ver02_6(inf, [a b])  프레임 a~b 만 짧은 영상 out/clip_a_b.mp4
%   run_pipeline_ver02_6(50)          앞 50프레임만 (시험, 캐시 안 씀, out/test/ 에 저장)
%   캐시: 단계마다 저장해 두고, 그 단계의 코드·입력이 바뀌었을 때만 다시 계산 (지우려면 out/*.mat 삭제)
%     후보(P1·P2) lane_perception.m · lane_cand.m · 영상 / T7(P3) lane_std_core.m / 노드 slx · init · 점수표 / 영상 그릴 값 · 이 파일
if nargin < 1 || isempty(nMax), nMax = inf; end
if nargin < 2, makeVideo = true; end
HERE = fileparts(mfilename('fullpath')); MDIR = fullfile(fileparts(HERE), '1_m파일');
VDIR = fullfile(fileparts(fileparts(fileparts(HERE))), '표준영상');
useCache = isinf(nMax); sub = 'out'; if ~useCache, sub = 'out/test'; end
OUT = fullfile(HERE, sub); if ~isfolder(OUT), mkdir(OUT); end
addpath(HERE, MDIR);
parts = {'표준데이터_20261204_0801_교내1바퀴_1of2_000100-003750_5fps.mp4', 100; ...
         '표준데이터_20261204_0801_교내1바퀴_2of2_003751-007400_5fps.mp4', 3751};

% ---- 1. 앞단: 후보(P1·P2)
t0 = tic;
key = [md5_(fullfile(MDIR, 'lane_perception.m')) md5_(fullfile(MDIR, 'lane_cand.m'))];
vsize = cellfun(@(f) getfield(dir(fullfile(VDIR, f)), 'bytes'), parts(:, 1));
cacheFile = fullfile(OUT, 'cand_cache.mat'); C = [];
if useCache && isfile(cacheFile)
    C = load(cacheFile);
    if ~strcmp(C.key, key) || (isfield(C, 'vsize') && ~isequal(C.vsize, vsize)), C = []; end
end
hit = ~isempty(C);
if ~hit
    clear lane_cand
    C = struct('key', key, 'vsize', vsize, 'frame', [], 'n', [], 'P', zeros(0, 32), 'Xr', zeros(0, 16), 'C', zeros(0, 8));
    for ip = 1:2
        vr = VideoReader(fullfile(VDIR, parts{ip, 1})); k = 0;
        while hasFrame(vr) && k < nMax
            fr = parts{ip, 2} + k; k = k + 1;
            [n, P, Xr, cf] = lane_cand('run', lane_perception('prob', readFrame(vr)), fr);
            C.frame(end+1, 1) = fr; C.n(end+1, 1) = n;
            C.P(end+1, :) = reshape(P.', 1, 32); C.Xr(end+1, :) = reshape(Xr.', 1, 16); C.C(end+1, :) = cf(:).';
            if mod(k, 500) == 0, fprintf('후보 %d-%d\n', ip, k); end
        end
    end
    if useCache, save(cacheFile, '-struct', 'C'); end
end
report_('1 후보(P1·P2)', hit, t0);

% ---- T7(P3)
t0 = tic; N = numel(C.frame);
t7key = [md5b_([typecast([C.frame; C.n; C.P(:); C.Xr(:); C.C(:)], 'uint8')]) md5_(fullfile(MDIR, 'lane_std_core.m'))];
t7File = fullfile(OUT, 't7_cache.mat'); hit = false;
if useCache && isfile(t7File), T = load(t7File); hit = strcmp(T.key, t7key); end
if hit
    A = T.A;
else
    A = zeros(N, 13);                                       % frame valid srcL srcR tl(4) tr(4) W
    clear lane_std_core
    for j = 1:N
        P = reshape(C.P(j, :), 4, 8).'; Xr = reshape(C.Xr(j, :), 2, 8).';
        [valid, ~, sL, sR, tl, tr, W] = lane_std_core(C.frame(j), C.n(j), P, Xr, C.C(j, :).', 0.2, 1.0, 0);
        A(j, :) = [C.frame(j) valid sL sR tl(:).' tr(:).' W];
    end
    if useCache, S = struct('key', t7key, 'A', A); save(t7File, '-struct', 'S'); end
end
report_('2 T7(P3)', hit, t0);
names = ["frame" "valid" "srcL" "srcR" "tl" + (0:3) "tr" + (0:3) "W" "n_cand"];
for k = 0:7, names = [names "p" + k + "_" + (0:3)]; end                 %#ok<AGROW>
for k = 0:7, names = [names "xr" + k + ["_min" "_max"]]; end            %#ok<AGROW>
names = [names "conf" + (0:7)];
% ---- 2. 신뢰도 노드
t0 = tic; mdl = 'lane_node_ver02_6'; slx = fullfile(HERE, [mdl '.slx']);
src = [dir(fullfile(HERE, 'fcn_*.m')); dir(fullfile(HERE, 'post', '*.m')); dir(fullfile(HERE, 'build_*.m'))];
if any([src.datenum] > getfield(dir(slx), 'datenum'))
    fprintf('주의: 노드 코드(fcn_*.m · post · build)가 slx 보다 새 것입니다. 바뀐 내용을 반영하려면 build_lane_node_ver02_6 을 먼저 실행하세요.\n');
end
nodeKey = [t7key md5_(slx) md5_(fullfile(HERE, 'init_lane_node_ver02_6.m')) md5_(fullfile(HERE, 'data', 'cond_score.csv'))];
nodeFile = fullfile(OUT, 'node_cache.mat'); inFile = fullfile(OUT, 'inputs.csv'); hit = false;
if useCache && isfile(nodeFile) && isfile(inFile), Q = load(nodeFile); hit = strcmp(Q.key, nodeKey); end
if hit
    R = Q.R; lines = Q.lines;
else
    writetable(array2table([A C.n C.P C.Xr C.C], 'VariableNames', cellstr(names)), inFile, 'Encoding', 'UTF-8');
    old = cd(OUT); back = onCleanup(@() cd(old));          % Simulink 캐시도 out/ 에 생기게
    if bdIsLoaded(mdl), close_system(mdl, 0); end
    load_system(slx);
    init_lane_node_ver02_6([sub '/inputs.csv']);
    set_param(mdl, 'InitFcn', '');                         % 녹화 데이터로 덮어쓰지 않게 (저장 안 함)
    o = sim(mdl); close_system(mdl, 0); clear back
    g = @(nm) double(squeeze(o.get(['out_' nm])));
    txt = evalin('base', 'LN_COND_TEXT'); TR = ["" "D1" "D2" "U1" "U2" "HH" "T0" "G0" "G1" "L0"];
    R = table(A(:, 1), g('state'), g('confidence'), g('score_raw'), reshape(TR(g('transition') + 1), [], 1), txt(g('cond_row')), ...
        C.n, A(:, 3), A(:, 4), A(:, 13), g('road_mode'), g('path_state'), ...
        'VariableNames', {'frame', 'state', 'confidence', 'score_raw', 'transition', 'condition', 'nCand', 'srcL', 'srcR', 'W', 'road_mode', 'path_state'});
    lines = {g('left'), g('right'), g('path')};
    for i = 1:3, if size(lines{i}, 1) ~= N, lines{i} = lines{i}.'; end, end
    if useCache, S = struct('key', nodeKey, 'R', R, 'lines', {lines}); save(nodeFile, '-struct', 'S'); end
end
writetable(R, fullfile(OUT, 'result.csv'), 'Encoding', 'UTF-8');
report_('3 신뢰도 노드', hit, t0);
for s = 1:3
    fprintf('%s %d (%.1f%%)\n', pick_(["Good" "Normal" "Bad"], s), sum(R.state == s), 100 * mean(R.state == s));
end

% ---- 3. 영상: 후처리된 좌·우(파랑·주황), 경로(초록), 상태
if isequal(makeVideo, 0) || isequal(makeVideo, false), return; end
if numel(makeVideo) == 2                                   % 구간만 짧은 영상
    t0 = tic; a = makeVideo(1); b = makeVideo(2);
    idx = find(R.frame >= a & R.frame <= b); assert(~isempty(idx), '그 구간의 프레임이 없음');
    vw = open_(fullfile(OUT, sprintf('clip_%d_%d.mp4', a, b)));
    vrs = {VideoReader(fullfile(VDIR, parts{1, 1})), VideoReader(fullfile(VDIR, parts{2, 1}))};
    for j = idx.'
        ip = 1 + (R.frame(j) >= parts{2, 2});
        writeVideo(vw, frame_(read(vrs{ip}, R.frame(j) - parts{ip, 2} + 1), R, lines, j));
    end
    close(vw);
    report_(sprintf('4 구간 영상 %d~%d', a, b), false, t0);
    return
end
sigFile = fullfile(OUT, 'video_sig.mat'); sig = {'', ''};
if useCache && isfile(sigFile), S = load(sigFile); sig = S.sig; end
code = md5_([mfilename('fullpath') '.m']);
for ip = 1:2
    t0 = tic;
    isPart = (R.frame >= parts{2, 2}) == (ip == 2); idx = find(isPart);
    D = [lines{1}(idx, :) lines{2}(idx, :) lines{3}(idx, :) R.frame(idx) R.state(idx) R.confidence(idx) R.score_raw(idx) R.srcL(idx) R.srcR(idx) R.W(idx)];
    now_ = [md5b_(typecast(D(:), 'uint8')) code sprintf('_%d', vsize(ip))];
    mp4 = fullfile(OUT, sprintf('state_%d.mp4', ip));
    hit = useCache && strcmp(sig{ip}, now_) && isfile(mp4);
    if ~hit
        sig{ip} = ''; if useCache, save(sigFile, 'sig'); end          % 만들다 끊기면 다음에 다시
        vr = VideoReader(fullfile(VDIR, parts{ip, 1})); vw = open_(mp4);
        for j = idx.'
            if ~hasFrame(vr), break; end
            writeVideo(vw, frame_(readFrame(vr), R, lines, j));
        end
        close(vw);
        sig{ip} = now_; if useCache, save(sigFile, 'sig'); end
    end
    report_(sprintf('4 영상 %d', ip), hit, t0);
end
end

function vw = open_(file)
vw = VideoWriter(file, 'MPEG-4'); vw.FrameRate = 5; vw.Quality = 80; open(vw);
end

function img = frame_(img, R, lines, j)
cols = [20 70 255; 255 130 0; 0 230 60]; sc = [0 150 0; 220 150 0; 210 0 0];
for i = 1:3, img = draw_(img, lines{i}(j, :), cols(i, :)); end
s = R.state(j);
img(1:30, 1:150, :) = repmat(reshape(uint8(sc(s, :)), 1, 1, 3), 30, 150);
img = insertText(img, [4 4], sprintf('%s %.0f', upper(pick_(["Good" "Normal" "Bad"], s)), R.confidence(j)), 'FontSize', 16, 'TextColor', 'white', 'BoxOpacity', 0);
img = insertText(img, [160 4], sprintf('frame %d  score %.0f  srcL %d srcR %d  W %.2f', R.frame(j), R.score_raw(j), R.srcL(j), R.srcR(j), R.W(j)), 'FontSize', 13, 'TextColor', 'white', 'BoxColor', 'black', 'BoxOpacity', 0.6);
end

function report_(name, hit, t0)
how = '계산'; if hit, how = '캐시'; end
fprintf('[%s] %s %.0f초\n', name, how, toc(t0));
end

function s = pick_(a, i), s = char(a(i)); end

function h = md5_(f)
fid = fopen(f, 'r'); b = fread(fid, inf, '*uint8'); fclose(fid);
if endsWith(f, '.m'), s = native2unicode(b', 'UTF-8'); b = unicode2native(regexprep(s, '(?m)^%[ \t]*최신화:[^\n]*\n', ''), 'UTF-8')'; end   % '% 최신화:' 줄은 빼고 비교 (날짜만 바꿔도 캐시 유지)
h = md5b_(b);
end

function h = md5b_(b)
md = java.security.MessageDigest.getInstance('MD5'); h = reshape(dec2hex(typecast(md.digest(b), 'uint8'))', 1, []);
end

function img = draw_(img, p, col)                          % 지면 3차식 → 카메라 화면 (높이 1.1 m, 피치 0.6도)
if any(isnan(p)), return; end
X = (2.35:0.02:7)'; Y = p(1) + p(2) * X + p(3) * X .^ 2 + p(4) * X .^ 3;
pit = 0.6 * pi / 180; z = X * cos(pit) + 1.1 * sin(pit);
u = round(331.5627 + 516.9537 * (-Y ./ z)); v = round(191.5408 + 516.8018 * ((-X * sin(pit) + 1.1 * cos(pit)) ./ z));
[h, w, ~] = size(img);
for t = 1:numel(u)
    if u(t) > 2 && u(t) < w - 1 && v(t) > 2 && v(t) < h - 1
        img(v(t) + (-1:1), u(t) + (-1:1), :) = repmat(reshape(uint8(col), 1, 1, 3), 3, 3);
    end
end
end
