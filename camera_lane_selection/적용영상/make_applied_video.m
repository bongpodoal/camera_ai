function make_applied_video(nMax)
% 최신화: 2026-12-10 18:51 — 캐시 키에서 '% 최신화:' 줄 제외 (이전: 2026-12-08 16:56 적용영상 스크립트)
% MAKE_APPLIED_VIDEO  표준영상(camera_ai/표준영상, 교내 1바퀴 100~7400)에 지금 시스템을 state 까지 적용한 영상을 이 폴더에 만든다.
%   시스템 = camera_lane_selection/matlab/1_m파일: lane_perception('prob') → lane_cand('run') → lane_std_core (12-08 판, 카메라 높이 1.1 m · 피치 0.6도)
%   후처리(lane_post, 0x320 조향용)는 적용하지 않는다. 속도 1.0 m/s · 헤딩 0 은 임시값.
%   두 mp4 는 이어진 영상이라 state 를 끊지 않고 이어서 처리한다.
%   출력 이름 = 만들기 시작한 날짜_시간(분)_영상번호 (1 = 000100~003750, 2 = 003751~007400). 예: 20261207_2203_1.mp4
%     <이름>.mp4 : 5 fps. L1 파랑 · R1 주황 (가상선 = 점선), 위쪽에 프레임·후보 수·src·폭·a0
%     <이름>.csv : frame, nCand, valid, srcL, srcR, tl0..tl3, tr0..tr3, W
%   빠르게: 추론·후보 결과를 _cache/cand_cache.mat 에 저장해 두고, lane_perception.m · lane_cand.m 이 바뀌지 않았으면
%     캐시를 읽고 state(lane_std_core)·그리기만 다시 한다 (state 만 고쳤을 때 약 3분, 캐시 없으면 약 12분)
% 사용: make_applied_video   ·   make_applied_video(50)  (파일마다 앞 50프레임만, 시험·캐시 안 씀)
    if nargin < 1 || isempty(nMax), nMax = inf; end
    here = fileparts(mfilename('fullpath')); root = fileparts(fileparts(here));
    addpath(fullfile(root, 'camera_lane_selection', 'matlab', '1_m파일'));
    vdir = fullfile(root, '표준영상');
    parts = {'표준데이터_20261204_0801_교내1바퀴_1of2_000100-003750_5fps', 100; '표준데이터_20261204_0801_교내1바퀴_2of2_003751-007400_5fps', 3751};
    cam = struct('fx', 516.9537, 'fy', 516.8018, 'cx', 331.5627, 'cy', 191.5408, 'H', 1.1, 'pitch', 0.6 * pi / 180); X = (2.35:0.1:7)';
    clear lane_std_core lane_cand
    mf = fullfile(root, 'camera_lane_selection', 'matlab', '1_m파일'); key = [key_(fullfile(mf, 'lane_perception.m')) '|' key_(fullfile(mf, 'lane_cand.m'))];
    cf = fullfile(here, '_cache', 'cand_cache.mat'); useC = false;
    if isinf(nMax) && isfile(cf), CC = load(cf); useC = isfield(CC, 'key') && strcmp(CC.key, key); end
    if ~useC, CC = struct('key', key, 'frame', zeros(7301, 1), 'n', zeros(7301, 1), 'P', zeros(7301, 8, 4), 'Xr', zeros(7301, 8, 2), 'C', zeros(7301, 8)); end
    fprintf('후보 캐시: %s\n', string(useC));
    stamp = char(datetime('now', 'Format', 'yyyyMMdd_HHmm'));                       % 이름: 날짜_시간(분)_1|2
    for ip = 1:size(parts, 1)
        vr = VideoReader(fullfile(vdir, [parts{ip, 1} '.mp4'])); f0 = parts{ip, 2};
        out = fullfile(here, sprintf('%s_%d.mp4', stamp, ip)); tmp = strrep(out, '.mp4', '_작성중.mp4');
        vw = VideoWriter(tmp, 'MPEG-4'); vw.FrameRate = 5; vw.Quality = 95; open(vw);
        rows = zeros(0, 14); k = 0; tic;
        while hasFrame(vr) && k < nMax
            rgb = readFrame(vr); fr = f0 + k; k = k + 1;
            j = fr - 99;                                                                 % 캐시 행 (프레임 100 = 1행)
            if useC
                n = CC.n(j); P = squeeze(CC.P(j, :, :)); Xr = squeeze(CC.Xr(j, :, :)); C = CC.C(j, :)';
            else
                prob = lane_perception('prob', rgb);
                [n, P, Xr, C] = lane_cand('run', prob, fr);
                CC.frame(j) = fr; CC.n(j) = n; CC.P(j, :, :) = P; CC.Xr(j, :, :) = Xr; CC.C(j, :) = C(:)';
            end
            [valid, ~, sL, sR, tl, tr, W] = lane_std_core(fr, n, P, Xr, C, 0.2, 1.0, 0);
            img = draw_(rgb, tl, X, cam, [20 70 255], sL == 0); img = draw_(img, tr, X, cam, [255 130 0], sR == 0);
            img = label_(img, sprintf('frame %d  cand %d  srcL %d srcR %d  W %.2f  L1 a0 %+.2f  R1 a0 %+.2f', fr, n, sL, sR, W, tl(1), tr(1)));
            writeVideo(vw, img); rows(end + 1, :) = [fr n valid sL sR tl tr W]; %#ok<AGROW>
            if mod(k, 500) == 0, fprintf('%s %d (%.0f s)\n', parts{ip, 1}(end - 15:end), k, toc); end
        end
        close(vw); movefile(tmp, out, 'f');
        writetable(array2table(rows, 'VariableNames', {'frame', 'nCand', 'valid', 'srcL', 'srcR', 'tl0', 'tl1', 'tl2', 'tl3', 'tr0', 'tr1', 'tr2', 'tr3', 'W'}), strrep(out, '.mp4', '.csv'));
        fprintf('저장: %s (%d프레임, %.0f s)\n', out, k, toc);
    end
    if ~useC && isinf(nMax), if ~isfolder(fileparts(cf)), mkdir(fileparts(cf)); end, save(cf, '-struct', 'CC'); fprintf('후보 캐시 저장: %s\n', cf); end
