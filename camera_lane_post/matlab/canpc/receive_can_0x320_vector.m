function R = receive_can_0x320_vector(varargin)
% RECEIVE_CAN_0X320_VECTOR  (canpc, Windows, MATLAB R2024b + Vehicle Network Toolbox) Vector VN1630A 로 CAN FD 0x320 을 받아 기록하고 그 자리에서 판정한다.
%   송신: MATLAB PC(Ubuntu) 의 ROS2 노드 lane_can_tx_node → Kvaser Leaf v3 (can0) → CAN 버스 → 이 PC VN1630A
%   규격: CAN ID 0x320, CAN FD Standard ID, 32 Byte, BRS, 50 ms(20 Hz), Little-endian, CRC-8/SAE-J1850 over [03 20](CAN ID 빅엔디안) + Byte 0~30 (초기 0xFF, xor 0xFF)
%   동작: 채널을 열고(500 kbit/s / 데이터 2 Mbit/s) 첫 프레임을 MaxWait 초까지 기다린 뒤, 마지막 프레임 후 IdleStop 초 동안 새 프레임이 없으면 끝낸다.
%   저장: <OutDir>/can_rx_0x320_<시각>.csv  (t_s, id, len, brs, b0~b31)
%   판정: 형식(ID·32 Byte·BRS) · CRC · Sequence 연속 · 간격(50 ms) · 받은 32바이트 전체의 SHA-256 → 'RESULT' 줄을 MATLAB PC 세션에 그대로 보내 주면 보낸 기록과 비교한다.
% 사용: R = receive_can_0x320_vector                         (VN1630A 1, 채널 1)
%       R = receive_can_0x320_vector('Channel', 2)            (케이블이 꽂힌 채널 번호)
    ip = inputParser; ip.addParameter('Vendor', 'Vector'); ip.addParameter('Device', 'VN1630A 1'); ip.addParameter('Channel', 1);
    ip.addParameter('ArbRate', 500000); ip.addParameter('DataRate', 2000000); ip.addParameter('MaxWait', 1200); ip.addParameter('IdleStop', 5); ip.addParameter('OutDir', pwd);
    ip.parse(varargin{:}); o = ip.Results;
    try, disp(canFDChannelList); catch e, fprintf('canFDChannelList 실패: %s\n', e.message); end
    ch = canFDChannel(o.Vendor, o.Device, o.Channel);
    % 비트 타이밍: 송신 쪽 Kvaser Leaf v3(can0) 와 같게 — 기본 500 kbit/s 80 tq (TSEG1 63, TSEG2 16, 샘플 80%), 데이터 2 Mbit/s 40 tq (TSEG1 31, TSEG2 8, 샘플 80%), 클럭 80 MHz
    try
        configBusSpeed(ch, o.ArbRate, o.DataRate);
    catch e1
        fprintf('configBusSpeed(ch, arb, data) 실패: %s\n-> Vector 9인자(XL API 순서: arb, SJW, TSEG1, TSEG2, data, SJW, TSEG1, TSEG2)로 다시 시도\n', e1.message);
        try
            configBusSpeed(ch, o.ArbRate, 16, 63, 16, o.DataRate, 8, 31, 8);
        catch e2
            fprintf('9인자도 실패: %s\n--- configBusSpeed 도움말 ---\n', e2.message);
            try, help('can.vector.Channel/configBusSpeed'); catch, end
            help('configBusSpeed');
            rethrow(e2);
        end
    end
    fprintf('\n[채널 설정]\n'); disp(ch);                                   % 실제 비트 타이밍(샘플 포인트 등) 확인용
    start(ch); cl = onCleanup(@() stop(ch));
    fprintf('수신 대기 중 (첫 프레임 최대 %d 초, 마지막 프레임 후 %d 초 조용하면 끝)...\n', o.MaxWait, o.IdleStop);
    parts = {}; t0 = tic; tLast = NaN; n = 0;
    while true
        m = receive(ch, Inf);
        if ~istimetable(m), try, m = canMessageTimetable(m); catch, end, end
        if istimetable(m) && height(m) > 0, parts{end + 1} = m; n = n + height(m); tLast = toc(t0); end %#ok<AGROW>
        if ~isnan(tLast) && toc(t0) - tLast > o.IdleStop, break, end
        if isnan(tLast) && toc(t0) > o.MaxWait, break, end
        pause(0.2);
    end
    clear cl;
    if isempty(parts), fprintf('RESULT frames=0 (받은 프레임 없음: 채널·비트레이트·배선·종단저항 확인)\n'); R = struct('frames', 0); return, end
    M = vertcat(parts{:}); v = M.Properties.VariableNames; fprintf('받은 메시지 %d개 (모든 ID·오류 포함), 열: %s\n', height(M), strjoin(v, ', '));
    keep = double(M.ID) == 0x320;
    if ismember('Error', v), keep = keep & ~logical(M.Error); end
    if ismember('Remote', v), keep = keep & ~logical(M.Remote); end
    M = M(keep, :); N = height(M);
    t = seconds(M.Time); t = t(:);
    len = cellfun(@numel, M.Data); B = zeros(N, 32, 'uint8');
    for j = 1:N, d = uint8(M.Data{j}); B(j, 1:min(32, numel(d))) = d(1:min(32, numel(d))); end
    brs = true(N, 1); if ismember('BRS', v), brs = logical(M.BRS); end
    ext = false(N, 1); if ismember('Extended', v), ext = logical(M.Extended); end
    % ---- 판정
    fmtBad = nnz(len ~= 32 | ~brs | ext);
    crcBad = 0; for j = 1:N, crcBad = crcBad + (crc8_([uint8(0x03) uint8(0x20) B(j, 1:31)]) ~= B(j, 32)); end
    seqBreak = nnz(mod(diff(double(B(:, 2))), 256) ~= 1);
    iv = diff(t) * 1000; if isempty(iv), iv = NaN; end
    req2 = nnz(B(:, 3) == 2); inact = nnz(B(:, 1) == 0 & B(:, 3) == 0);
    md = java.security.MessageDigest.getInstance('SHA-256'); md.update(typecast(reshape(B', 1, []), 'int8')); h = typecast(md.digest(), 'uint8');
    hx = @(x) sprintf('%02X', x);
    % ---- 저장
    if ~isfolder(o.OutDir), mkdir(o.OutDir); end
    f = fullfile(o.OutDir, sprintf('can_rx_0x320_%s.csv', char(datetime('now', 'Format', 'yyyyMMdd_HHmmss'))));
    fid = fopen(f, 'w'); fprintf(fid, 't_s,id,len,brs%s\n', sprintf(',b%d', 0:31));
    for j = 1:N, fprintf(fid, '%.6f,%d,%d,%d%s\n', t(j), 0x320, len(j), brs(j), sprintf(',%d', B(j, :))); end, fclose(fid);
    fprintf('\n저장: %s\n', f);
    fprintf(['\n[판정] 프레임 %d · 형식(32 Byte·BRS·Standard ID) 틀림 %d · CRC 틀림 %d · Sequence 끊김 %d\n' ...
             '       간격 ms 중앙값 %.2f · 최소 %.2f · 최대 %.2f · 45~55 ms 밖 %d · Request 2 %d · 비활성 %d\n'], N, fmtBad, crcBad, seqBreak, median(iv), min(iv), max(iv), nnz(iv < 45 | iv > 55), req2, inact);
    res = sprintf('RESULT frames=%d first=%s second=%s last=%s sha256=%s fmt_bad=%d crc_bad=%d seq_breaks=%d iv_med=%.2f iv_min=%.2f iv_max=%.2f iv_out=%d req2=%d inactive=%d', ...
        N, hx(B(1, :)), hx(B(min(2, N), :)), hx(B(N, :)), hx(h), fmtBad, crcBad, seqBreak, median(iv), min(iv), max(iv), nnz(iv < 45 | iv > 55), req2, inact);
    fprintf('\n%s\n(위 RESULT 한 줄을 MATLAB PC 세션 matlab-result-59 에 그대로 보내 주세요)\n', res);
    R = struct('frames', N, 'B', B, 't', t, 'csv', f, 'result', res);
end

function c = crc8_(d)                                    % CRC-8/SAE-J1850 (다항식 0x1D, 초기 0xFF, 최종 xor 0xFF)
    c = 255;
    for i = 1:numel(d)
        c = bitxor(c, double(d(i)));
        for k = 1:8, if c >= 128, c = bitxor(mod(c * 2, 256), 29); else, c = mod(c * 2, 256); end, end
    end
    c = uint8(bitxor(c, 255));
end
