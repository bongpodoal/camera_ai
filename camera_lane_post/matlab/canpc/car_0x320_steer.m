function R = car_0x320_steer(varargin)
% CAR_0X320_STEER  (canpc = 차 역할, Windows · MATLAB R2024b + Vehicle Network Toolbox · Vector VN1630A)
%   CAN FD 0x320(경로 명령)을 받아 바이트를 풀고, CRC 확인 후 Pure Pursuit 조향각(조향 ref)을 계산·기록한다. 다른 ID(예: GPS 0x321)는 개수만 센다.
%   0x320 규칙: 0 헤더(0xD9 활성/0x00) · 1 Seq · 2 Request(2/0) · 4~19 C0~C3 float32 LE · 20~25 uint16 최소·최대 속도·유효 길이 · 26 Confidence ·
%               31 CRC-8/SAE-J1850 (다항식 0x1D, 초기 0xFF, 최종 xor 0xFF) over [CAN ID 빅엔디안 03 20] + Byte 0~30
%   조향 ref: Request 2 · 헤더 0xD9 · CRC 통과일 때만 목표점 x = Lookahead, y = C0 + C1 x + C2 x² + C3 x³ (float32 계수를 double 로 계산),
%             δ = atan(2·Wheelbase·y / (x² + y²)) [deg, 왼쪽 +].  그 밖(비활성·CRC 실패)은 NaN (명령 없음).
%   저장: <OutDir>/car_rx_0x320_<시각>.csv (t_s, seq, hdr, req, conf, c0~c3, crc_ok, delta_deg)
%   RESULT 줄: 받은 32바이트 전체 SHA-256 (보낸 기록과 비교) + 조향각 SHA-256 (int32(round(δ·10000)), NaN → -2147483648) → 이 PC 가 같은 계산으로 대조.
% 사용: R = car_0x320_steer('Channel', 1)                       (축거 1.0 m · 주시거리 5 m)
%       R = car_0x320_steer('Channel', 1, 'Wheelbase', 1.04)
    ip = inputParser; ip.addParameter('Vendor', 'Vector'); ip.addParameter('Device', 'VN1630A 1'); ip.addParameter('Channel', 1);
    ip.addParameter('Wheelbase', 1.0); ip.addParameter('Lookahead', 5.0); ip.addParameter('MaxWait', 1200); ip.addParameter('IdleStop', 5); ip.addParameter('OutDir', pwd);
    ip.parse(varargin{:}); o = ip.Results;
    ch = canFDChannel(o.Vendor, o.Device, o.Channel);
    try, configBusSpeed(ch, 500000, 2000000); catch, configBusSpeed(ch, 500000, 16, 63, 16, 2000000, 8, 31, 8); end   % R2024b Vector FD 는 9인자
    try, filterAllowOnly(ch, [0x320 0x321], 'Standard'); fprintf('수신 필터: 0x320·0x321 만\n'); catch e, fprintf('수신 필터 설정 실패(%s) → 받은 뒤 0x320·0x321 만 남김\n', e.message); end   % AURIX·차량 프레임(초당 ~4,100개)을 쌓지 않게
    fprintf('[채널 설정]\n'); disp(ch);
    start(ch); cl = onCleanup(@() stop(ch));
    fprintf('차(car) 수신 대기 중 — 축거 %.3f m, 주시거리 %.2f m (첫 프레임 최대 %d 초, 마지막 0x320 후 %d 초 지나면 끝)...\n', o.Wheelbase, o.Lookahead, o.MaxWait, o.IdleStop);
    parts = {}; t0 = tic; tLast = NaN; nOther = 0;
    while true
        m = receive(ch, Inf);
        if ~istimetable(m), try, m = canMessageTimetable(m); catch, end, end
        if istimetable(m) && height(m) > 0
            keep = ismember(double(m.ID), [0x320 0x321]); nOther = nOther + nnz(~keep); m = m(keep, :);   % 다른 ID 는 개수만
            if height(m) > 0, parts{end + 1} = m; end %#ok<AGROW>
            if any(double(m.ID) == 0x320), tLast = toc(t0); end                                          % 끝 판단은 0x320 기준 (GPS 0x321 은 계속 나옴)
        end
        if ~isnan(tLast) && toc(t0) - tLast > o.IdleStop, break, end
        if isnan(tLast) && toc(t0) > o.MaxWait, break, end
        pause(0.2);
    end
    clear cl;
    if isempty(parts), fprintf('RESULT frames=0 (받은 프레임 없음)\n'); R = struct('frames', 0); return, end
    M = vertcat(parts{:}); v = M.Properties.VariableNames; ids = double(M.ID);
    bad = false(height(M), 1); if ismember('Error', v), bad = logical(M.Error); end
    [u, ~, k] = unique(ids(~bad)); cnt = accumarray(k, 1); idTxt = strjoin(arrayfun(@(a, b) sprintf('0x%03X:%d', a, b), u, cnt, 'UniformOutput', false), ' ');
    fprintf('받은 메시지 %d개 (오류 %d) — ID별 %s · 그 밖의 ID %d개 (필터·버림)\n', height(M), nnz(bad), idTxt, nOther);
    M = M(ids == 0x320 & ~bad, :); N = height(M); t = seconds(M.Time); t = t(:);
    B = zeros(N, 32, 'uint8'); len = cellfun(@numel, M.Data);
    for j = 1:N, d = uint8(M.Data{j}); B(j, 1:min(32, numel(d))) = d(1:min(32, numel(d))); end
    brs = true(N, 1); if ismember('BRS', v), brs = logical(M.BRS); end
    % ---- 풀기 · CRC · 조향
    crcOk = false(N, 1); for j = 1:N, crcOk(j) = crc8_([uint8(0x03) uint8(0x20) B(j, 1:31)]) == B(j, 32); end
    C = zeros(N, 4); for q = 1:4, C(:, q) = double(typecast(reshape(B(:, 4 * q + 1:4 * q + 4)', [], 1), 'single')); end
    hdr = double(B(:, 1)); seq = double(B(:, 2)); req = double(B(:, 3)); conf = double(B(:, 27));
    act = req == 2 & hdr == 0xD9 & crcOk; x = o.Lookahead; y = C(:, 1) + C(:, 2) * x + C(:, 3) * x ^ 2 + C(:, 4) * x ^ 3;
    delta = nan(N, 1); delta(act) = atan(2 * o.Wheelbase * y(act) ./ (x ^ 2 + y(act) .^ 2)) * 180 / pi;
    % ---- 판정 · 요약
    fmtBad = nnz(len ~= 32 | ~brs); seqBreak = nnz(mod(diff(seq), 256) ~= 1); iv = diff(t) * 1000; if isempty(iv), iv = NaN; end
    md = java.security.MessageDigest.getInstance('SHA-256'); md.update(typecast(reshape(B', 1, []), 'int8')); hB = typecast(md.digest(), 'uint8');
    q = int32(round(delta * 10000)); q(isnan(delta)) = intmin('int32');
    md = java.security.MessageDigest.getInstance('SHA-256'); md.update(typecast(q', 'int8')); hS = typecast(md.digest(), 'uint8');
    hx = @(z) sprintf('%02X', z); dv = delta(act); if isempty(dv), dv = NaN; end
    if ~isfolder(o.OutDir), mkdir(o.OutDir); end
    f = fullfile(o.OutDir, sprintf('car_rx_0x320_%s.csv', char(datetime('now', 'Format', 'yyyyMMdd_HHmmss'))));
    fid = fopen(f, 'w'); fprintf(fid, 't_s,seq,hdr,req,conf,c0,c1,c2,c3,crc_ok,delta_deg\n');
    for j = 1:N, fprintf(fid, '%.6f,%d,%d,%d,%d,%.9g,%.9g,%.9g,%.9g,%d,%.6f\n', t(j), seq(j), hdr(j), req(j), conf(j), C(j, :), crcOk(j), delta(j)); end, fclose(fid);
    fprintf('\n저장: %s\n', f);
    fprintf('[판정] 0x320 %d프레임 · 형식 틀림 %d · CRC 틀림 %d · Sequence 끊김 %d · 간격 중앙값 %.2f ms (%.2f~%.2f)\n', N, fmtBad, nnz(~crcOk), seqBreak, median(iv), min(iv), max(iv));
    fprintf('[조향] 명령 있음(Request 2·0xD9·CRC 통과) %d · 없음 %d · δ 중앙값 %.2f° · 최소 %.2f° · 최대 %.2f° (축거 %.3f m, 주시 %.2f m)\n', nnz(act), N - nnz(act), median(dv), min(dv), max(dv), o.Wheelbase, o.Lookahead);
    res = sprintf('RESULT frames=%d first=%s second=%s last=%s sha256=%s steer_sha256=%s fmt_bad=%d crc_bad=%d seq_breaks=%d iv_med=%.2f iv_min=%.2f iv_max=%.2f act=%d delta_med=%.4f delta_min=%.4f delta_max=%.4f wheelbase=%.4f lookahead=%.4f ids=%s', ...
        N, hx(B(1, :)), hx(B(min(2, N), :)), hx(B(N, :)), hx(hB), hx(hS), fmtBad, nnz(~crcOk), seqBreak, median(iv), min(iv), max(iv), nnz(act), median(dv), min(dv), max(dv), o.Wheelbase, o.Lookahead, [strrep(idTxt, ' ', ',') sprintf(',other:%d', nOther)]);
    fprintf('\n%s\n(위 RESULT 한 줄을 matlab-result-25 에 그대로 보내 주세요)\n', res);
    R = struct('frames', N, 'B', B, 't', t, 'delta', delta, 'csv', f, 'result', res);
end

function c = crc8_(d)
    c = 255;
    for i = 1:numel(d)
        c = bitxor(c, double(d(i)));
        for k = 1:8, if c >= 128, c = bitxor(mod(c * 2, 256), 29); else, c = mod(c * 2, 256); end, end
    end
    c = uint8(bitxor(c, 255));
end
