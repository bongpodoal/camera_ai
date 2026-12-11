function x0_sweep(list)
%X0_SWEEP  "몇 m 앞 기준으로 후처리하는가" (x0) 를 바꿔 가며 표준영상 전체를 계산함. 모델은 고치지 않음
%   lane_node_codegen_3p5.slx 안의 MATLAB Function 코드를 그대로 꺼내고, 3.5 자리만 x0 로 바꿔 한 프레임씩 부름
%   (계산은 node_replay.m)
%   x0 = 3.5 결과가 모델 출력(15개)과 같은지 먼저 확인하고, 다르면 멈춤
%   결과: 결과/x0_sweep_cache/x0_XXX.mat (x0 하나에 파일 하나, 있으면 다시 계산하지 않음) · 결과/x0_sweep.csv
%   list: 계산할 x0 [m] (기본 0.5:0.1:7.0)
if nargin < 1, list = 0.5:0.1:7.0; end
list = round(list * 10) / 10;
HERE = fileparts(mfilename('fullpath')); H = fileparts(HERE);
RES = fullfile(HERE, '결과'); CD = fullfile(RES, 'x0_sweep_cache');
if ~isfolder(CD), mkdir(CD); end
addpath(H);

% ---- 입력
I = read_inputs(fullfile(H, 'out', 'inputs.csv'));
d = dir(fullfile(H, 'out', 'inputs.csv'));
% ---- 3.5 m 에서 모델 출력과 같은지 확인
ref = '모델3개_출력_cache_T7_fcd1223.mat';   % 지금 T7 (팀원 fcd1223) 로 모델을 돌려 둔 출력
M = load(fullfile(RES, ref), 'R');
[A, code] = node_replay(3.5);
key = {code, d.bytes, d.datenum};
bad = zeros(1, 15);
for i = 1:15
    a = A{i}; b = M.R{2}{i};
    bad(i) = nnz(~(abs(a - b) <= 1e-9 | (isnan(a) & isnan(b))));
end
fprintf('CHECK 3.5 m: 모델 출력(%s)과 다른 값 %d개  [%s]\n', ref, sum(bad), num2str(bad));
assert(sum(bad) == 0, '모델과 다르므로 중단');

% ---- 훑기
for x0 = list
    f = fullfile(CD, sprintf('x0_%03d.mat', round(x0 * 10)));
    if isfile(f)
        C = load(f, 'key');
        if isequaln(C.key, key), continue; end
    end
    tic;
    if x0 == 3.5, R = A; else, R = node_replay(x0); end
    save(f, 'R', 'x0', 'key');
    fprintf('x0 = %.1f m 완료 (%.0f s)\n', x0, toc);
end

% ---- 지표 (선의 튐은 x0 와 무관하게 늘 같은 거리에서 잼)
rows = [];
gave = [ismember(I.srcL, [1 2]), ismember(I.srcR, [1 2])];
src = [I.srcL, I.srcR]; raw = {I.tl, I.tr};
for x0 = list
    C = load(fullfile(CD, sprintf('x0_%03d.mat', round(x0 * 10))), 'R'); R = C.R;
    st = R{6};
    v = struct('x0', x0, 'good', nnz(st == 1), 'normal', nnz(st == 2), 'bad', nnz(st == 3), ...
        'bad_entry', nnz(diff([1; st == 3]) == 1), 'lc_entry', nnz(R{9} == 8), 'confidence_mean', mean(R{7}), ...
        'path_ok', nnz(R{5} == 1), 'path_c1_over035', nnz(abs(R{4}(:, 2)) > 0.35));
    for p = [0 35 50]
        xx = p / 10;
        v.(sprintf('jump_lr_%02d', p)) = nnz(abs(diff(at(R{1}, xx))) > 0.3) + nnz(abs(diff(at(R{2}, xx))) > 0.3);
        v.(sprintf('jump_center_%02d', p)) = nnz(abs(diff(at(R{3}, xx))) > 0.3);
    end
    % 가려졌던 선이 다시 실측될 때, 직전 프레임에 그려 둔 가상선과의 거리 (반대쪽은 계속 보였던 경우)
    for p = [0 35]
        xx = p / 10; E = [];
        for s = 1:2
            o = 3 - s; was = at(R{s}, xx); now = at(raw{s}, xx);
            k = find(src(2:end, s) == 1 & ~gave(1:end-1, s) & gave(1:end-1, o)) + 1;
            E = [E; abs(was(k - 1) - now(k))]; %#ok<AGROW>
        end
        E = E(isfinite(E));
        v.(sprintf('reappear_n_%02d', p)) = numel(E);
        v.(sprintf('reappear_med_%02d', p)) = median(E);
        v.(sprintf('reappear_over03_%02d', p)) = 100 * mean(E > 0.3);
    end
    rows = [rows; v]; %#ok<AGROW>
end
T = struct2table(rows);
writetable(T, fullfile(RES, 'x0_sweep.csv'), 'Encoding', 'UTF-8');
disp(T(:, {'x0', 'good', 'normal', 'bad', 'bad_entry', 'lc_entry', 'jump_lr_00', 'jump_lr_35', 'path_c1_over035', 'reappear_med_35'}));
end

function I = read_inputs(fn)
T = sortrows(readtable(fn, 'Encoding', 'UTF-8'), 'frame');
N = height(T); col = @(p) T{:, cellstr(p)};
P = zeros(8, 4, N); X = zeros(8, 2, N); C = zeros(8, N);
for k = 0:7
    P(k+1, :, :) = col("p" + k + "_" + (0:3)).'; X(k+1, :, :) = col("xr" + k + ["_min" "_max"]).'; C(k+1, :) = T.("conf" + k).';
end
I = struct('valid', double(T.valid == 1), 'frame', T.frame, 'srcL', T.srcL, 'srcR', T.srcR, ...
    'tl', col("tl" + (0:3)), 'tr', col("tr" + (0:3)), 'W', T.W, 'nCand', T.n_cand, 'candP', P, 'candXr', X, 'candConf', C);
end

function y = at(p, x)
y = p(:, 1) + x * p(:, 2) + x^2 * p(:, 3) + x^3 * p(:, 4);
end

