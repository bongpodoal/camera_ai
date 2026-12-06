function ok = compare_can_rx(outDir, rx, logFile)
% COMPARE_CAN_RX  실장비 검증: canpc(VN1630A)가 받은 0x320 프레임이 이 PC 가 보낸 프레임(candump.log)과 같은지 비교한다.
%   outDir : run_can_test.sh 결과 폴더 (candump.log = 이 인터페이스로 실제 전송된 0x320 전부)
%   rx     : canpc 의 receive_can_0x320_vector 가 출력한 'RESULT ...' 한 줄 (문자열)  또는  canpc 가 저장한 can_rx_0x320_*.csv 경로
%   logFile: (선택) 판정 결과를 덧붙일 검증 로그 파일
%   판정: 받은 첫·둘째 프레임을 보낸 기록에서 찾아 그 위치부터 같은 수의 프레임의 SHA-256 (또는 CSV 면 바이트 전부)이 같으면 '보낸 그대로 도착'
%         + 보낸 기록 자체의 CRC·Sequence 확인, 받기 전·후에 보낸 프레임 수 (canpc 가 늦게 켜졌거나 일찍 끝났는지)
% 사용: compare_can_rx('ros2_ws/out/can0_full_20261127', 'RESULT frames=... sha256=...', 'CAN_실장비검증_로그_20261127.md')
    here = fileparts(mfilename('fullpath')); if ~isfolder(outDir), outDir = fullfile(here, outDir); end
    if nargin < 3, logFile = ''; end
    % ---- 보낸 기록 (candump -L: "(초) can0 320##<플래그 1자리><데이터 hex>")
    tok = regexp(fileread(fullfile(outDir, 'candump.log')), '\((\d+\.\d+)\)\s+\S+\s+([0-9A-Fa-f]+)##([0-9A-Fa-f])([0-9A-Fa-f]*)', 'tokens');
    nS = numel(tok); S = zeros(nS, 32, 'uint8'); ts = zeros(nS, 1); fl = zeros(nS, 1); id = zeros(nS, 1); ln = zeros(nS, 1);
    for j = 1:nS
        ts(j) = str2double(tok{j}{1}); id(j) = hex2dec(tok{j}{2}); fl(j) = hex2dec(tok{j}{3}); h = tok{j}{4}; ln(j) = numel(h) / 2;
        b = uint8(hex2dec(reshape(h, 2, [])')); S(j, 1:min(32, numel(b))) = b(1:min(32, numel(b)))';
    end
    crcS = 0; for j = 1:nS, crcS = crcS + (crc8_([uint8(0x03) uint8(0x20) S(j, 1:31)]) ~= S(j, 32)); end
    seqS = nnz(mod(diff(double(S(:, 2))), 256) ~= 1); ivS = diff(ts) * 1000;
    fprintf('[보낸 기록] %s: 0x320 %d프레임 · 길이 32 아님 %d · BRS 꺼짐 %d · CRC 틀림 %d · Sequence 끊김 %d · 간격 중앙값 %.2f ms (%.2f~%.2f)\n', ...
        fullfile(outDir, 'candump.log'), nS, nnz(ln ~= 32), nnz(~bitand(fl, 1)), crcS, seqS, median(ivS), min(ivS), max(ivS));
    % ---- 받은 기록
    if isfile(rx)
        T = readmatrix(rx, 'NumHeaderLines', 1); Rb = uint8(T(:, 5:36)); N = size(Rb, 1); first = Rb(1, :); second = Rb(min(2, N), :); mode = 'CSV 바이트 전부';
    else
        g = @(k) regexp(rx, [k '=([0-9A-Fa-f\.]+)'], 'tokens', 'once');
        N = str2double(g('frames')); first = hexb_(g('first')); second = hexb_(g('second')); shaRx = upper(char(g('sha256'))); mode = 'SHA-256';
        fprintf('[받은 기록] canpc RESULT: %s\n', rx);
    end
    % ---- 받은 첫 프레임을 보낸 기록에서 찾기
    k = find(all(S == first, 2) & [all(S(2:end, :) == second, 2); N == 1]);
    if isempty(k), fprintf('판정: 받은 첫 프레임을 보낸 기록에서 찾지 못함 (다른 시험의 기록이거나 바이트가 바뀜)\n'); ok = false; log_(logFile, sprintf('compare_can_rx: 첫 프레임 못 찾음 (%s)', outDir)); return, end
    k = k(1); kEnd = k + N - 1;
    if kEnd > nS, fprintf('판정: 받은 프레임(%d)이 보낸 기록 끝을 넘음 (보낸 %d프레임 중 %d번째부터)\n', N, nS, k); ok = false; log_(logFile, 'compare_can_rx: 받은 수가 보낸 기록보다 많음'); return, end
    W = S(k:kEnd, :);
    if strcmp(mode, 'SHA-256')
        md = java.security.MessageDigest.getInstance('SHA-256'); md.update(typecast(reshape(W', 1, []), 'int8')); shaTx = upper(sprintf('%02X', typecast(md.digest(), 'uint8')));
        ok = strcmp(shaTx, shaRx); detail = sprintf('SHA-256 보낸 %s… / 받은 %s…', shaTx(1:16), shaRx(1:min(16, end)));
    else
        nb = nnz(any(W ~= Rb, 2)); ok = nb == 0; detail = sprintf('바이트가 다른 프레임 %d', nb);
    end
    s = '불일치'; if ok, s = '보낸 그대로 도착 (빠짐·변형 없음)'; end
    msg = sprintf('판정: %s — 받은 %d프레임 = 보낸 기록 %d~%d번째 (%s). 보낸 기록 중 canpc 수신 전 %d · 후 %d프레임 (캡처 시작·끝 차이)', s, N, k, kEnd, detail, k - 1, nS - kEnd);
    fprintf('%s\n', msg); log_(logFile, sprintf('compare_can_rx(%s): %s', outDir, msg));
end

function b = hexb_(h), h = char(h); b = uint8(hex2dec(reshape(h, 2, [])'))'; end
function log_(f, s), if isempty(f), return, end, here = fileparts(mfilename('fullpath')); if ~isfile(f), f = fullfile(here, f); end, fid = fopen(f, 'a'); fprintf(fid, '- %s %s\n', char(datetime('now', 'Format', 'yyyy-MM-dd HH:mm:ss')), s); fclose(fid); end
function c = crc8_(d)
    c = 255;
    for i = 1:numel(d)
        c = bitxor(c, double(d(i)));
        for k = 1:8, if c >= 128, c = bitxor(mod(c * 2, 256), 29); else, c = mod(c * 2, 256); end, end
    end
    c = uint8(bitxor(c, 255));
end
