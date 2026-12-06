function ok = verify_can_tx(outDir, saveDir)
% VERIFY_CAN_TX  CAN 송신 검증 판정: 인터페이스에 실제로 나간 0x320 프레임(can.csv)을 MATLAB 기대 바이트(can_0x320_pack)와 비교한다.
%   run_can_test.sh 결과 폴더를 읽는다 (can.csv = 받은 CAN 프레임, can_tx.csv = 노드 송신 기록, post.csv = 노드가 받은 /lane/post).
%   ① 형식: CAN ID 0x320 · 길이 32 · BRS 플래그        ② Sequence: 앞 프레임 +1 (255 다음 0)      ③ CRC8: MATLAB 으로 다시 계산해 Byte 31 과 비교
%   ④ 내용: 각 CAN 프레임이 쓴 /lane/post 로 기대 바이트를 만들어 Byte 0~30 전부 비교 (Sequence 포함)
%   ⑤ 빠짐 없음: 받은 /lane/post 의 모든 프레임이 한 번 이상 CAN 으로 나갔는지      ⑥ 주기: CAN 프레임 간격 (50 ms)
%   ⑦ 비활성: /lane/post 가 끊긴 뒤(또는 시작 전) 비활성 프레임(헤더 0x00, Request 0)
%   그림: 파랑 굵은 = MATLAB 기대값, 빨강 가는 = CAN 으로 나간 값 (C0~C3 를 float32 로 읽은 값, Request, Confidence, 간격)
% 사용: verify_can_tx('ros2_ws/out/can_test')      verify_can_tx(dir, saveDir)  (그림 PNG 저장)
    here = fileparts(mfilename('fullpath')); if nargin < 1 || isempty(outDir), outDir = fullfile(here, 'ros2_ws', 'out', 'can_test'); end
    if ~isfolder(outDir), outDir = fullfile(here, outDir); end
    if nargin < 2, saveDir = ''; end
    C = readmatrix(fullfile(outDir, 'can.csv'), 'NumHeaderLines', 1); D = readmatrix(fullfile(outDir, 'can_tx.csv'), 'NumHeaderLines', 1);
    P = readtable(fullfile(outDir, 'post.csv')); nC = size(C, 1); B = uint8(C(:, 5:36)); tC = C(:, 1);
    fprintf('CAN 프레임 %d개 · 노드 송신 기록 %d개 · 받은 /lane/post %d개\n', nC, size(D, 1), height(P));
    % ① 형식
    fmtBad = nnz(C(:, 2) ~= 0x320 | C(:, 3) ~= 32 | ~bitand(C(:, 4), 1));
    % ② Sequence
    sq = double(B(:, 2)); seqBad = nnz(mod(diff(sq), 256) ~= 1);
    % ③ CRC
    crcBad = 0; for j = 1:nC, crcBad = crcBad + (crc_(B(j, 1:31)) ~= B(j, 32)); end
    % ④ 내용: CAN 프레임 ↔ 노드 송신 기록 (같은 Sequence, 가장 가까운 시각)
    fr = nan(nC, 1); rq = nan(nC, 1); fs = nan(nC, 1); dc = mod(D(:, 2), 256);
    for j = 1:nC
        k = find(dc == sq(j)); if isempty(k), continue, end, [dt, q] = min(abs(D(k, 1) - tC(j))); if dt > 0.04, continue, end
        fr(j) = D(k(q), 3); rq(j) = D(k(q), 4); fs(j) = D(k(q), 5);
    end
    m1 = find(~isnan(fr), 1); m2 = find(~isnan(fr), 1, 'last'); pre = false(nC, 1); pre([1:m1 - 1, m2 + 1:nC]) = true;   % 기록 도구가 /lane/can_tx 를 받기 전(시작 직후)·받기를 멈춘 뒤(끝) 프레임 — 둘 다 /lane/post 가 없을 때라 비활성이어야 함
    unmatched = nnz(isnan(fr) & ~pre); fr(pre) = -1; fs(pre) = 0;
    pf = P.frame; E = zeros(nC, 32, 'uint8'); er = zeros(nC, 1);
    for j = 1:nC
        i = find(pf == fr(j), 1);
        if fr(j) < 0 || isempty(i) || fs(j) == 0
            [E(j, :), er(j)] = can_0x320_pack(false, 0, NaN, nan(1, 4), nan(1, 4), sq(j));
        else
            [E(j, :), er(j)] = can_0x320_pack(P.valid(i) == 1, P.status(i), P.center_score(i), [P.path0(i) P.path1(i) P.path2(i) P.path3(i)], [P.center0(i) P.center1(i) P.center2(i) P.center3(i)], sq(j));
        end
    end
    byteBad = nnz(any(B ~= E, 2)); rows = find(any(B ~= E, 2));
    % ⑤ 빠짐 없음
    fv = pf(P.valid == 1); sent = unique(fr(fr >= 0 & fs == 1)); miss = setdiff(fv, sent); per = arrayfun(@(f) nnz(fr == f & fs == 1), fv);
    % ⑥ 주기
    iv = diff(tC) * 1000;
    % ⑦ 비활성 프레임
    inact = fr < 0 | fs == 0; nIn = nnz(inact); inBad = nnz(inact & (B(:, 1) ~= 0 | B(:, 3) ~= 0));
    ok = fmtBad == 0 && seqBad == 0 && crcBad == 0 && byteBad == 0 && isempty(miss) && unmatched == 0 && inBad == 0;
    fprintf('① 형식(ID 0x320·길이 32·BRS) 틀림 %d   ② Sequence 끊김 %d   ③ CRC 틀림 %d   ④ 바이트(0~31) 틀림 %d / %d (짝 못 찾음 %d)\n', fmtBad, seqBad, crcBad, byteBad, nC, unmatched);
    fprintf('⑤ /lane/post %d프레임 중 CAN 으로 안 나간 프레임 %d (프레임당 송신 횟수 %d~%d, 중앙값 %g)\n', numel(fv), numel(miss), min(per), max(per), median(per));
    fprintf('⑥ CAN 간격 ms: 중앙값 %.2f · 최소 %.2f · 최대 %.2f · 45~55 ms 밖 %d\n', median(iv), min(iv), max(iv), nnz(iv < 45 | iv > 55));
    fprintf('⑦ 비활성 프레임 %d개 (헤더·Request 가 0 이 아닌 것 %d, 그중 송신 기록 밖(시작 직후·끝) %d개) · Request 2 프레임 %d개\n', nIn, inBad, nnz(pre), nnz(B(:, 3) == 2));
    if ~isempty(rows), fprintf('   틀린 첫 프레임: CAN %s\n                  기대 %s\n', sprintf('%02X ', B(rows(1), :)), sprintf('%02X ', E(rows(1), :))); end
    s = '불일치 있음'; if ok, s = '기대값과 일치'; end, fprintf('판정: %s\n', s);
    % ---- 그림
    t = tC - tC(1); cf = zeros(nC, 4); ce = zeros(nC, 4);
    for k = 1:4, cf(:, k) = double(typecast(reshape(B(:, 4 * k + 1:4 * k + 4)', [], 1), 'single')); ce(:, k) = double(typecast(reshape(E(:, 4 * k + 1:4 * k + 4)', [], 1), 'single')); end
    f = figure('Name', 'CAN 0x320 송신 검증', 'NumberTitle', 'off', 'Color', 'w', 'Position', [40 40 1500 900]); try, theme(f, 'light'); catch, end
    tlo = tiledlayout(f, 4, 2, 'TileSpacing', 'compact', 'Padding', 'compact'); cB = [0 0.3 0.85]; cR = [0.9 0.1 0.1];
    for k = 1:4
        ax = nexttile(tlo, 2 * k - 1); hold(ax, 'on'); grid(ax, 'on'); box(ax, 'on');
        plot(ax, t, ce(:, k), '-', 'Color', cB, 'LineWidth', 2.4); plot(ax, t, cf(:, k), '-', 'Color', cR, 'LineWidth', 0.9); ylabel(ax, sprintf('C%d', k - 1));
        title(ax, sprintf('C%d (Byte %d~%d, float32) — 최대 차이 %g', k - 1, 4 * k, 4 * k + 3, max(abs(cf(:, k) - ce(:, k)))), 'FontWeight', 'normal');
        if k == 1, legend(ax, {'MATLAB 기대값', 'CAN 으로 나간 값'}, 'Location', 'northwest'); end
    end
    ax = nexttile(tlo, 2); hold(ax, 'on'); grid(ax, 'on'); box(ax, 'on'); stairs(ax, t, double(E(:, 3)), '-', 'Color', cB, 'LineWidth', 2.4); stairs(ax, t, double(B(:, 3)), '-', 'Color', cR, 'LineWidth', 0.9); ylim(ax, [-0.3 2.3]); yticks(ax, [0 2]); title(ax, 'Request Status (Byte 2)', 'FontWeight', 'normal');
    ax = nexttile(tlo, 4); hold(ax, 'on'); grid(ax, 'on'); box(ax, 'on'); stairs(ax, t, double(E(:, 27)), '-', 'Color', cB, 'LineWidth', 2.4); stairs(ax, t, double(B(:, 27)), '-', 'Color', cR, 'LineWidth', 0.9); ylim(ax, [-5 105]); title(ax, 'Confidence % (Byte 26)', 'FontWeight', 'normal');
    ax = nexttile(tlo, 6); hold(ax, 'on'); grid(ax, 'on'); box(ax, 'on'); plot(ax, t, sq, '.', 'Color', cR, 'MarkerSize', 4); ylim(ax, [-10 265]); title(ax, sprintf('Sequence (Byte 1) — 끊김 %d', seqBad), 'FontWeight', 'normal');
    ax = nexttile(tlo, 8); hold(ax, 'on'); grid(ax, 'on'); box(ax, 'on'); plot(ax, t(2:end), iv, '-', 'Color', [0.2 0.2 0.2]); yline(ax, 50, 'r--'); ylim(ax, [30 70]); xlabel(ax, '시간 (초)'); ylabel(ax, 'ms');
    title(ax, sprintf('CAN 프레임 간격 — 중앙값 %.2f ms (목표 50 ms)', median(iv)), 'FontWeight', 'normal');
    title(tlo, sprintf('CAN FD 0x320 송신 검증 (%s, %d프레임): %s — CRC 틀림 %d · 바이트 틀림 %d · 안 나간 /lane/post %d', strrep(outDir, '_', '\_'), nC, s, crcBad, byteBad, numel(miss)), 'FontWeight', 'bold');
    if ~isempty(saveDir), if ~isfolder(saveDir), mkdir(saveDir); end, exportgraphics(f, fullfile(saveDir, 'CAN_0x320_검증.png'), 'Resolution', 90); end
end

function c = crc_(d)                                    % can_0x320_pack 과 독립으로 한 번 더 구현 (CRC-8/SAE-J1850, [03 20] + Byte 0~30, CAN ID 빅엔디안)
    d = [uint8(0x03) uint8(0x20) d]; c = 255;
    for i = 1:numel(d)
        c = bitxor(c, double(d(i)));
        for k = 1:8, if c >= 128, c = bitxor(mod(c * 2, 256), 29); else, c = mod(c * 2, 256); end, end
    end
    c = uint8(bitxor(c, 255));
end
