function varargout = lc_v3(stage, varargin)
%#codegen
% LANE_CAND  차선 후보 생성기 (LaneCand) — 차선 확률맵 → BEV → 후보 점 → 순차 RANSAC 다중 차선 → 후보 다항식. (lane_bev_transform + lane_bev_fit 을 Simulink/C 코드 생성용으로 통합, 1개 m파일)
%   출력(후보 다항식 8개)은 그대로 스테이트머신(LaneSTD, lane_std_sl)의 입력이 된다.   차량 좌표: X 전방, Y 좌측 (m).  Y = a0 + a1 X + a2 X² + a3 X³
%   이 파일 하나에 모든 단계가 들어 있다. 첫 인자 stage 로 단계를 고른다 (Simulink 의 각 블록이 단계 하나씩 부름):
%     [nCand, candP, candXr, candConf] = lc_v3('run', prob, frame)   % 전체 한 번에 (MATLAB 에서 바로 쓰기 / 검증용). 단계 'bev'→'points'→(차선 8번: 'ransac'→'fit'→'validate')→'collect' 와 같은 결과
%     bevP = lc_v3('bev', prob)                                     % ① BEV 변환: 확률맵(384×672) → 지면 격자(233×301, X 2.35~7 m · Y ±3 m · 0.02 m/px)
%     [pts, pw, nPts] = lc_v3('points', bevP)                        % ② 후보 점: 확률 > 0.5 인 행별 선분 중심(도색 폭 0.03~0.45 m), 행 간격 0.08 m, 최대 512개
%     [best, ok] = lc_v3('ransac', k, pts, pw, nPts, left, alive, frame)   % ③-a 순차 RANSAC k번째 차선: 400회 탐색 + 재적합 2회로 인라이어 집합
%     [ii, cf, xr, n] = lc_v3('fit', pts, best, ok)                  % ③-b 점 간격 1.5 m 초과 조각 정리(MaxGap) → 3차 피팅, 길이 1.8 m 미만은 직선(ShortSpan)
%     [lane, leftNext] = lc_v3('validate', pts, pw, ii, cf, xr, n, left, ok)   % ③-c 검증(길이·점 수·기울기·곡률·잔차) + 인정된 차선 주변 0.5 m 점 제거(Suppress)
%     [nCand, candP, candXr, candConf] = lc_v3('collect', lane1, ..., lane8)   % ④ 왼쪽(Y 큰 것)→오른쪽 순으로 정렬해 후보 목록 만들기
%     [nCand, candP, candXr, candConf, did] = lc_v3('retry', bevP, frame, nCand, candP, candXr, candConf)   % ⑤ (12-07) 한쪽만 잡히면 빠진 쪽을 낮은 문턱으로 다시
%   2026-12-07 ⑤ 재탐색: 강한 후보(신뢰도 ≥ StrongConf 0.25 · 길이 ≥ StrongSpan 2.5 m = lane_std_core 의 약한 후보 기준)가 차량 한쪽에만 있으면
%     점 확률 문턱을 ThrLow(0.3)로 낮춰 ②~④를 다시 하고, 빠진 쪽 후보만 새 결과로 바꾼다 (잡힌 쪽은 그대로). 'run' 에 포함, Simulink lane_cand_sl 에는 아직 없음.
%     lc_v3('run', '002502_prob.png')                               % (MATLAB 전용) 확률맵 PNG 파일 이름만 줘도 됨: 현재 폴더 → 이 파일 폴더 → 프로젝트 루트(및 lane_mask/)에서 찾고, 프레임 번호는 이름에서 읽음
%   주의: 난수는 (프레임 번호, 차선 번호)로 시드하는 고정 생성기라 프레임마다 결과가 정해져 있다 (MATLAB randperm 과 같은 난수열은 아님 → 같은 차선이라도 인라이어 경계의 아주 작은 차이가 날 수 있음).
%   2026-12-06 수정 1 (라인 셀렉션 오류): 연석이 두 줄(위·아래 모서리, 약 0.2 m 간격)로 잡히면 RANSAC·3차 피팅이 두 줄을 섞어 기울기·곡률 검사에서 떨어져 후보가 안 나왔음
%     → ② 후보 점에서 같은 행의 Merge(0.35 m) 안 두 선분은 점 하나(차량 축에서 먼 쪽)로, ③-c 3차가 검사에서 떨어지면 직선으로 다시 검사. 원본은 ../00_백업_원본/m파일/lane_cand.m
%   2026-12-06: cfg H 0.98 → 1.2 (실차 생성 코드를 만들 때 값과 같게. 0.98 로 생성하면 MATLAB Coder 가 영상 세로 범위 검사를 지워서 1.1 m 실행 때 범위 밖을 읽음).
%     실제 높이·피치는 생성 C++ 의 lane_cand_set_camera 로 정함 (02_생성코드/patch_cand_camera.py)
%   설정은 맨 아래 cfg_() 상수. 입력 확률맵은 모델 출력(0~1). 신경망 추론은 이 파일에 포함하지 않음.
    switch stage
        case 'run'
            if coder.target('MATLAB')
                [pr, fr] = run_args_(varargin);                                       % MATLAB 에서는 확률맵 파일 이름만 줘도 됨
            else
                pr = varargin{1}; fr = varargin{2};
            end
            [varargout{1:4}] = run_(pr, fr);
        case 'bev'
            varargout{1} = bev_(varargin{1});
        case 'points'
            if numel(varargin) >= 2, [varargout{1:3}] = points_(varargin{1}, varargin{2}); else, [varargout{1:3}] = points_(varargin{1}, cfg_().Thr); end   % 두 번째 인자 = 점 확률 문턱 (생략 시 Thr)
        case 'ransac'
            [varargout{1:2}] = ransac_(varargin{1}, varargin{2}, varargin{3}, varargin{4}, varargin{5}, varargin{6}, varargin{7});
        case 'fit'
            [varargout{1:4}] = fit_(varargin{1}, varargin{2}, varargin{3});
        case 'validate'
            [varargout{1:2}] = validate_(varargin{1}, varargin{2}, varargin{3}, varargin{4}, varargin{5}, varargin{6}, varargin{7}, varargin{8});
        case 'collect'
            [varargout{1:4}] = collect_(varargin{1}, varargin{2}, varargin{3}, varargin{4}, varargin{5}, varargin{6}, varargin{7}, varargin{8});
        case 'retry'
            [varargout{1:5}] = retry_(varargin{1}, varargin{2}, varargin{3}, varargin{4}, varargin{5}, varargin{6});
    end
