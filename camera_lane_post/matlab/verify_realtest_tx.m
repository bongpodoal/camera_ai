function ok = verify_realtest_tx(outDir, logFile)
% VERIFY_REALTEST_TX  실전 시험: can0 로 실제 전송된 0x320 (candump.log) 이 후처리 출력(post.csv)으로 정한 규칙대로 만들어졌는지 확인한다.
%   각 0x320 프레임을 노드 송신 기록(can_tx.csv)으로 영상 프레임과 짝짓고(realtest_can_frames), 그 프레임의 /lane/post 값으로 can_0x320_pack(MATLAB 기대 바이트)을 만들어 32바이트 전부 비교.
%   짝이 없거나 새 값이 아닌 프레임(시작 전·끝난 뒤·0.5 s 넘게 끊김)은 비활성 기대 바이트와 비교. + CRC(빅엔디안) · Sequence · 간격 · 빠진 프레임.
% 사용: verify_realtest_tx('ros2_ws/out/realtest_300_20261127', '실전테스트_로그_20261127.md')
    here = fileparts(mfilename('fullpath')); if ~isfolder(outDir), outDir = fullfile(here, outDir); end
    if nargin < 2, logFile = ''; end
    F = realtest_can_frames(outDir); P = readtable(fullfile(outDir, 'post.csv')); n = height(F); E = zeros(n, 32, 'uint8');
    for j = 1:n
        i = find(P.frame == F.frame(j) & P.valid == 1, 1);
        if isnan(F.frame(j)) || F.fresh(j) ~= 1 || isempty(i), E(j, :) = can_0x320_pack(false, 0, NaN, nan(1, 4), nan(1, 4), F.seq(j));
        else, E(j, :) = can_0x320_pack(true, P.status(i), P.center_score(i), [P.path0(i) P.path1(i) P.path2(i) P.path3(i)], [P.center0(i) P.center1(i) P.center2(i) P.center3(i)], F.seq(j)); end
    end
    byteBad = nnz(any(F.B ~= E, 2)); seqBreak = nnz(mod(diff(F.seq), 256) ~= 1); iv = diff(F.t) * 1000;
    pf = P.frame(P.valid == 1); miss = setdiff(pf, F.frame(F.fresh == 1)); per = arrayfun(@(f) nnz(F.frame == f & F.fresh == 1), pf);
    ok = byteBad == 0 && all(F.crc_ok) && seqBreak == 0 && isempty(miss);
    msg = sprintf(['이 PC 송신 판정: 0x320 %d프레임 · 32바이트(MATLAB 기대값) 틀림 %d · CRC(03 20) 틀림 %d · Sequence 끊김 %d · /lane/post %d프레임 중 안 나간 것 %d (프레임당 %d~%d번) · ' ...
                   '간격 중앙값 %.2f ms (%.2f~%.2f, 45~55 밖 %d) · Request 2 %d · 짝 없는(시작 전·끝) %d → %s'], n, byteBad, nnz(~F.crc_ok), seqBreak, numel(pf), numel(miss), min(per), max(per), ...
                   median(iv), min(iv), max(iv), nnz(iv < 45 | iv > 55), nnz(F.req == 2), nnz(isnan(F.frame)), pick_(ok, '기대값과 일치', '불일치 있음'));
    fprintf('%s\n', msg);
    if ~isempty(logFile), if ~isfile(logFile), logFile = fullfile(here, logFile); end, fid = fopen(logFile, 'a'); fprintf(fid, '- %s %s\n', char(datetime('now', 'Format', 'yyyy-MM-dd HH:mm:ss')), msg); fclose(fid); end
end

function s = pick_(c, a, b), if c, s = a; else, s = b; end, end