end

function k = key_(f)                                                                 % 파일이 바뀌었는지 판단: 파일 내용의 MD5 (수정 시각이 바뀌어도 내용이 같으면 같은 키)
    fid = fopen(f, 'r'); b = fread(fid, inf, '*uint8'); fclose(fid);
    s = native2unicode(b', 'UTF-8'); b = unicode2native(regexprep(s, '(?m)^%[ \t]*최신화:[^\n]*\n', ''), 'UTF-8')';   % '% 최신화:' 줄은 빼고 비교 (날짜만 바꿔도 캐시 유지)
    md = java.security.MessageDigest.getInstance('MD5'); h = typecast(md.digest(b), 'uint8');
    [~, nm, ex] = fileparts(f); k = [nm ex ':' lower(reshape(dec2hex(h)', 1, []))];
end

function img = draw_(img, p, X, cam, col, dashed)                                    % 지면 선 → 카메라 화면 (가상선은 점선)
    if any(isnan(p)), return; end
    Y = p(1) + p(2) * X + p(3) * X .^ 2 + p(4) * X .^ 3;
    sp = sin(cam.pitch); cp = cos(cam.pitch); zc = X * cp + cam.H * sp;
    u = cam.cx + cam.fx * (-Y ./ zc); v = cam.cy + cam.fy * ((-X * sp + cam.H * cp) ./ zc);
    [h, w, ~] = size(img); cnt = 0;
    for q = 1:numel(u) - 1
        m = max(2, ceil(hypot(u(q + 1) - u(q), v(q + 1) - v(q)))); uu = round(linspace(u(q), u(q + 1), m)); vv = round(linspace(v(q), v(q + 1), m));
        for t = 1:numel(uu)
            if dashed && mod(floor(cnt / 8), 2) == 1, cnt = cnt + 1; continue; end, cnt = cnt + 1;
            for dv = -1:1, for du = -1:1
                a = vv(t) + dv; b = uu(t) + du; if a >= 1 && a <= h && b >= 1 && b <= w, img(a, b, :) = reshape(uint8(col), 1, 1, 3); end
            end, end
        end
    end
end

function img = label_(img, txt)
    img(1:22, :, :) = img(1:22, :, :) / 3;
    try, img = insertText(img, [4 2], txt, 'FontSize', 13, 'TextColor', 'white', 'BoxOpacity', 0); catch, end
end
