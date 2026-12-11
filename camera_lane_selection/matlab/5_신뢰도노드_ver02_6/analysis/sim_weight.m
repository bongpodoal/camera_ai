function sim_weight()
%SIM_WEIGHT  보일 때 과거 비중 시험: 직선 C0~C3 = 0.4, 곡선 C0~C3 = 0.3 (3.5 m 판, 표준영상 7,301프레임, 모델은 고치지 않음)
%   지금 = 직선 · 곡선 모두 [0.4 0.4 0.7 0.8]. 결과: 결과/sim_weight_s04_c03.mat  → view_segments(100, 'weight')
HERE = fileparts(mfilename('fullpath')); H = fileparts(HERE); RES = fullfile(HERE, '결과');
addpath(H);
T = sortrows(readtable(fullfile(H, 'out', 'inputs.csv'), 'Encoding', 'UTF-8'), 'frame'); fr = T.frame; N = height(T);
o = struct('score', {cell(0, 2)}, 'geoOff', [], 'past', struct('c0', [0.4 0.3], 'shape', [0.4 0.4 0.4; 0.3 0.3 0.3]));
f = fullfile(RES, 'sim_weight_s04_c03.mat');
S = load(fullfile(RES, 'backup_가중치_적용전', 'cache', '모델3개_출력_cache_T7_fcd1223.mat'), 'R'); now_ = S.R{2};
A = node_replay(3.5, false, o); save(f, 'A', 'o');

src = [T.srcL, T.srcR]; raw = {T{:, {'tl0','tl1','tl2','tl3'}}, T{:, {'tr0','tr1','tr2','tr3'}}};
X = [3.5 5 6.5 8]; road = now_{15}; assert(isequal(road, A{15}));
ref = cell(2, 4); for s = 1:2, for j = 1:4, ref{s, j} = reference(at(raw{s}, X(j)), src(:, s), 5); end, end
name = ["지금" "시험"]; M = {now_, A};
for v = 1:2
    R = M{v};
    for rd = 0:1
        e = [];
        for s = 1:2, for j = 1:4, d = 100 * abs(at(R{s}, X(j)) - ref{s, j}); e = [e; d(road == rd & isfinite(d))]; end, end %#ok<AGROW>
        er(rd + 1) = mean(e); in5(rd + 1) = 100 * mean(e <= 5); %#ok<AGROW>
    end
    lc = fr(R{9} == 8);
    fprintf('SIM %s: 오차 직선 %.2f 곡선 %.2f cm · 5cm 안 %.1f %.1f %% · Good %d Normal %d Bad %d · 차선변경 %d [%s]\n', name(v), er, in5, ...
        nnz(R{6} == 1), nnz(R{6} == 2), nnz(R{6} == 3), numel(lc), strjoin(string(lc), ' '));
end
a = now_{6}; b = A{6};
fprintf('DIFF 판정 다른 프레임 %d · Bad 새로 생김 %d · Bad 없어짐 %d\n', nnz(a ~= b), nnz(a ~= 3 & b == 3), nnz(a == 3 & b ~= 3));
d = diff([false; a ~= b; false]); s0 = find(d == 1); s1 = find(d == -1) - 1; len = s1 - s0 + 1; [~, i] = sort(len, 'descend');
for k = i(1:min(8, end)).'
    fprintf('SEG %d~%d (%d프레임): 지금 %d → 시험 %d (시작 프레임 기준, 1 Good 2 Normal 3 Bad)\n', fr(s0(k)), fr(s1(k)), len(k), a(s0(k)), b(s0(k)));
end
end

function r = reference(y, src, h)
n = numel(y); r = NaN(n, 1); ok = src == 1 & isfinite(y);
for k = find(ok).'
    i = (max(1, k - h):min(n, k + h)).'; i = i(ok(i));
    if nnz(i < k) < 2 || nnz(i > k) < 2 || any(abs(diff(y(i))) > 0.5), continue, end
    p = polyfit(i - k, y(i), 2); r(k) = p(3);
end
end

function y = at(p, x)
y = p(:, 1) + x * p(:, 2) + x^2 * p(:, 3) + x^3 * p(:, 4);
end
