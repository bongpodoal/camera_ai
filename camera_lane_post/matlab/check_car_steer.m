function ok = check_car_steer(outDir, rx, logFile)
% CHECK_CAR_STEER  실전 시험: canpc(차)가 받은 0x320 바이트와 계산한 조향 ref 가 이 PC 가 보낸 것·같은 계산과 같은지 확인한다.
%   outDir : run_realtest.sh 결과 폴더      rx : canpc car_0x320_steer 의 'RESULT ...' 한 줄      logFile : (선택) 결과를 덧붙일 로그
%   ① 바이트: RESULT 의 첫·둘째 프레임을 이 PC candump(0x320) 에서 찾아 같은 구간 32바이트 SHA-256 비교
%   ② 조향: 같은 구간에 RESULT 의 축거·주시거리로 같은 식을 계산해 int32(round(δ·10000)) SHA-256 비교 (+ 명령 수·중앙값)
% 사용: check_car_steer('ros2_ws/out/realtest_300', 'RESULT frames=... steer_sha256=... wheelbase=1.0000 lookahead=5.0000 ...', '실전테스트_로그_20261127.md')
    here = fileparts(mfilename('fullpath')); if ~isfolder(outDir), outDir = fullfile(here, outDir); end
    if nargin < 3, logFile = ''; end
    g = @(k) regexp(rx, [k '=([0-9A-Fa-f\.\-]+)'], 'tokens', 'once');
    N = str2double(g('frames')); first = hexb_(g('first')); second = hexb_(g('second')); shaRx = upper(char(g('sha256'))); steerRx = upper(char(g('steer_sha256')));
    L = str2double(g('wheelbase')); x = str2double(g('lookahead')); actRx = str2double(g('act'));
    F = realtest_can_frames(outDir, L, x); S = F.B; nS = size(S, 1);
    k = find(all(S == first, 2) & [all(S(2:end, :) == second, 2); N == 1]);
    if isempty(k) || k(1) + N - 1 > nS, msg = sprintf('판정: 받은 첫 프레임을 보낸 기록에서 찾지 못했거나 받은 수(%d)가 보낸 기록(%d)을 넘음', N, nS); fprintf('%s\n', msg); log_(logFile, ['check_car_steer: ' msg]); ok = false; return, end
    k = k(1); w = k:k + N - 1; W = S(w, :);
    md = java.security.MessageDigest.getInstance('SHA-256'); md.update(typecast(reshape(W', 1, []), 'int8')); shaTx = upper(sprintf('%02X', typecast(md.digest(), 'uint8')));
    d = F.delta_deg(w); q = int32(round(d * 10000)); q(isnan(d)) = intmin('int32');
    md = java.security.MessageDigest.getInstance('SHA-256'); md.update(typecast(q', 'int8')); steerTx = upper(sprintf('%02X', typecast(md.digest(), 'uint8')));
    okB = strcmp(shaTx, shaRx); okS = strcmp(steerTx, steerRx); ok = okB && okS;
    msg = sprintf(['판정: 바이트 %s (SHA-256 %s… / %s…) · 조향 ref %s (SHA-256 %s… / %s…) — 받은 %d프레임 = 보낸 0x320 %d~%d번째 (보낸 전체 %d), ' ...
                   '명령 있음 이 PC %d / canpc %d, δ 중앙값 %.2f°, 축거 %.3f m · 주시 %.2f m'], ...
        pick_(okB, '같음', '다름'), shaTx(1:16), shaRx(1:min(16, end)), pick_(okS, '같음', '다름'), steerTx(1:16), steerRx(1:min(16, end)), N, k, k + N - 1, nS, nnz(~isnan(d)), actRx, median(d, 'omitnan'), L, x);
    fprintf('%s\n', msg); log_(logFile, ['check_car_steer(' outDir '): ' msg]);
end

function s = pick_(c, a, b), if c, s = a; else, s = b; end, end
function b = hexb_(h), h = char(h); b = uint8(hex2dec(reshape(h, 2, [])'))'; end
function log_(f, s), if isempty(f), return, end, here = fileparts(mfilename('fullpath')); if ~isfile(f), f = fullfile(here, f); end, fid = fopen(f, 'a'); fprintf(fid, '- %s %s\n', char(datetime('now', 'Format', 'yyyy-MM-dd HH:mm:ss')), s); fclose(fid); end
