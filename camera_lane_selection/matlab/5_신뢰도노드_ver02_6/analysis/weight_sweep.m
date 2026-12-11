function weight_sweep()
%WEIGHT_SWEEP  선이 보일 때의 "과거 비중" 을 바꿔 가며 직선 · 곡선 구간의 선 품질을 따로 잼 (3.5 m 판, 모델은 고치지 않음)
%   위치(C0) 과거 비중 0 ~ 0.9 · 모양(C1~C3, 셋 다 같은 값) 과거 비중 0 ~ 0.9 · 직선/곡선에 위치 비중을 다르게 준 9가지
%   지금 값: 직선 · 곡선 공통으로 위치 0.4, 모양 0.4 0.7 0.8. 안 보일 때(L · V_L) 값은 그대로
%   직선/곡선 = 노드의 road_mode. 결과: 결과/weight_cache/*.mat (있으면 다시 계산 안 함) · 결과/weight_sweep.csv
HERE = fileparts(mfilename('fullpath')); H = fileparts(HERE); RES = fullfile(HERE, '결과'); CD = fullfile(RES, 'weight_cache');
if ~isfolder(CD), mkdir(CD); end
addpath(H);
T = sortrows(readtable(fullfile(H, 'out', 'inputs.csv'), 'Encoding', 'UTF-8'), 'frame');
src = [T.srcL, T.srcR]; raw = {T{:, {'tl0','tl1','tl2','tl3'}}, T{:, {'tr0','tr1','tr2','tr3'}}};
NOW0 = 0.4; NOWS = [0.4 0.7 0.8];

C = {};   % {종류, 직선 C0, 곡선 C0, 모양(직선=곡선)}
for p = 0:0.1:0.9, C(end+1, :) = {"위치", p, p, NOWS}; end %#ok<AGROW>
for p = 0:0.1:0.9, C(end+1, :) = {"모양", NOW0, NOW0, [p p p]}; end %#ok<AGROW>
for a = [0.2 0.4 0.6], for b = [0.2 0.4 0.6], C(end+1, :) = {"직선곡선", a, b, NOWS}; end, end %#ok<AGROW>

% ---- 지금 값이 모델 출력과 같은지 확인
M = load(fullfile(RES, 'backup_가중치_적용전', 'cache', '모델3개_출력_cache_T7_fcd1223.mat'), 'R');
base = run_(NOW0, NOW0, NOWS, CD); bad = 0;
for i = 1:15, x = base{i}; y = M.R{2}{i}; bad = bad + nnz(~(abs(x - y) <= 1e-9 | (isnan(x) & isnan(y)))); end
fprintf('CHECK 지금 값: 모델 출력과 다른 값 %d개\n', bad);
assert(bad == 0, '모델과 다르므로 중단');
road = base{15}; NM = ["직선" "곡선"];
fprintf('CHECK 직선 %d프레임 · 곡선 %d프레임\n', nnz(road == 0), nnz(road == 1));

rows = [];
for c = 1:size(C, 1)
    R = run_(C{c, 2}, C{c, 3}, C{c, 4}, CD);
    v = struct('kind', C{c, 1}, 'c0_straight', C{c, 2}, 'c0_curve', C{c, 3}, 'shape', C{c, 4}(1), 'bad', nnz(R{6} == 3), 'good', nnz(R{6} == 1));
    for s = 1:2
        seg = road == s - 1; en = ["st" "cv"];
        for x = [3.5 8]
            tag = sprintf('%s_%02d', en(s), round(x * 10));
            E = []; J = [];
            for k = 1:2
                y = at(R{k}, x); r = at(raw{k}, x);
                m = seg & src(:, k) == 1; E = [E; abs(y(m) - r(m))]; %#ok<AGROW>
                d2 = abs(y(3:end) - 2 * y(2:end-1) + y(1:end-2)); J = [J; d2(seg(2:end-1))]; %#ok<AGROW>
            end
            v.("err_" + tag) = mean(E(isfinite(E)));          % T7 실측선과의 차이 [m] (뒤처짐)
            v.("jit_" + tag) = mean(J(isfinite(J)));          % 흔들림: 프레임 간 변화가 바뀌는 크기 [m]
        end
    end
    rows = [rows; v]; %#ok<AGROW>
    fprintf('완료 %s 직선 %.1f 곡선 %.1f 모양 %.1f\n', C{c, 1}, C{c, 2}, C{c, 3}, C{c, 4}(1));
end
writetable(struct2table(rows), fullfile(RES, 'weight_sweep.csv'), 'Encoding', 'UTF-8');
end

function R = run_(a, b, sh, CD)
f = fullfile(CD, sprintf('w_%02d_%02d_%02d%02d%02d.mat', round(10 * [a b sh])));
if isfile(f), S = load(f, 'R'); R = S.R; return, end
o = struct('score', {cell(0, 2)}, 'geoOff', [], 'past', struct('c0', [a b], 'shape', [sh; sh]));
R = node_replay(3.5, false, o);
save(f, 'R');
end

function y = at(p, x)
y = p(:, 1) + x * p(:, 2) + x^2 * p(:, 3) + x^3 * p(:, 4);
end
