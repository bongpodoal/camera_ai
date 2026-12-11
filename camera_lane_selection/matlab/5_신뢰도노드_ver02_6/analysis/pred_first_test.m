function pred_first_test()
%PRED_FIRST_TEST  "추정선을 가상선보다 먼저 쓰기" 를 표준영상에 시험. 현재 판(0 m)과 3.5 m 판 각각 지금 / 시험 비교
%   모델은 고치지 않음 (node_replay). 먼저 지금 규칙 결과가 모델 출력과 같은지 확인
%   결과: 결과/pred_first_cache.mat · 그래프 1개 (1000~1060 프레임의 왼쪽 선)
HERE = fileparts(mfilename('fullpath')); H = fileparts(HERE); RES = fullfile(HERE, '결과');
M = load(fullfile(RES, '모델3개_출력_cache_T7_fcd1223.mat'), 'R');
T = sortrows(readtable(fullfile(H, 'out', 'inputs.csv'), 'Encoding', 'UTF-8'), 'frame');
fr = T.frame; src = [T.srcL, T.srcR]; raw = {T{:, {'tl0','tl1','tl2','tl3'}}, T{:, {'tr0','tr1','tr2','tr3'}}};
X0 = [0 3.5]; name = ["현재 판(0 m)" "3.5 m 판"]; Z = cell(2, 2);
for q = 1:2
    for v = 1:2, Z{q, v} = node_replay(X0(q), v == 2); end
    bad = 0;
    for i = 1:15, a = Z{q, 1}{i}; b = M.R{q}{i}; bad = bad + nnz(~(abs(a - b) <= 1e-9 | (isnan(a) & isnan(b)))); end
    fprintf('CHECK %s: 모델 출력과 다른 값 %d개\n', name(q), bad);
    assert(bad == 0, '모델과 다르므로 중단');
end
save(fullfile(RES, 'pred_first_cache.mat'), 'Z');

lab = [742 779 1029 4244 5065 5689]; win = [717 767; 755 810; 1004 1055; 4219 4275; 5040 5090; 5662 5716];
nm = ["지금" "시험"];
for q = 1:2
    fprintf('\n=== %s ===\n', name(q));
    for v = 1:2
        r = Z{q, v}; st = r{6};
        j = @(x) nnz(abs(diff(at(r{1}, x))) > 0.3) + nnz(abs(diff(at(r{2}, x))) > 0.3);
        fprintf('%s | Good %d Normal %d Bad %d | Bad 진입 %d (차선변경 %d · 방향 %d · 차선없음 %d) | 0.3 m 튐 0m %d · 3.5m %d | 좌우 모두 있음 %d | 경로 정상 %d\n', ...
            nm(v), nnz(st == 1), nnz(st == 2), nnz(st == 3), nnz(diff([1; st == 3]) == 1), nnz(r{9} == 8), nnz(r{9} == 7), nnz(r{9} == 9), ...
            j(0), j(3.5), nnz(isfinite(r{1}(:, 1)) & isfinite(r{2}(:, 1))), nnz(r{5} == 1));
        fprintf('   차선변경 판정 프레임:'); fprintf(' %d', fr(r{9} == 8)); fprintf('\n');
        fprintf('   확인한 장면:');
        for k = 1:numel(lab)
            f = fr(r{9} == 8 & fr >= win(k, 1) & fr <= win(k, 2));
            if isempty(f), fprintf(' %d=없음', lab(k)); else, fprintf(' %d=판정(%d)', lab(k), f(1)); end
        end
        fprintf('   (5689 만 실제 변경)\n');
        % 추정 구간이 끝나고 다시 실측될 때: 직전에 그려 둔 선과 새 실측선의 거리
        for p = [3.5 8]
            E = [];
            for s = 1:2
                k = find(src(2:end, s) == 1 & src(1:end-1, s) == 2) + 1;
                was = at(r{s}, p); now = at(raw{s}, p);
                E = [E; abs(was(k - 1) - now(k))]; %#ok<AGROW>
            end
            E = E(isfinite(E));
            fprintf('   추정 → 실측 전환 %d번, %.1f m 앞 오차: 중앙값 %.2f · 90%% %.2f · 0.3 m 초과 %.0f%%\n', numel(E), p, median(E), prctile(E, 90), 100 * mean(E > 0.3));
        end
    end
    d = Z{q, 2}{6} - Z{q, 1}{6};
    dl = false(numel(fr), 1);
    for i = 1:2, a = Z{q, 1}{i}; b = Z{q, 2}{i}; dl = dl | any(abs(a - b) > 1e-9 | xor(isnan(a), isnan(b)), 2); end
    fprintf('선이 달라진 프레임 %d · 상태가 달라진 프레임 %d (좋아짐 %d · 나빠짐 %d)\n', nnz(dl), nnz(d), nnz(d < 0), nnz(d > 0));
end

% ---- 1029 장면 그래프 (3.5 m 판)
delete(findall(0, 'Type', 'figure', 'Name', '추정선 먼저 시험'));
f = figure('Name', '추정선 먼저 시험', 'NumberTitle', 'off', 'Color', 'w', 'Position', [100 80 1000 700]);
tl = tiledlayout(f, 2, 1, 'TileSpacing', 'compact', 'Padding', 'compact');
title(tl, '1029 장면 왼쪽 선 위치 (3.5 m 판)');
k = fr >= 1015 & fr <= 1050;
for p = [3.5 8]
    ax = nexttile(tl); hold(ax, 'on'); grid(ax, 'on');
    plot(ax, fr(k), at(raw{1}(k, :), p), 'k--', 'LineWidth', 1.5);
    plot(ax, fr(k), at(Z{2, 1}{1}(k, :), p), 'LineWidth', 1.8);
    plot(ax, fr(k), at(Z{2, 2}{1}(k, :), p), 'LineWidth', 1.8);
    xline(ax, 1028, ':', 'T7 추정 시작', 'HandleVisibility', 'off'); xline(ax, 1033, ':', 'T7 가상 시작', 'HandleVisibility', 'off');
    legend(ax, {'T7', '지금', '추정선 먼저'}, 'Location', 'northwest', 'AutoUpdate', 'off');
    title(ax, sprintf('%.1f m 앞', p)); ylabel(ax, '왼쪽 선 위치 [m]'); xlabel(ax, '프레임');
end
end

function y = at(p, x)
y = p(:, 1) + x * p(:, 2) + x^2 * p(:, 3) + x^3 * p(:, 4);
end