end

% ================================================================ 설정 (상수)
function cfg = cfg_()
    cfg = struct('Xmax', 9, 'Xmin', 2.35, 'Yhalf', 3, 'Res', 0.02, 'fx', 516.9537, 'fy', 516.8018, 'cx', 331.5627, 'cy', 191.5408, 'H', 1.1, 'pitchDeg', 0.6, ...
        'Thr', 0.5, 'XuseMin', 2.4, 'XuseMax', 9, 'RowStep', 0.08, 'WMin', 0.03, 'WMax', 0.45, 'MaxPts', 512, 'MaxLanes', 8, 'Tol', 0.12, 'MinPoints', 12, 'MinSpan', 1.0, ...
        'MaxGap', 1.5, 'ShortSpan', 1.8, 'Suppress', 0.5, 'nIt', 400, 'Merge', 0.35, ...   % Merge(12-06 수정 1): 같은 행 두 줄을 한 점으로 합치는 거리 (m)
        'ThrLow', 0.3, 'StrongConf', 0.25, 'StrongSpan', 2.5);   % (12-07) 한쪽만 잡힐 때 재탐색 문턱 · 강한 후보 기준 (lane_std_core 의 WeakConf·WeakSpan 과 같게)
end

% ================================================================ 전체 한 번에
function [nCand, candP, candXr, candConf] = run_(prob, frame)
    cfg = cfg_(); bevP = bev_(prob);
    [nCand, candP, candXr, candConf] = find_(bevP, frame, cfg.Thr);                     % ②~④ 문턱 Thr(0.5)
    [nCand, candP, candXr, candConf] = retry_(bevP, frame, nCand, candP, candXr, candConf);   % ⑤ (12-07) 한쪽만 잡히면 빠진 쪽을 ThrLow(0.3)로
