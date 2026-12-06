function [b, req] = can_0x320_pack(valid, status, centerScore, path, center, seq)
% CAN_0X320_PACK  CAN FD 0x320 (32 Byte) 기대 바이트를 MATLAB 으로 계산 (lane_can_tx_node 와 같은 규칙, 2026-11-27 확정). 검증 기준용.
%   valid       LanePost.valid (false 면 비활성)          status  1 Good · 2 Normal · 3 Bad · 0 빈 문자열 (재생 도구 post.csv 의 코드)
%   centerScore LanePost.center_score (0~10)              path, center  1x4 [C0 C1 C2 C3] (없으면 NaN)      seq  Sequence (0~255)
%   b   1x32 uint8      req  Request Status (2 / 0)
%   0 헤더 0xD9 / 비활성 0x81 (기능ID 1) · 1 Seq · 2 Request (Good·Normal 이고 center_score>0 → 2) · 3 0 · 4~19 C0~C3 float32 LE (경로 → 없으면 중앙선(Request 2) → 0)
%   20~21 최소 속도 0 · 22~23 최대 속도 300 (= 3 km/h, AURIX km/h×100, 비활성 0) · 24~25 유효 길이 700 (cm = 7 m) (LE) · 26 Confidence = center_score×10 (Request 2 일 때) · 27~30 0
%   31 CRC-8/SAE-J1850 (다항식 0x1D, 초기 0xFF, 최종 xor 0xFF) over [CAN ID 빅엔디안 03 20] + Byte 0~30 (2026-11-27 GPS 0x321 스크립트와 같게 빅엔디안으로 변경)
    b = zeros(1, 32, 'uint8');
    good = valid && (status == 1 || status == 2) && isfinite(centerScore) && centerScore > 0; req = 2 * good;
    if good, b(1) = 0xD9; else, b(1) = 0x81; end                                    % 비활성도 기능ID 1 (AURIX 1113_fix 가드, 2026-11-27)
    b(2) = uint8(mod(seq, 256)); b(3) = uint8(req);
    c = zeros(1, 4);
    if valid && all(isfinite(path)), c = path; elseif good && all(isfinite(center)), c = center; end
    for k = 1:4, b(4 * k + 1:4 * k + 4) = typecast(single(c(k)), 'uint8'); end      % float32 LE (이 PC 는 Little-endian)
    b(21:22) = typecast(uint16(0), 'uint8'); b(23:24) = typecast(uint16(300 * good), 'uint8'); b(25:26) = typecast(uint16(700), 'uint8');   % 최대속도 300 = 3 km/h (km/h×100, 비활성 0) · 유효길이 700 cm
    if good, b(27) = uint8(min(100, max(0, round(centerScore * 10)))); end
    b(32) = crc8_j1850([uint8(0x03) uint8(0x20) b(1:31)]);
end

function c = crc8_j1850(d)
    c = uint8(0xFF);
    for i = 1:numel(d)
        c = bitxor(c, d(i));
        for k = 1:8
            if bitand(c, 0x80), c = bitxor(bitshift(c, 1), uint8(0x1D)); else, c = bitshift(c, 1); end   % uint8 bitshift 는 넘친 비트를 버림
        end
    end
    c = bitxor(c, uint8(0xFF));
end
