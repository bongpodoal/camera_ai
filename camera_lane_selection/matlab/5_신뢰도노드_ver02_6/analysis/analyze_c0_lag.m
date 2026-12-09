function T = analyze_c0_lag()
%ANALYZE_C0_LAG  보일 때 과거 비중별로 후처리 선이 T7 실측을 몇 초 늦게 따라가는지 (지연 시간) 잼
%   결과/c0w_*.mat 중 [A] 보일 때 과거 비중 0.1~0.6 (안 보일 때 0.6) 를 씀. 선 위치는 3.5 m 앞 값
%   방법(2026-12-09 수정): 후처리(k) 를 실측(k), 실측(k-1), ... 실측(k-4) 의 가중합으로 최소제곱 회귀 (FIR, 절편 없음).
%     지연 = 가중치의 무게중심 Σ j·w(j) / Σ w(j)  (프레임, 1 프레임 = 0.2 초).  가중치 합 Σ w 도 같이 냄 (1 에 가까워야 함). 실측과_RMSE = 같은 프레임 실측과의 제곱평균제곱근 차이
%   이전 방식(실측을 소수 프레임만큼 보간해 오차가 가장 작은 지연 찾기)은 보간이 실측 잡음을 평균 내 소수 지연이 유리하게 나오고
%   직선 구간에서 0.2 초로 튀어서 버림.
%   구간: (1) 곡선 진입 = 곡선 판정이 켜진 10프레임 전 ~ 20프레임 후, (2) 곡선 전체, (3) 직선 전체. 5프레임 연속 실측이 있는 점만 씀 (좌우 합침)
HERE = fileparts(mfilename('fullpath')); OUT = fullfile(HERE, '결과'); FPS = 5; NL = 5;
D = fullfile(fileparts(HERE), 'out');
Q = load(fullfile(OUT, '앞3p5_node_cache.mat'), 'R'); R = Q.R; N = height(R);
In = readtable(fullfile(D, 'inputs.csv'), 'Encoding', 'UTF-8');
at = @(c) c(:, 1) + 3.5 * c(:, 2) + 3.5^2 * c(:, 3) + 3.5^3 * c(:, 4);
raw = {at(In{:, {'tl0','tl1','tl2','tl3'}}), at(In{:, {'tr0','tr1','tr2','tr3'}})}; src = {R.srcL, R.srcR};
for s = 1:2, raw{s}(src{s} ~= 1) = NaN; end
seg = 1 + (R.road_mode == 1); noSee = R.srcL ~= 1 & R.srcR ~= 1; d = diff([0; noSee; 0]); a = find(d == 1); b = find(d == -1) - 1;
for k = 1:numel(a), if b(k) - a(k) + 1 >= FPS, seg(a(k):b(k)) = 3; end, end
on = find(diff([0; R.road_mode == 1]) == 1); entry = false(N, 1);
for k = 1:numel(on), entry(max(1, on(k) - 10):min(N, on(k) + 20)) = true; end
sets = {entry & seg ~= 3, "곡선 진입"; seg == 2, "곡선 전체"; seg == 1, "직선 전체"};
F = dir(fullfile(OUT, 'c0w_*.mat')); rows = {}; Wt = zeros(0, NL);
for i = 1:numel(F)
    r = load(fullfile(F(i).folder, F(i).name)); if abs(r.pu - 0.6) > 1e-9, continue; end
    post = {at(r.left), at(r.right)};
    for q = 1:size(sets, 1)
        X = zeros(0, NL); y = zeros(0, 1);
        for s = 1:2
            idx = find(sets{q, 1}); idx = idx(idx >= NL);
            x = zeros(numel(idx), NL); for j = 0:NL-1, x(:, j + 1) = raw{s}(idx - j); end
            ok = all(~isnan(x), 2) & ~isnan(post{s}(idx)); X = [X; x(ok, :)]; y = [y; post{s}(idx(ok))]; %#ok<AGROW>
        end
        w = X \ y; Wt(end+1, :) = w.'; tau = sum((0:NL-1)' .* w) / sum(w);
        rows(end+1, :) = {r.pv, sets{q, 2}, tau / FPS, tau, sum(w), sqrt(mean((y - X(:, 1)) .^ 2)) * 100, sqrt(mean((y - X * w) .^ 2)) * 100, size(X, 1)}; %#ok<AGROW>
    end
end
T = cell2table(rows, 'VariableNames', {'보일때_과거', '구간', '지연_초', '지연_프레임', '가중치합', '실측과_RMSE_cm', '회귀_RMSE_cm', '점수'});
T = sortrows(T, {'구간', '보일때_과거'}); writetable(T, fullfile(OUT, 'C0가중치_지연시간.csv'), 'Encoding', 'UTF-8');
T0 = T; [~, o] = sortrows(cell2table(rows(:, 1:2)), [2 1]); Wt = Wt(o, :); T = T0; save(fullfile(OUT, 'C0가중치_지연시간.mat'), 'T', 'Wt');   % 그래프(plot_c0_lag)용: Wt = 표와 같은 줄 순서의 회귀 가중치
fprintf('곡선 진입 횟수 %d\n', numel(on)); format short g; disp(T);
end