end

function [nCand, candP, candXr, candConf] = find_(bevP, frame, thr)                  % ②~④: 후보 점 → 순차 RANSAC 8회 → 정렬
    cfg = cfg_(); [pts, pw, nPts] = points_(bevP, thr); left = ones(cfg.MaxPts, 1); alive = 1; L = zeros(8, 9);
    for k = 1:cfg.MaxLanes
        [best, ok] = ransac_(k, pts, pw, nPts, left, alive, frame); alive = ok;
        [ii, cf, xr, n] = fit_(pts, best, ok); [L(k, :), left] = validate_(pts, pw, ii, cf, xr, n, left, ok);
    end
    [nCand, candP, candXr, candConf] = collect_(L(1, :), L(2, :), L(3, :), L(4, :), L(5, :), L(6, :), L(7, :), L(8, :));
end

% ================================================================ ⑤ (12-07) 한쪽만 잡히면 빠진 쪽을 낮은 문턱으로 다시
function [nCand, candP, candXr, candConf, did] = retry_(bevP, frame, nCand, candP, candXr, candConf)
    cfg = cfg_(); did = 0; hasL = false; hasR = false;
    for i = 1:nCand                                                                  % 강한 후보(라인 셀렉션에서 버려지지 않을 후보)가 어느 쪽에 있나 (X = 3 m 에서 Y 부호)
        if candConf(i) >= cfg.StrongConf && candXr(i, 2) - candXr(i, 1) >= cfg.StrongSpan
            if y3_(candP(i, :)) > 0, hasL = true; else, hasR = true; end
        end
    end
    if hasL && hasR, return; end
    if ~hasL && ~hasR                                                                % [실험] 둘 다 없으면 낮은 문턱 결과를 통째로
        [n2, P2, X2, C2] = find_(bevP, frame, cfg.ThrLow); if n2 > 0, nCand = n2; candP = P2; candXr = X2; candConf = C2; did = 1; end, return
    end
    [n2, P2, X2, C2] = find_(bevP, frame, cfg.ThrLow);
    L = zeros(8, 9); m = 0;
    for i = 1:nCand                                                                  % 잡힌 쪽 후보는 그대로
        lft = y3_(candP(i, :)) > 0; if lft == hasL && m < 8, m = m + 1; L(m, :) = [1 candP(i, :) candXr(i, :) candConf(i) 0]; end
    end
    for i = 1:n2                                                                     % 빠진 쪽 후보는 낮은 문턱 결과로
        lft = y3_(P2(i, :)) > 0; if lft ~= hasL && m < 8, m = m + 1; L(m, :) = [1 P2(i, :) X2(i, :) C2(i) 0]; end
    end
    [nCand, candP, candXr, candConf] = collect_(L(1, :), L(2, :), L(3, :), L(4, :), L(5, :), L(6, :), L(7, :), L(8, :)); did = 1;
end

function y = y3_(p), y = ((p(4) * 3 + p(3)) * 3 + p(2)) * 3 + p(1); end              % 후보의 Y(X = 3 m)

% ================================================================ ① BEV 변환
function bevP = bev_(prob)
    persistent U V
    cfg = cfg_(); nr = round((cfg.Xmax - cfg.Xmin) / cfg.Res) + 1; nc = 301;
    if isempty(U)                                                                    % 지면 격자 → 원본 픽셀 대응표 (처음 한 번만)
        U = zeros(nr, nc); V = zeros(nr, nc); p = cfg.pitchDeg * pi / 180; sp = sin(p); cp = cos(p);
        for r = 1:nr
            X = cfg.Xmax - (r - 1) * cfg.Res; zc = X * cp + cfg.H * sp;
            for c = 1:nc
                Y = cfg.Yhalf - (c - 1) * cfg.Res; U(r, c) = cfg.cx + cfg.fx * (-Y / zc); V(r, c) = cfg.cy + cfg.fy * ((-X * sp + cfg.H * cp) / zc);
            end
        end
    end
    P = round(prob * 65535) / 65535; bevP = zeros(nr, nc); [h, w] = size(P);          % 저장 영상(16비트)과 같은 양자화 (경계 0.5 판정을 기준 결과와 맞추기 위함)
    for r = 1:nr
        for c = 1:nc
            u = U(r, c); v = V(r, c);
            if u >= 1 && u <= w && v >= 1 && v <= h
                u0 = min(floor(u), w - 1); v0 = min(floor(v), h - 1); du = u - u0; dv = v - v0;
                bevP(r, c) = round(65535 * ((1 - dv) * ((1 - du) * P(v0, u0) + du * P(v0, u0 + 1)) + dv * ((1 - du) * P(v0 + 1, u0) + du * P(v0 + 1, u0 + 1)))) / 65535;
            end
        end
    end
