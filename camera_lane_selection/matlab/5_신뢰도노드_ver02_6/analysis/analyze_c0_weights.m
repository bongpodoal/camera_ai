function T = analyze_c0_weights()
%ANALYZE_C0_WEIGHTS  C0 가중치 시험 결과(결과/c0w_*.mat, sweep_c0_weights 가 만듦)를 직선 · 곡선 · 차선 없음 구간별로 비교
%   두 가지를 따로 바꿈:  [A] 보일 때(H · V_H) 과거 비중 0.1 ~ 0.6   [B] 안 보일 때(L · V_L) 과거 비중 0.4 ~ 0.9   (확정: 보일 때 0.4, 안 보일 때 0.6)
%   구간은 확정판 결과(앞3p5_node_cache.mat)로 정함 (analyze_segments 와 같은 규칙). 선 위치는 3.5 m 앞 값.
%   표: 결과/C0가중치_구간별.csv
HERE = fileparts(mfilename('fullpath')); OUT = fullfile(HERE, '결과');
D = fullfile(fileparts(HERE), 'out');
Q = load(fullfile(OUT, '앞3p5_node_cache.mat'), 'R', 'lines'); R = Q.R;
In = readtable(fullfile(D, 'inputs.csv'), 'Encoding', 'UTF-8'); N = height(In); FPS = 5;
at = @(c) c(:, 1) + 3.5 * c(:, 2) + 3.5^2 * c(:, 3) + 3.5^3 * c(:, 4);
rawL = at(In{:, {'tl0','tl1','tl2','tl3'}}); rawR = at(In{:, {'tr0','tr1','tr2','tr3'}});
seg = 1 + (R.road_mode == 1); noSee = R.srcL ~= 1 & R.srcR ~= 1; d = diff([0; noSee; 0]); a = find(d == 1); b = find(d == -1) - 1;
for k = 1:numel(a), if b(k) - a(k) + 1 >= FPS, seg(a(k):b(k)) = 3; end, end
NAME = ["직선" "곡선" "차선 없음"];
F = dir(fullfile(OUT, 'c0w_*.mat')); rows = {};
for i = 1:numel(F)
    r = load(fullfile(F(i).folder, F(i).name)); L = at(r.left); Rr = at(r.right); pc1 = r.path(:, 3 - 1);
    isBase = abs(r.pv - 0.4) < 1e-9 && abs(r.pu - 0.6) < 1e-9;
    if isBase
        assert(isequaln(r.state, R.state) && max(abs(r.path(:, 1) - Q.lines{3}(:, 1))) < 1e-9, '확정값 재현 실패');
    end
    for s = 1:3
        m = seg == s; mn = [m(2:end) & m(1:end-1); false];                 % 다음 프레임과 같은 구간
        dl = [abs(diff(L)); NaN]; dr = [abs(diff(Rr)); NaN]; dj = [dl(mn); dr(mn)]; dj = dj(~isnan(dj));
        ok1 = m & R.srcL == 1 & ~isnan(L); ok2 = m & R.srcR == 1 & ~isnan(Rr);
        er = [abs(L(ok1) - rawL(ok1)); abs(Rr(ok2) - rawR(ok2))];
        dp = [abs(diff(r.path(:, 1))); NaN]; dp = dp(mn & ~isnan(dp));
        c1 = r.path(m, 2); c1 = c1(~isnan(c1));
        rows(end+1, :) = {r.pv, r.pu, NAME(s), pc_(dj, 95), sum(dj > 0.3), mean(er), pc_(dp, 95), 100 * mean(abs(c1) > 0.35), ...
            100 * mean(r.state(m) == 1), 100 * mean(r.state(m) == 2), 100 * mean(r.state(m) == 3), 100 * mean(~isnan(L(m)) & ~isnan(Rr(m)))}; %#ok<AGROW>
    end
end
T = cell2table(rows, 'VariableNames', {'보일때_과거', '안보일때_과거', '구간', '선변화95_m', '선튐_횟수', '실측과_평균차이_m', '경로C0변화95_m', '경로C1_0p35초과_퍼센트', 'Good', 'Normal', 'Bad', '좌우_선있음_퍼센트'});
T = sortrows(T, {'구간', '보일때_과거', '안보일때_과거'}); writetable(T, fullfile(OUT, 'C0가중치_구간별.csv'), 'Encoding', 'UTF-8');
for s = 1:3
    fprintf('\n=== %s (%d프레임) ===\n', NAME(s), sum(seg == s));
    A = T(T.("구간") == NAME(s), :); A = A(abs(A.("안보일때_과거") - 0.6) < 1e-9, :); fprintf('[A] 보일 때 과거 비중을 바꿈 (안 보일 때 0.6)\n'); disp(A(:, [1 4:12]));
    B = T(T.("구간") == NAME(s), :); B = B(abs(B.("보일때_과거") - 0.4) < 1e-9, :); fprintf('[B] 안 보일 때 과거 비중을 바꿈 (보일 때 0.4)\n'); disp(B(:, [2 4:12]));
end
end
function p = pc_(x, q), x = sort(x(~isnan(x))); if isempty(x), p = NaN; else, p = x(max(1, ceil(q / 100 * numel(x)))); end, end
