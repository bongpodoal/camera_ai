function weight_combo()
%WEIGHT_COMBO  직선 · 곡선에 과거 비중을 따로 준 후보를 비교 (3.5 m 판, 모델은 고치지 않음)
%   결과: 결과/weight_combo.csv · 계산 캐시 결과/weight_cache/combo_*.mat
HERE = fileparts(mfilename('fullpath')); H = fileparts(HERE); RES = fullfile(HERE, '결과'); CD = fullfile(RES, 'weight_cache');
addpath(H);
T = sortrows(readtable(fullfile(H, 'out', 'inputs.csv'), 'Encoding', 'UTF-8'), 'frame'); fr = T.frame;
src = [T.srcL, T.srcR]; raw = {T{:, {'tl0','tl1','tl2','tl3'}}, T{:, {'tr0','tr1','tr2','tr3'}}};
now = [0.4 0.7 0.8];
% 이름 · 위치 [직선 곡선] · 직선 모양 · 곡선 모양
C = {'지금',                    [0.4 0.4], now,           now
     'A 위치만 (0.4/0.2)',      [0.4 0.2], now,           now
     'B A+곡선 모양 0.5',       [0.4 0.2], now,           [0.5 0.5 0.5]
     'C A+곡선 모양 0.3',       [0.4 0.2], now,           [0.3 0.3 0.3]
     'D A+모양 직선0.4/곡선0.3', [0.4 0.2], [0.4 0.4 0.4], [0.3 0.3 0.3]};
M = load(fullfile(RES, 'backup_가중치_적용전', 'cache', '모델3개_출력_cache_T7_fcd1223.mat'), 'R');
ref = cell(2, 2); X = [3.5 8];
for j = 1:2, for k = 1:2, ref{j, k} = reference(at(raw{k}, X(j)), src(:, k), 5); end, end
rows = []; road = [];
for c = 1:size(C, 1)
    f = fullfile(CD, sprintf('combo_%d.mat', c));
    o = struct('score', {cell(0, 2)}, 'geoOff', [], 'past', struct('c0', C{c, 2}, 'shape', [C{c, 3}; C{c, 4}]));
    if isfile(f), S = load(f, 'R', 'o'); end
    if isfile(f) && isequal(S.o, o), R = S.R; else, R = node_replay(3.5, false, o); save(f, 'R', 'o'); end
    if c == 1
        bad = 0; for i = 1:15, x = R{i}; y = M.R{2}{i}; bad = bad + nnz(~(abs(x - y) <= 1e-9 | (isnan(x) & isnan(y)))); end
        fprintf('CHECK 지금 값: 모델 출력과 다른 값 %d개\n', bad); assert(bad == 0);
        road = R{15};
    end
    v = struct('name', string(C{c, 1}), 'good', nnz(R{6} == 1), 'normal', nnz(R{6} == 2), 'bad', nnz(R{6} == 3));
    en = ["st" "cv"]; tg = ["pos" "shape"];
    for j = 1:2
        for s = 1:2
            E = []; N = [];
            for k = 1:2
                e = abs(at(R{k}, X(j)) - ref{j, k}); m = road == s - 1 & isfinite(ref{j, k}) & isfinite(e); E = [E; e(m)]; %#ok<AGROW>
            end
            v.(tg(j) + "_" + en(s)) = 100 * mean(E <= 0.05);
        end
    end
    lc = fr(R{9} == 8);
    v.lc_n = numel(lc);
    v.false_known = strjoin(string([742 779 1029 4244 5065]), ' '); hit = [];
    W = [717 767; 755 810; 1004 1055; 4219 4275; 5040 5090]; nm = [742 779 1029 4244 5065];
    for k = 1:5, if any(lc >= W(k, 1) & lc <= W(k, 2)), hit(end+1) = nm(k); end, end %#ok<AGROW>
    v.false_known = string(strjoin(string(hit), ' '));
    t = lc(lc >= 5662 & lc <= 5716); v.true_first = NaN; if ~isempty(t), v.true_first = t(1); end
    rows = [rows; v]; %#ok<AGROW>
    fprintf('ROW %s | Good %d Normal %d Bad %d | 위치 직선 %.1f 곡선 %.1f | 모양 직선 %.1f 곡선 %.1f | 차선변경 %d, 오판(확인) [%s], 실제 첫 판정 %d\n', ...
        v.name, v.good, v.normal, v.bad, v.pos_st, v.pos_cv, v.shape_st, v.shape_cv, v.lc_n, v.false_known, v.true_first);
end
writetable(struct2table(rows), fullfile(RES, 'weight_combo.csv'), 'Encoding', 'UTF-8');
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