end

% ================================================================ ② 후보 점
function [pts, pw, nPts] = points_(bevP, thr)                                  % thr = 점 확률 문턱 (Thr 0.5, 재탐색 때 ThrLow 0.3)
    cfg = cfg_(); pts = zeros(cfg.MaxPts, 2); pw = zeros(cfg.MaxPts, 1); nPts = 0; step = max(1, round(cfg.RowStep / cfg.Res)); [nr, nc] = size(bevP);
    for r = 1:step:nr
        X = cfg.Xmax - (r - 1) * cfg.Res; if X < cfg.XuseMin || X > cfg.XuseMax, continue; end
        c = 1;
        while c <= nc
            if bevP(r, c) > thr
                s = c; while c <= nc && bevP(r, c) > thr, c = c + 1; end
                t = c - 1; wm = (t - s + 1) * cfg.Res;                              % 연속 구간 s..t 와 실제 폭(m)
                if wm >= cfg.WMin && wm <= cfg.WMax && nPts < cfg.MaxPts
                    acc = 0; for j = s:t, acc = acc + bevP(r, j); end
                    Yn = cfg.Yhalf - ((s + t) / 2 - 1) * cfg.Res;
                    if nPts > 0 && pts(nPts, 1) == X && abs(Yn - pts(nPts, 2)) < cfg.Merge   % (12-06 수정 1) 같은 행에서 바로 옆(Merge 안) 선분 = 한 선이 두 줄로 잡힌 것 (연석 위·아래 모서리)
                        if abs(Yn) > abs(pts(nPts, 2)), pts(nPts, 2) = Yn; pw(nPts) = acc / (t - s + 1); end   %   → 점 하나만: 차량 축에서 먼 쪽 (가까이서 남는 줄과 이어지게)
                    else
                        nPts = nPts + 1; pts(nPts, :) = [X, Yn]; pw(nPts) = acc / (t - s + 1);
                    end
                end
            else
                c = c + 1;
            end
        end
    end
end

% ================================================================ ③-a 순차 RANSAC (k번째 차선의 인라이어 집합)
function [best, ok] = ransac_(k, pts, pw, nPts, left, alive, frame) %#ok<INUSL>
    cfg = cfg_(); N = cfg.MaxPts; best = zeros(N, 1); ok = 0; if alive <= 0, return; end
    list = ones(N, 1); n = 0; X = zeros(N, 1); Y = zeros(N, 1);                      % 아직 안 쓴 점만 앞에서부터 모음 (뒤쪽은 자리 채움)
    for i = 1:nPts, if left(i) > 0, n = n + 1; list(n) = i; X(n) = pts(i, 1); Y(n) = pts(i, 2); end, end
    if n < cfg.MinPoints, return; end
    vm = (1:N)' <= n; bestN = 0; bestI = false(N, 1); st = mod(frame * 2654435761 + k * 40503 + 12345, 4294967296); s = zeros(1, 4);
    for it = 1:cfg.nIt
        for q = 1:4                                                                  % 서로 다른 점 4개 뽑기
            dup = true;
            while dup
                st = mod(1664525 * st + 1013904223, 4294967296); s(q) = floor(st / 4294967296 * n) + 1; dup = false; for z = 1:q - 1, if s(z) == s(q), dup = true; end, end
            end
        end
        xs = X(s); if max(xs) - min(xs) < 1.0, continue; end
        c = [xs .^ 3 xs .^ 2 xs ones(4, 1)] \ Y(s); if any(~isfinite(c)), continue; end
        inl = (abs(((c(1) * X + c(2)) .* X + c(3)) .* X + c(4) - Y) < cfg.Tol) & vm; ni = nnz(inl); if ni > bestN, bestN = ni; bestI = inl; end
    end
    if bestN < cfg.MinPoints, return; end
    for rep = 1:2                                                                    % 재적합: 인라이어로 다시 맞추고 인라이어 다시 고르기
        m = double(bestI); c = ([X .^ 3 X .^ 2 X ones(N, 1)] .* m) \ (Y .* m); bestI = (abs(((c(1) * X + c(2)) .* X + c(3)) .* X + c(4) - Y) < cfg.Tol) & vm; if nnz(bestI) < 5, break; end
    end
    for q = 1:n, if bestI(q), best(list(q)) = 1; end, end
    ok = 1;
