function recompute_realtest_post(outDir, outName)
% RECOMPUTE_REALTEST_POST  실전 시험 때 기록된 /lane/state(state.csv)를 지금의 post/lane_post_entry.m 에 다시 넣어 후처리를 다시 계산한다.
%   목적: 후처리 규칙을 바꾼 뒤(예: 2026-11-27 status 'L/L → Bad' 추가) 같은 실전 입력으로 결과가 어떻게 바뀌는지 보기 (칩·CAN 다시 안 돌림).
%   노드와 같은 조건: valid=0 프레임은 부르지 않음, dt = NaN (dt_from_stamp=false → 프레임 번호 차이 × 0.2 s), 속도·헤딩 = NaN (실전 시험에 /ego 없음).
%   결과: <outDir>/<outName> (기본 post_newrule.csv, 열 = 기록된 post.csv 와 같음, proc_ms·t_recv = NaN)
%   확인 출력: status 외 모든 열이 기록된 post.csv 와 같은지 (최대 차이), status 바뀐 프레임 수 (이전 → 새)
% 사용: recompute_realtest_post('ros2_ws/out/realtest_full_20261127')
    here = fileparts(mfilename('fullpath')); addpath(fullfile(here, 'post'));
    if ~isfolder(outDir), outDir = fullfile(here, outDir); end
    if nargin < 2 || isempty(outName), outName = 'post_newrule.csv'; end
    S = readtable(fullfile(outDir, 'state.csv')); P0 = readtable(fullfile(outDir, 'post.csv'));
    N = height(S); R = nan(N, 42);
    clear lane_post_entry
    first = true;
    for i = 1:N
        if S.valid(i) ~= 1
            R(i, :) = [S.sec(i) S.nsec(i) 0 -1 nan(1, 8) 0 0 nan(1, 3) nan(1, 4) 0 NaN 0 nan(1, 8) 0 NaN NaN 0 0 0 0 0 NaN NaN]; continue
        end
        o = lane_post_entry(S.frame(i), NaN, S.srcL(i), S.srcR(i), [S.tl0(i) S.tl1(i) S.tl2(i) S.tl3(i)], [S.tr0(i) S.tr1(i) S.tr2(i) S.tr3(i)], S.W(i), NaN, NaN, first);
        first = false;
        R(i, :) = [S.sec(i) S.nsec(i) 1 S.frame(i) o.left o.right o.statusL o.statusR o.scoreL o.scoreR o.dt o.center o.centerState o.centerScore double(o.centerValid ~= 0) ...
                   o.path o.pathRaw o.pathState o.pathAge o.pathXMax double(o.pathValid ~= 0) o.pathCat double(o.slewed ~= 0) double(o.c0lim ~= 0) o.status NaN NaN];
    end
    nm = P0.Properties.VariableNames;
    fid = fopen(fullfile(outDir, outName), 'w'); fprintf(fid, '%s\n', strjoin(nm, ','));
    fprintf(fid, [strjoin(repmat({'%.17g'}, 1, 42), ',') '\n'], R'); fclose(fid);
    % 기록된 post.csv 와 비교 (프레임으로 짝)
    P1 = readtable(fullfile(outDir, outName)); [~, ia, ib] = intersect(P0.frame(P0.valid == 1), P1.frame(P1.valid == 1));
    A = P0(P0.valid == 1, :); A = A(ia, :); B = P1(P1.valid == 1, :); B = B(ib, :);
    skip = {'sec', 'nsec', 'status', 'proc_ms', 't_recv'}; mx = 0; nanBad = 0; worst = '';
    for k = 1:numel(nm)
        if any(strcmp(nm{k}, skip)), continue, end
        a = A.(nm{k}); b = B.(nm{k}); nb = xor(isnan(a), isnan(b)); nanBad = nanBad + nnz(nb);
        d = max(abs(a(~isnan(a) & ~isnan(b)) - b(~isnan(a) & ~isnan(b))), [], 'omitnan'); if ~isempty(d) && d > mx, mx = d; worst = nm{k}; end
    end
    ch = A.status ~= B.status; sn = {'Good', 'Normal', 'Bad'};
    fprintf('다시 계산: %s (%d프레임)\n', fullfile(outDir, outName), height(B));
    fprintf('  status 외 열: 기록된 post.csv 와 최대 차이 %.3g (%s) · NaN 불일치 %d\n', mx, worst, nanBad);
    fprintf('  status 바뀐 프레임 %d\n', nnz(ch));
    if any(ch)
        pr = unique([A.status(ch) B.status(ch)], 'rows');
        for q = 1:size(pr, 1)
            m = ch & A.status == pr(q, 1) & B.status == pr(q, 2);
            fprintf('    %s → %s : %d프레임 (좌우 상태 %s)\n', sn{pr(q, 1)}, sn{pr(q, 2)}, nnz(m), strjoin(unique(compose('%d/%d', B.status_l(m), B.status_r(m)))', ', '));
        end
    end
    t = [nnz(B.status == 1) nnz(B.status == 2) nnz(B.status == 3)]; t0 = [nnz(A.status == 1) nnz(A.status == 2) nnz(A.status == 3)];
    fprintf('  Good·Normal·Bad: 이전 %d·%d·%d → 새 %d·%d·%d\n', t0, t);
end
