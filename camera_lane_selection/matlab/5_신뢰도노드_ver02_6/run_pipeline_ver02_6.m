function R = run_pipeline_ver02_6(nMax, makeVideo)
%RUN_PIPELINE_VER02_6  표준영상 → 앞단(../1_m파일 최신본) → 신뢰도 노드(lane_node_ver02_6.slx) 를 이어서 실행
%   앞단: lane_perception('prob') → lane_cand('run') → lane_std_core (속도 1.0 m/s · 요 0 · 0.2 s, 팀 적용영상과 같은 값)
%   결과는 out/ 에 저장: inputs.csv(노드 입력 11개) · result.csv(상태·점수) · state_1.mp4, state_2.mp4
%   run_pipeline_ver02_6          전체 7,301프레임 + 영상
%   run_pipeline_ver02_6(50)      앞 50프레임만 (시험, 캐시 안 씀)
%   run_pipeline_ver02_6(inf, 0)  영상 없이
if nargin < 1 || isempty(nMax), nMax = inf; end
if nargin < 2, makeVideo = true; end
HERE = fileparts(mfilename('fullpath')); MDIR = fullfile(fileparts(HERE), '1_m파일');
VDIR = fullfile(fileparts(fileparts(fileparts(HERE))), '표준영상');
OUT = fullfile(HERE, 'out'); if ~isfolder(OUT), mkdir(OUT); end
addpath(HERE, MDIR);
parts = {'표준데이터_20261204_0801_교내1바퀴_1of2_000100-003750_5fps.mp4', 100; ...
         '표준데이터_20261204_0801_교내1바퀴_2of2_003751-007400_5fps.mp4', 3751};

% ---- 1. 앞단: 후보(P2) 는 캐시, T7(P3) 은 매번 다시
key = [md5_(fullfile(MDIR, 'lane_perception.m')) md5_(fullfile(MDIR, 'lane_cand.m'))];
cacheFile = fullfile(OUT, 'cand_cache.mat'); C = [];
if isinf(nMax) && isfile(cacheFile), C = load(cacheFile); if ~strcmp(C.key, key), C = []; end, end
if isempty(C)
    clear lane_cand
    C = struct('key', key, 'frame', [], 'n', [], 'P', zeros(0, 32), 'Xr', zeros(0, 16), 'C', zeros(0, 8));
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
    if isinf(nMax), save(cacheFile, '-struct', 'C'); end
end
N = numel(C.frame); A = zeros(N, 13);                       % frame valid srcL srcR tl(4) tr(4) W
clear lane_std_core
for j = 1:N
    P = reshape(C.P(j, :), 4, 8).'; Xr = reshape(C.Xr(j, :), 2, 8).';
    [valid, ~, sL, sR, tl, tr, W] = lane_std_core(C.frame(j), C.n(j), P, Xr, C.C(j, :).', 0.2, 1.0, 0);
    A(j, :) = [C.frame(j) valid sL sR tl(:).' tr(:).' W];
end
names = ["frame" "valid" "srcL" "srcR" "tl" + (0:3) "tr" + (0:3) "W" "n_cand"];
for k = 0:7, names = [names "p" + k + "_" + (0:3)]; end                 %#ok<AGROW>
for k = 0:7, names = [names "xr" + k + ["_min" "_max"]]; end            %#ok<AGROW>
names = [names "conf" + (0:7)];
writetable(array2table([A C.n C.P C.Xr C.C], 'VariableNames', cellstr(names)), fullfile(OUT, 'inputs.csv'), 'Encoding', 'UTF-8');

% ---- 2. 신뢰도 노드
old = cd(OUT); back = onCleanup(@() cd(old));              % Simulink 캐시도 out/ 에 생기게
mdl = 'lane_node_ver02_6'; if bdIsLoaded(mdl), close_system(mdl, 0); end
load_system(fullfile(HERE, [mdl '.slx']));
init_lane_node_ver02_6('out/inputs.csv');
set_param(mdl, 'InitFcn', '');                             % 녹화 데이터로 덮어쓰지 않게 (저장 안 함)
o = sim(mdl); close_system(mdl, 0);
g = @(nm) double(squeeze(o.get(['out_' nm])));
txt = evalin('base', 'LN_COND_TEXT'); TR = ["" "D1" "D2" "U1" "U2" "HH" "T0" "G0" "G1"];
R = table(A(:, 1), g('state'), g('confidence'), g('score_raw'), reshape(TR(g('transition') + 1), [], 1), txt(g('cond_row')), ...
    C.n, A(:, 3), A(:, 4), A(:, 13), g('road_mode'), g('path_state'), ...
    'VariableNames', {'frame', 'state', 'confidence', 'score_raw', 'transition', 'condition', 'nCand', 'srcL', 'srcR', 'W', 'road_mode', 'path_state'});
writetable(R, fullfile(OUT, 'result.csv'), 'Encoding', 'UTF-8');
for s = 1:3
    fprintf('%s %d (%.1f%%)\n', pick_(["Good" "Normal" "Bad"], s), sum(R.state == s), 100 * mean(R.state == s));
end

% ---- 3. 영상: 후처리된 좌·우(파랑·주황), 경로(초록), 상태
if ~makeVideo, return; end
lines = {g('left'), g('right'), g('path')};
for i = 1:3, if size(lines{i}, 1) ~= N, lines{i} = lines{i}.'; end, end
cols = [20 70 255; 255 130 0; 0 230 60]; sc = [0 150 0; 220 150 0; 210 0 0];
j = 0;
for ip = 1:2
    vr = VideoReader(fullfile(VDIR, parts{ip, 1})); k = 0;
    vw = VideoWriter(fullfile(OUT, sprintf('state_%d.mp4', ip)), 'MPEG-4'); vw.FrameRate = 5; vw.Quality = 80; open(vw);
    while hasFrame(vr) && k < nMax
        img = readFrame(vr); k = k + 1; j = j + 1;
        for i = 1:3, img = draw_(img, lines{i}(j, :), cols(i, :)); end
        s = R.state(j);
        img(1:30, 1:150, :) = repmat(reshape(uint8(sc(s, :)), 1, 1, 3), 30, 150);
        img = insertText(img, [4 4], sprintf('%s %.0f', upper(pick_(["Good" "Normal" "Bad"], s)), R.confidence(j)), 'FontSize', 16, 'TextColor', 'white', 'BoxOpacity', 0);
        img = insertText(img, [160 4], sprintf('frame %d  score %.0f  srcL %d srcR %d  W %.2f', R.frame(j), R.score_raw(j), R.srcL(j), R.srcR(j), R.W(j)), 'FontSize', 13, 'TextColor', 'white', 'BoxColor', 'black', 'BoxOpacity', 0.6);
        writeVideo(vw, img);
    end
    close(vw);
end
end

function s = pick_(a, i), s = char(a(i)); end

function h = md5_(f)
fid = fopen(f, 'r'); b = fread(fid, inf, '*uint8'); fclose(fid);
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