end

% ================================================================ ③-b 조각 정리(MaxGap) + 3차 피팅 (ShortSpan 미만은 직선)
function [ii, cf, xr, n] = fit_(pts, best, ok)
    cfg = cfg_(); N = cfg.MaxPts; ii = best; cf = zeros(1, 4); xr = zeros(1, 2); n = 0; if ok <= 0, return; end
    xm = pts(:, 1); for q = 1:N, if best(q) <= 0, xm(q) = inf; end, end
    [xsrt, ord] = sort(xm); m = nnz(best > 0);   % 고른 점의 X 를 오름차순으로 (앞 m개가 유효)
    seg = zeros(N, 1); seg(1) = 1; for q = 2:m, seg(q) = seg(q - 1) + double(xsrt(q) - xsrt(q - 1) > cfg.MaxGap); end
    nseg = seg(m);
    if nseg > 1                                                                      % 점 사이 간격이 MaxGap 을 넘는 곳에서 조각내고, 가장 큰 조각과 점 5개 이상 조각만 남김
        cnt = zeros(N, 1); for q = 1:m, cnt(seg(q)) = cnt(seg(q)) + 1; end
        mk = 1; for q = 2:nseg, if cnt(q) > cnt(mk), mk = q; end, end
        ii = zeros(N, 1); for q = 1:m, if seg(q) == mk || cnt(seg(q)) >= 5, ii(ord(q)) = 1; end, end
    end
    msk = double(ii > 0); X = pts(:, 1); Y = pts(:, 2); n = nnz(msk); lo = inf; hi = -inf;
    for q = 1:N, if msk(q) > 0, lo = min(lo, X(q)); hi = max(hi, X(q)); end, end
    xr = [lo hi];
    if hi - lo < cfg.ShortSpan
        c = ([X ones(N, 1)] .* msk) \ (Y .* msk); cf = [c(2) c(1) 0 0];             % 직선 (a0 = 절편, a1 = 기울기)
    else
        c = ([X .^ 3 X .^ 2 X ones(N, 1)] .* msk) \ (Y .* msk); cf = [c(4) c(3) c(2) c(1)];
    end
end

