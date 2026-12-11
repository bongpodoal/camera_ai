function bad_rule_test()
%BAD_RULE_TEST  "방향 어긋남" 판정 기준 두 가지를 각각 표준영상에 시험 (현재 판 0 m · 3.5 m 판). 모델은 고치지 않음
%   A : 경로 방향을 시작점 제한이 걸린 경로 대신 좌우 선의 가운데(center)로 판정 (가운데가 없으면 지금처럼 경로)
%   B : "경로 옆 거리 0.5 m 이상" 을 바로 Bad 에서 빼기 (점수는 그대로) / 기준을 0.6 · 0.7 · 0.8 m 로 높이기
%   A+B : A 와 B(빼기)를 함께
%   결과: 결과/bad_rule_cache.mat
HERE = fileparts(mfilename('fullpath')); H = fileparts(HERE); RES = fullfile(HERE, '결과');
M = load(fullfile(RES, '모델3개_출력_cache_T7_fcd1223.mat'), 'R');
T = sortrows(readtable(fullfile(H, 'out', 'inputs.csv'), 'Encoding', 'UTF-8'), 'frame'); fr = T.frame;
off = struct('score', {cell(0, 2)}, 'geoOff', []);
V = {'지금', off};
a = off; a.score = {'aC0 = abs(path(1)); aC1 = abs(path(2));', ...
    'aC0 = abs(path(1)); if isfinite(center(2)), aC1 = abs(center(2)); else, aC1 = abs(path(2)); end,'};
V(end+1, :) = {'A 가운데 방향', a};
b = off; b.geoOff = [125 126];
V(end+1, :) = {'B 옆거리 빼기', b};
for t = [0.6 0.7 0.8]
    c = off;
    c.score = {'both(true, aC0, 0.0, 0.5, 1, Inf);', sprintf('both(true, aC0, 0.0, %.1f, 1, Inf);', t)
        'both(false, aC0, 0.5, 1.0, 1, 2); both(false, aC0, 0.5, 1.0, 3, Inf);', ...
        sprintf('both(false, aC0, %.1f, 1.0, 1, 2); both(false, aC0, %.1f, 1.0, 3, Inf);', t, t)};
    V(end+1, :) = {sprintf('B 옆거리 %.1f', t), c}; %#ok<AGROW>
end
d = a; d.geoOff = b.geoOff;
V(end+1, :) = {'A+B 합침', d};                      % 7번째 (view_segments 'rule' 이 읽음)
X0 = [0 3.5]; name = ["현재 판(0 m)" "3.5 m 판"];
lab = [742 779 1029 4244 5065 5689]; win = [717 767; 755 810; 1004 1055; 4219 4275; 5040 5090; 5662 5716];
place = [1050 5081 5133 5346 5659]; len = [8 45 28 160 21];
Z = cell(2, size(V, 1));
for q = 1:2
    for v = 1:size(V, 1), Z{q, v} = node_replay(X0(q), false, V{v, 2}); fprintf('계산 %s %s\n', name(q), V{v, 1}); end
    bad = 0;
    for i = 1:15, x = Z{q, 1}{i}; y = M.R{q}{i}; bad = bad + nnz(~(abs(x - y) <= 1e-9 | (isnan(x) & isnan(y)))); end
    fprintf('CHECK %s: 모델 출력과 다른 값 %d개\n', name(q), bad);
    assert(bad == 0, '모델과 다르므로 중단');
end
save(fullfile(RES, 'bad_rule_cache.mat'), 'Z');
for q = 1:2
    fprintf('\n=== %s ===\n', name(q));
    for v = 1:size(V, 1)
        r = Z{q, v}; st = r{6}; tr = r{9};
        on = find(diff([0; st == 3]) == 1);
        g0 = 0; for k = on.', if tr(k) == 7, j = k; while j <= numel(st) && st(j) == 3, g0 = g0 + 1; j = j + 1; end, end, end
        d = st - Z{q, 1}{6};
        fprintf('%s | Good %d Normal %d Bad %d | Bad 진입 %d (방향 %d · 차선변경 %d · 차선없음 %d · 점수 %d) | 방향 Bad 길이 %d | 좋아짐 %d 나빠짐 %d\n', ...
            V{v, 1}, nnz(st == 1), nnz(st == 2), nnz(st == 3), numel(on), nnz(tr(on) == 7), nnz(tr(on) == 8), nnz(tr(on) == 9), nnz(tr(on) == 2), g0, nnz(d < 0), nnz(d > 0));
        fprintf('   확인 장면 차선변경:');
        for k = 1:numel(lab)
            f = fr(tr == 8 & fr >= win(k, 1) & fr <= win(k, 2));
            if ~isempty(f), fprintf(' %d=판정(%d)', lab(k), f(1)); end
        end
        fprintf('\n   방향 Bad 5곳에서 남은 Bad 프레임 (3.5 m 판 기준 구간):');
        for k = 1:5, i = find(fr == place(k)); fprintf(' %d:%d/%d', place(k), nnz(st(i:i+len(k)-1) == 3), len(k)); end
        fprintf(' | 1057 상태 %d\n', st(fr == 1057));
    end
end
end
