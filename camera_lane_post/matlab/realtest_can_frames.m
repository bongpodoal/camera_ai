function [F, perFrame] = realtest_can_frames(outDir, wheelbase, lookahead)
% REALTEST_CAN_FRAMES  실전 시험 기록(run_realtest.sh 결과)에서 실제 전송된 0x320 프레임을 풀고, 각 프레임이 어느 영상 프레임의 후처리 값인지 짝짓는다.
%   candump.log (can0 실제 전송, 0x320 만 사용) + can_tx.csv (노드 송신 기록: 누적 번호 · 프레임 · Request · 새 값 여부) → 같은 Sequence, 가장 가까운 시각으로 짝.
%   조향 ref: car_0x320_steer.m(canpc) 와 같은 계산 — Request 2 · 헤더 0xD9 · CRC 통과일 때 y = C0 + C1 x + C2 x² + C3 x³ (x = lookahead), δ = atan(2·L·y/(x²+y²)) [deg]
%   F        : CAN 프레임별 표 (t, seq, frame, fresh, hdr, req, conf, c0~c3, crc_ok, delta_deg, B(1x32))
%   perFrame : 영상 프레임별 표 (frame, 그 프레임 값으로 처음 나간 CAN 프레임의 위 값들). 그 프레임 값이 안 나갔으면 NaN.
    if nargin < 2 || isempty(wheelbase), wheelbase = 1.0; end
    if nargin < 3 || isempty(lookahead), lookahead = 5.0; end
    cf = fullfile(outDir, 'candump_320.log'); if ~isfile(cf), cf = fullfile(outDir, 'candump.log'); end   % 0x320 만 뽑은 파일이 있으면 그것 (AURIX 프레임까지 든 전체 기록은 수백만 줄)
    tok = regexp(fileread(cf), '\((\d+\.\d+)\)\s+\S+\s+320##([0-9A-Fa-f])([0-9A-Fa-f]*)', 'tokens');
    n = numel(tok); B = zeros(n, 32, 'uint8'); t = zeros(n, 1);
    for j = 1:n, t(j) = str2double(tok{j}{1}); h = tok{j}{3}; b = uint8(hex2dec(reshape(h, 2, [])')); B(j, 1:min(32, numel(b))) = b(1:min(32, numel(b)))'; end
    D = readmatrix(fullfile(outDir, 'can_tx.csv'), 'NumHeaderLines', 1); dc = mod(D(:, 2), 256);
    seq = double(B(:, 2)); fr = nan(n, 1); fs = nan(n, 1);
    for j = 1:n
        k = find(dc == seq(j)); if isempty(k), continue, end, [dt, q] = min(abs(D(k, 1) - t(j))); if dt > 0.04, continue, end
        fr(j) = D(k(q), 3); fs(j) = D(k(q), 5);
    end
    crcOk = false(n, 1); for j = 1:n, crcOk(j) = crc8_([uint8(0x03) uint8(0x20) B(j, 1:31)]) == B(j, 32); end
    C = zeros(n, 4); for q = 1:4, C(:, q) = double(typecast(reshape(B(:, 4 * q + 1:4 * q + 4)', [], 1), 'single')); end
    hdr = double(B(:, 1)); req = double(B(:, 3)); conf = double(B(:, 27));
    act = req == 2 & hdr == 0xD9 & crcOk; x = lookahead; y = C(:, 1) + C(:, 2) * x + C(:, 3) * x ^ 2 + C(:, 4) * x ^ 3;
    delta = nan(n, 1); delta(act) = atan(2 * wheelbase * y(act) ./ (x ^ 2 + y(act) .^ 2)) * 180 / pi;
    F = table(t, seq, fr, fs, hdr, req, conf, C(:, 1), C(:, 2), C(:, 3), C(:, 4), crcOk, delta, B, 'VariableNames', {'t', 'seq', 'frame', 'fresh', 'hdr', 'req', 'conf', 'c0', 'c1', 'c2', 'c3', 'crc_ok', 'delta_deg', 'B'});
    P = readtable(fullfile(outDir, 'post.csv')); pf = P.frame(P.valid == 1);
    perFrame = table(pf, nan(numel(pf), 1), nan(numel(pf), 1), nan(numel(pf), 1), nan(numel(pf), 4), nan(numel(pf), 1), nan(numel(pf), 1), 'VariableNames', {'frame', 'can_idx', 'req', 'conf', 'c', 'delta_deg', 't'});
    for i = 1:numel(pf)
        j = find(fr == pf(i) & fs == 1, 1); if isempty(j), continue, end
        perFrame.can_idx(i) = j; perFrame.req(i) = req(j); perFrame.conf(i) = conf(j); perFrame.c(i, :) = C(j, :); perFrame.delta_deg(i) = delta(j); perFrame.t(i) = t(j);
    end
end

function c = crc8_(d)
    c = 255;
    for i = 1:numel(d)
        c = bitxor(c, double(d(i)));
        for k = 1:8, if c >= 128, c = bitxor(mod(c * 2, 256), 29); else, c = mod(c * 2, 256); end, end
    end
    c = uint8(bitxor(c, 255));
end