% ================================================================ ③-c 검증 + 주변 점 제거
function [lane, leftNext] = validate_(pts, pw, ii, cf, xr, n, left, ok)
    cfg = cfg_(); N = cfg.MaxPts; lane = zeros(1, 9); leftNext = left; if ok <= 0, return; end
    msk = ii > 0; X = pts(:, 1); Y = pts(:, 2); for q = 1:N, if msk(q), leftNext(q) = 0; end, end                  % 이 선에 쓴 점은 다음 차선 후보에서 제외 (검증 통과 여부와 무관)
    yh = ((cf(4) * X + cf(3)) .* X + cf(2)) .* X + cf(1); res = (yh - Y) .* double(msk); rms = sqrt(sum(res .^ 2) / n);
    valid = (xr(2) - xr(1)) >= cfg.MinSpan && n >= cfg.MinPoints && abs(cf(2)) < 0.8 && abs(cf(3)) < 0.15 && rms < cfg.Tol;
    if ~valid && (xr(2) - xr(1)) >= cfg.MinSpan && n >= cfg.MinPoints && cf(3) ~= 0  % (12-06 수정 1) 3차가 기울기·곡률·잔차 검사에서 떨어지면 직선으로 다시 맞춰 한 번 더 검사
        m = double(msk); c = ([X ones(N, 1)] .* m) \ (Y .* m); cf = [c(2) c(1) 0 0];   %   (3~7 m 짧은 구간의 3차는 조금만 휘어도 X=0 쪽 기울기가 커짐)
        yh = cf(2) * X + cf(1); res = (yh - Y) .* m; rms = sqrt(sum(res .^ 2) / n);
        valid = abs(cf(2)) < 0.8 && rms < cfg.Tol;
    end
    if valid
        lane = [1 cf xr (sum(pw .* double(msk)) / n) * min(1, (xr(2) - xr(1)) / 8) n];
        near = abs(yh - Y) < cfg.Suppress & X >= xr(1) - 1 & X <= xr(2) + 1; for q = 1:N, if near(q), leftNext(q) = 0; end, end
    end
end

% ================================================================ ④ 정렬해서 후보 목록으로
function [nCand, candP, candXr, candConf] = collect_(l1, l2, l3, l4, l5, l6, l7, l8)
    L = [l1; l2; l3; l4; l5; l6; l7; l8]; nCand = 0; candP = zeros(8, 4); candXr = zeros(8, 2); candConf = zeros(8, 1); y3 = -inf(8, 1);
    for q = 1:8, if L(q, 1) > 0, y3(q) = ((L(q, 5) * 3 + L(q, 4)) * 3 + L(q, 3)) * 3 + L(q, 2); end, end   % 선의 Y(X=3) (왼쪽일수록 큼)
    used = false(8, 1);
    for r = 1:8
        bq = 0; bv = -inf; for q = 1:8, if L(q, 1) > 0 && ~used(q) && y3(q) > bv, bv = y3(q); bq = q; end, end
        if bq == 0, break; end
        used(bq) = true; nCand = nCand + 1; candP(nCand, :) = L(bq, 2:5); candXr(nCand, :) = L(bq, 6:7); candConf(nCand) = L(bq, 8);
    end
end

% ================================================================ (MATLAB 전용) 'run' 입력 정리: 확률맵 배열 + 프레임 번호, 또는 확률맵 PNG 파일 이름
function [prob, frame] = run_args_(a)
    use = sprintf(['사용법:\n  [nCand, candP, candXr, candConf] = lc_v3(''run'', prob, frame)      prob = 384x672 확률맵(0~1), frame = 프레임 번호\n' ...
        '  [nCand, candP, candXr, candConf] = lc_v3(''run'', ''002502_prob.png'')   확률맵 PNG 파일 이름 (프레임 번호는 이름에서 읽음)']);
    if isempty(a), error(use); end
    prob = a{1}; frame = NaN; if numel(a) >= 2, frame = a{2}; end
    if ischar(prob) || isstring(prob)
        nm = char(prob); here = fileparts(mfilename('fullpath')); root = fileparts(here); c = {nm, fullfile(here, nm), fullfile(root, nm), fullfile(root, 'lane_mask', nm), fullfile('lane_mask', nm)}; f = '';
        for q = 1:numel(c), if isfile(c{q}), f = c{q}; break; end, end
        if isempty(f), error('확률맵 파일을 찾을 수 없습니다: %s (현재 폴더 → 이 파일 폴더 → 프로젝트 루트 → lane_mask/ 순으로 찾음)', nm); end
        tk = regexp(nm, '(\d+)(_prob)?(\.png)?$', 'tokens', 'once'); if isnan(frame) && ~isempty(tk), frame = str2double(tk{1}); end
        prob = double(imread(f)) / 65535;
    end
    if ~isnumeric(prob) || ~isequal(size(prob), [384 672]), error([use newline '확률맵은 384x672 숫자 배열이어야 합니다.']); end
    if isnan(frame), error([use newline '프레임 번호(frame)가 필요합니다.']); end
end
