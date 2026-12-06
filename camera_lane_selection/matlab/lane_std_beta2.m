function varargout = lane_std_beta2(in, varargin)
% LANE_STD_BETA2  차선 STD(상태 머신) 베타2 — 입력은 lane_bev_fit 의 후보 다항식. (lane_bev_select 역할 + 후보정, 자체 완결 1파일, 모델 없음)
%
%   INPUT : 한 프레임의 후보 차선들(다항식 계수 a0..a3, X 범위, conf) · 프레임 번호 · 속도(m/s) · yaw 레이트(°/s, 좌회전 +) · depth(아직 안 씀)
%   OUTPUT: out.L = [a0 a1 a2 a3] (L1), out.R (R1), out.C (중심선), out.state ...  (lane_std_beta 와 같은 필드)   Y = a0 + a1 X + a2 X^2 + a3 X^3  (X 전방, Y 좌측, m)
%   STD 하는 일: ⑤ 선정(쌍 찾기 → 한쪽만이면 차량 축 기준 → 융합 → 가상 차선 → 예측 유지) + 후보정(PreRules / PostRules). 모델·BEV·후보 점·RANSAC 은 lane_bev_fit 까지에서 끝냄.
%
% 사용:
%   lane_std_beta2('reset')                                   % 상태 초기화 + 설정 되돌림. 옵션: lane_std_beta2('reset','MaxCoast',10,'PostRules',{'Guard'})
%   ── 프레임 하나씩 (실시간 구조, 앞 프레임 상태를 이어 씀) ──
%   out = lane_std_beta2('lane_bev_fit/lane_poly.csv', 3000)  % 파일 이름 + 프레임 번호 (현재 폴더 → m파일 폴더 → 프로젝트 루트(MATLAB 폴더) 및 그 안의 lane_bev_fit 순으로 찾음. 폴더 이름도 됨. .mat 이 같이 있으면 그것을 씀)
%   out = lane_std_beta2(cand, frameNo, v, yawDeg)            % cand = 구조체 배열(p=[a0..a3], xr=[xmin xmax], conf) 또는 표(a0..a3,x_min,x_max,conf 열) 한 프레임분
%   ── 전체를 한 번에 (앞뒤 프레임을 보는 후보정 포함, 기존 lane_bev_select 와 같은 결과) ──
%   [outs, T] = lane_std_beta2('batch', 'lane_bev_fit/lane_poly.mat', 'Range',[3000 3200], 'Csv','lane_select_std.csv')
%   [outs, T, T7] = lane_std_beta2('batch', ...)             % T7 = 2차 시스템(T7 후처리) 입력 형식 표 (srcL/srcR 숫자 1/2/0). 프레임 단위 출력 out.t7 도 같은 형식(in.frame/srcL/srcR/tl/tr/W/dtIn/speed/yawRate)
%   lane_std_beta2('plot', out)                               % 결과 그림 / lane_std_beta2('options') 현재 설정 보기
%   ── 실시간 후보정 (LiveRules) ──  프레임 하나씩 호출에서도 MinRun 을 쓰려면 "늦게 확정"한다: 기본 LiveRules={'MinRun'} → 출력이 (MinRun-1)=2프레임 늦다.
%     out = lane_std_beta2(...) 은 **2프레임 전 프레임의 확정 결과**를 돌려준다 (out.frame 으로 확인; 처음 2번 호출은 []). 영상이 끝나면 outs = lane_std_beta2('flush') 로 남은 프레임을 받는다.
%     번호가 끊기면 대기 중인 프레임은 후보정 없이 먼저 내보내고(여러 개일 수 있음 → 결과는 구조체 배열) 상태를 초기화한다. 지연 없이 쓰려면 'reset','LiveRules',{} (이때 MinRun 없음).
%
% 후보정 구성 (바꾸기 쉽게 "이름 목록 + 규칙 함수" 로 분리):
%   PreRules  = {'LinConf'}         후보를 선정 전에 손보는 규칙 (한 프레임 안에서만 판단 → 프레임 단위 실시간에서도 사용)
%   LiveRules = {'MinRun'}          PostRules 중 실시간으로 옮긴 것 (지연 확정). 규칙 함수 live_<이름>_(ctx) + 필요한 지연 프레임 수 delay_<이름>_(o) 두 개를 쓰고 이름만 목록에 넣기
%   PostRules = {'Guard','MinRun'}  앞뒤 프레임을 보고 "이 프레임의 이 선을 버려라"를 정하는 규칙 ('batch' 에서만 적용. 순서대로 적용 → 규칙마다 직전 결과로 다시 돌려 판단)
%   규칙 켜기/끄기/순서 바꾸기 = 목록만 바꾸면 됨 (예: 'PostRules',{} 이면 후처리 없음).  새 규칙 추가 = 이 파일에 함수 하나 쓰고 이름만 목록에 넣기:
%     function C = pre_<이름>_(C, o)       C = 후보 구조체 배열(p, xr, conf, id) → 고친 C 반환
%     function [exL, exR] = post_<이름>_(ctx)  ctx.T(직전 실행 결과 표) · ctx.D/ctx.idx(후보) · ctx.o(설정) · ctx.exL/exR(프레임 → 버릴 후보 번호) → 갱신된 exL, exR 반환
%   LinConf(0.35)  신뢰도 낮은 후보는 곡률(a2,a3)을 버리고 직선으로        Guard(GuardThr 0.2, GuardK 3, GuardMaxCand 4, GuardMinSpan 2.0)  |a1(L)-a1(R)| 가 0.2 넘는 상태가 3프레임 이상 연속이면 그 구간 L1 버림
%   MinRun(3)      한쪽 실측이 3프레임 미만 연속이면 그 짧은 검출 버림
% 선정 설정: Speed 1.0 · YawRate 0 · FPS 5 · Alpha 0.7 · Gate 0.6 · MaxCoast 20 · AxisSingle true · AxisX 6 · WidthRange [2.5 4.5] · Wnom 3.5 · VirtualMode 'prev' · HoldMax 10 · SlopeBlend 0.8 · SelectMode 'nearest' · GapTol 0.3 · Degree 3
%
% out 필드: frame, state(both|left_only|right_only|coast|lost), init, L, R, C, xrL/xrR, srcL/srcR(measured|fused|virtual|predicted), W, conf, nCand, cand, pb(빈 값), nPts(NaN), ms(select 만 측정)
% 제한: 프레임 하나씩 모드에는 PostRules 중 MinRun 만 지연형(LiveRules)으로 들어 있다. Guard 는 아직 실시간용이 없다. 후보 선 번호는 그 프레임 목록의 순서(Lane ID 아님). 속도·yaw·차로 폭은 가정값, depth 는 자리만.
    persistent o st cache lv
    if isempty(o), o = defaults_(); st = struct('S', [], 'prevFr', -inf); lv = live_init_(); end
    if nargin >= 1 && (ischar(in) || isstring(in))
        key = char(in);
        switch lower(key)
            case 'reset', o = setopts_(defaults_(), varargin); st = struct('S', [], 'prevFr', -inf); cache = []; lv = live_init_(); if nargout > 0, varargout{1} = []; end, return
            case 'options', varargout{1} = o; return
            case 'flush', [outs, lv] = live_flush_(lv, o); varargout{1} = outs; return        % 영상이 끝났을 때 대기 중인 프레임을 모두 내보냄
            case 'plot', plot_(varargin{1}); return
            case 'batch', [outs, T] = batch_(varargin, o); varargout = {outs, T, t7table_(outs)}; varargout = varargout(1:max(1, nargout)); return
        end
        frame = []; if numel(varargin) >= 1, frame = varargin{1}; end
        if ~isempty(regexp(key, '^[^\\/]*\d+(_fit)?(\.png)?$', 'once')) && ~isfile(key) || (endsWith(lower(key), '.png') && isfile(key))      % 그림 이름(006693_fit.png, 006693 등) → 같은 폴더(또는 lane_bev_fit)의 lane_poly 에서 그 번호 프레임
            tk = regexp(key, '(\d+)(_fit)?(\.png)?$', 'tokens', 'once'); if isempty(frame), frame = str2double(tk{1}); end
            dd = fileparts(key); if isempty(dd) || ~isfile(fullfile(dd, 'lane_poly.mat')) && ~isfile(fullfile(dd, 'lane_poly.csv')), dd = 'lane_bev_fit'; end; key = dd;
        end
        [D, cache] = getfit_(key, cache);                                           % 파일 이름 + 프레임 번호
        if isempty(frame), frame = st.prevFr + 1; if ~isfinite(frame), frame = D.frames(1); end, end
        k = find(D.frames == frame, 1); if isempty(k), cands = struct('p', {}, 'xr', {}, 'conf', {}); else, cands = D.cands{k}; end
    else
        cands = tocands_(in); frame = []; if numel(varargin) >= 1, frame = varargin{1}; end
        if isempty(frame), frame = st.prevFr + 1; if ~isfinite(frame), frame = 1; end, end
    end
    cur = o; if numel(varargin) >= 2 && ~isempty(varargin{2}), cur.Speed = varargin{2}; end; if numel(varargin) >= 3 && ~isempty(varargin{3}), cur.YawRate = varargin{3}; end
    % depth (varargin{4}): 아직 사용 안 함 (오르막/내리막 보정용 자리)
    if ~isempty(o.LiveRules)                                                       % 실시간 후보정(LiveRules) 사용: 몇 프레임 늦게 확정해서 내보냄 (아래 live_* 함수)
        [outs, lv] = live_push_(lv, cands, frame, cur, o); st.prevFr = frame; varargout{1} = outs; return
    end
    tic; first = isempty(st.S) || isnan(frame) || frame - st.prevFr ~= 1;
    [res, st.S, Cl] = frame_(cands, frame, st.S, st.prevFr, cur, emp_(), emp_()); st.prevFr = frame;
    varargout{1} = mkout_(res, frame, first, Cl, toc * 1000);
end

% ================================================================ 설정
function o = defaults_()
    o = struct('Speed', 1.0, 'YawRate', 0, 'FPS', 5, 'Alpha', 0.7, 'Gate', 0.6, 'MaxCoast', 20, 'LinConf', 0.35, 'AxisSingle', true, 'AxisX', 6, 'WidthRange', [2.5 4.5], 'Wnom', 3.5, ...
        'VirtualMode', 'prev', 'HoldMax', 10, 'SlopeBlend', 0.8, 'SelectMode', 'nearest', 'GapTol', 0.3, 'Degree', 3, ...
        'GuardThr', 0.2, 'GuardK', 3, 'GuardMaxCand', 4, 'GuardMinSpan', 2.0, 'MinRun', 3, 'Verbose', true);
    o.PreRules = {'LinConf'}; o.PostRules = {'Guard', 'MinRun'}; o.LiveRules = {'MinRun'};
end
function o = setopts_(o, args)
    for q = 1:2:numel(args) - 1, if ~isfield(o, args{q}), error('알 수 없는 옵션: %s', args{q}); end; o.(args{q}) = args{q + 1}; end
end
function m = emp_(), m = containers.Map('KeyType', 'double', 'ValueType', 'double'); end

% ================================================================ 입력 정리
function c = tocands_(x)
    c = struct('p', {}, 'xr', {}, 'conf', {});
    if isempty(x), return; end
    if istable(x)
        for q = 1:height(x), c(q) = struct('p', [x.a0(q) x.a1(q) x.a2(q) x.a3(q)], 'xr', [x.x_min(q) x.x_max(q)], 'conf', x.conf(q)); end   %#ok<AGROW>
    elseif isstruct(x), c = strip_(x);
    else, error('후보는 구조체 배열(p, xr, conf) 또는 표(a0..a3, x_min, x_max, conf) 로 주세요.');
    end
end
function c = strip_(L)
    c = struct('p', {}, 'xr', {}, 'conf', {});
    for q = 1:numel(L), c(q) = struct('p', L(q).p(:)', 'xr', L(q).xr(:)', 'conf', L(q).conf); end   %#ok<AGROW>
end
function [D, cache] = getfit_(src, cache)
    p = resolve_(src);
    if ~isempty(cache) && strcmp(cache.path, p), D = cache.D; return; end
    D = loadfit_(p); cache = struct('path', p, 'D', D);
end
function p = resolve_(src)
    here = fileparts(mfilename('fullpath')); root = fileparts(here); c = {src, fullfile(here, src), fullfile(here, 'lane_bev_fit', src), fullfile(root, src), fullfile(root, 'lane_bev_fit', src)};
    for q = 1:numel(c)
        if isfolder(c{q}), for nm = {'lane_poly.mat', 'lane_poly.csv'}, f = fullfile(c{q}, nm{1}); if isfile(f), p = f; return; end, end
        elseif isfile(c{q}), p = c{q}; return; end
    end
    error('후보 파일을 찾을 수 없습니다: %s (현재 폴더 → m파일 폴더 → 프로젝트 루트(MATLAB 폴더) 및 그 안의 lane_bev_fit 순으로 찾음)', src);
end
function D = loadfit_(p)                                                            % lane_bev_fit 결과(lane_poly.mat 또는 .csv) → 프레임별 후보
    [d, nm, ext] = fileparts(p); mf = fullfile(d, [nm '.mat']);
    if strcmpi(ext, '.csv') && isfile(mf), p = mf; ext = '.mat'; end               % .mat 이 있으면 그것을 씀 (후보 0개 프레임까지 정확)
    if strcmpi(ext, '.mat')
        S0 = load(p); L = S0.lanes; D.frames = [L.frame]; D.cands = cell(1, numel(L)); for n = 1:numel(L), D.cands{n} = strip_(L(n).lane); end
    else
        T = readtable(p); fr = unique(T.frame)'; if numel(fr) > 1 && median(diff(fr)) == 1, fr = min(fr):max(fr); end     % csv 에 없는 프레임 = 후보 0개 프레임
        D.frames = fr; D.cands = cell(1, numel(fr)); for n = 1:numel(fr), D.cands{n} = tocands_(T(T.frame == fr(n), :)); end
    end
end

% ================================================================ 한 프레임 처리 (후보 → 후보정(Pre) → 선정)
function [res, S, Cl] = frame_(cands, f, S, prevFr, o, exL, exR)
    deg = o.Degree; dt = 1 / o.FPS; Cl = struct('p', {}, 'xr', {}, 'conf', {}, 'id', {});
    for q = 1:numel(cands), Cl(q) = struct('p', pad_(cands(q).p(:)', deg + 1), 'xr', cands(q).xr(:)', 'conf', cands(q).conf, 'id', q); end %#ok<AGROW>
    for r = 1:numel(o.PreRules), Cl = feval(str2func(['pre_' o.PreRules{r} '_']), Cl, o); end          % PreRules: 후보 손보기
    if isKey(exL, f), Cl = Cl([Cl.id] ~= exL(f)); end; if isKey(exR, f), Cl = Cl([Cl.id] ~= exR(f)); end   % PostRules 가 버리기로 한 후보
    tic; [res, S] = select_(Cl, f, S, prevFr, o, deg, dt); res.ms = toc * 1000;
end
function out = mkout_(res, f, first, Cl, ms)
    out = struct('frame', f, 'state', res.state, 'init', first && ~strcmp(res.state, 'lost'), 'L', row_(res.L), 'R', row_(res.R), 'C', row_(res.C), 'xrL', xr_(res.L), 'xrR', xr_(res.R), 'srcL', res.srcL, 'srcR', res.srcR, ...
                 'W', res.W, 'conf', res.conf, 'nCand', numel(Cl), 'cand', Cl, 'pb', [], 'nPts', NaN, 'ms', struct('model', NaN, 'bev', NaN, 'fit', NaN, 'select', ms));
    out.t7 = t7_(out);
end
function t = t7_(out)                                                               % 2차 시스템(T7 후처리) 입력 형식: 엑셀 T7_입력_필요항목 의 in.* 변수와 같은 이름·자료형
    t = struct('frame', out.frame, 'srcL', srcnum_(out.srcL), 'srcR', srcnum_(out.srcR), 'tl', out.L, 'tr', out.R, 'W', out.W, 'dtIn', NaN, 'speed', NaN, 'yawRate', NaN);
end
function n = srcnum_(s)                                                              % 1 실제 검출(measured/fused) · 2 추정(predicted) · 0 그 외(virtual·없음)
    if any(strcmp(s, {'measured', 'fused'})), n = 1; elseif strcmp(s, 'predicted'), n = 2; else, n = 0; end
end
function x = xr_(l), if isempty(l), x = [NaN NaN]; else, x = l.xr; end, end

% ================================================================ PreRules (후보 손보기) — 이름 pre_<이름>_
function C = pre_LinConf_(C, o)                                                     % 신뢰도 낮은 후보는 곡률(a2,a3)을 버리고 직선으로 다시 피팅
    if o.LinConf <= 0, return; end
    for q = 1:numel(C), if C(q).conf < o.LinConf && any(abs(C(q).p(3:end)) > 0), X = linspace(C(q).xr(1), C(q).xr(2), 20); C(q).p = pad_(fit_(X, ev_(C(q), X), 1), numel(C(q).p)); end, end
end


% ================================================================ LiveRules (실시간 후보정: 몇 프레임 늦게 확정) — 이름 live_<이름>_ / delay_<이름>_
%   동작: 새 프레임이 들어오면 대기열(Q)에 넣고, 확정된 상태(Sc)에서 대기열 전체를 가(假)계산한다. 대기열 맨 앞 프레임이 앞으로 D프레임을 더 볼 수 있게 되면
%         규칙(live_<이름>_)이 "맨 앞 프레임의 L/R 후보를 버릴지"를 정하고, 버리면 그 프레임만 다시 계산해서 확정·출력한다. 확정된 상태에서 다음 프레임이 이어진다.
function d = delay_MinRun_(o), d = max(0, o.MinRun - 1); end                         % 짧은 검출인지 알려면 앞으로 MinRun-1 프레임을 더 봐야 함
function [dropL, dropR] = live_MinRun_(ctx)                                         % 맨 앞 프레임이 MinRun 프레임 미만으로만 이어진 실측(앞뒤는 실측 아님)이고 반대쪽이 실측이면 그 쪽 후보를 버림
    o = ctx.o; dropL = false; dropR = false; if o.MinRun <= 1, return; end
    for side = 1:2
        if side == 1, rs = ctx.realL; ot = ctx.realR; else, rs = ctx.realR; ot = ctx.realL; end
        if ~(rs(1) && ot(1)), continue; end
        fr = ctx.frames; h = ctx.hist; k = numel(h); b = 0; pv = fr(1);
        while k >= 1 && h(k).frame == pv - 1 && h(k).real(side), b = b + 1; pv = h(k).frame; k = k - 1; end        % 이미 확정된 앞 프레임들 중 이어진 실측 수
        bb = k >= 1 && h(k).frame == pv - 1;                                         % 실측 구간 바로 앞 프레임이 (번호가 이어진) 비실측인가
        j = 2; while j <= numel(fr) && fr(j) == fr(j - 1) + 1 && rs(j), j = j + 1; end                              % 대기열에서 이어진 실측 수 = j-2
        bf = j <= numel(fr) && fr(j) == fr(j - 1) + 1;                               % 실측 구간 바로 뒤 프레임이 (번호가 이어진) 비실측인가
        if bb && bf && (b + 1 + (j - 2)) < o.MinRun, if side == 1, dropL = true; else, dropR = true; end, end
    end
end
function lv = live_init_(), lv = struct('Sc', [], 'prevFr', -inf, 'Q', struct('cands', {}, 'frame', {}, 'cur', {}), 'hist', struct('frame', {}, 'real', {})); end
function d = live_delay_(o)
    d = 0; for r = 1:numel(o.LiveRules), d = max(d, feval(str2func(['delay_' o.LiveRules{r} '_']), o)); end
end
function [outs, lv] = live_push_(lv, cands, f, cur, o)
    outs = []; last = -inf; if ~isempty(lv.Q), last = lv.Q(end).frame; elseif isfinite(lv.prevFr), last = lv.prevFr; end
    if isfinite(last) && (isnan(f) || f - last ~= 1)                                 % 번호가 끊김: 대기 중인 프레임은 후보정 없이 내보내고 초기화
        [outs, lv] = live_flush_(lv, o); lv.hist = lv.hist([]); lv.Sc = [];
    end
    lv.Q(end + 1) = struct('cands', cands, 'frame', f, 'cur', cur);
    D = live_delay_(o);
    while numel(lv.Q) >= D + 1, [out1, lv] = live_emit_(lv, o, true); outs = [outs out1]; end %#ok<AGROW>
end
function [outs, lv] = live_flush_(lv, o)
    outs = []; while ~isempty(lv.Q), [out1, lv] = live_emit_(lv, o, false); outs = [outs out1]; end %#ok<AGROW>
end
function [out, lv] = live_emit_(lv, o, haveFuture)
    n = numel(lv.Q); S = lv.Sc; pf = lv.prevFr; R = cell(1, n); Cls = cell(1, n); S1 = []; realL = false(1, n); realR = false(1, n);
    for i = 1:n                                                                      % 확정 상태에서 대기열 가(假)계산 (아직 아무것도 버리지 않음)
        it = lv.Q(i); [R{i}, S, Cls{i}] = frame_(it.cands, it.frame, S, pf, it.cur, emp_(), emp_()); pf = it.frame; if i == 1, S1 = S; end
        realL(i) = any(strcmp(R{i}.srcL, {'measured', 'fused'})); realR(i) = any(strcmp(R{i}.srcR, {'measured', 'fused'}));
    end
    f = lv.Q(1).frame; first = isempty(lv.Sc) || isnan(f) || f - lv.prevFr ~= 1; exL = emp_(); exR = emp_();
    if haveFuture
        ctx = struct('frames', [lv.Q.frame], 'realL', realL, 'realR', realR, 'hist', lv.hist, 'o', o); dropL = false; dropR = false;
        for r = 1:numel(o.LiveRules), [dl, dr] = feval(str2func(['live_' o.LiveRules{r} '_']), ctx); dropL = dropL || dl; dropR = dropR || dr; end
        if dropL, exL(f) = R{1}.lid; end; if dropR, exR(f) = R{1}.rid; end
    end
    if exL.Count + exR.Count > 0, [res, S1, Cl] = frame_(lv.Q(1).cands, f, lv.Sc, lv.prevFr, lv.Q(1).cur, exL, exR);       % 버릴 후보가 있으면 그 프레임만 다시 계산
    else, res = R{1}; Cl = Cls{1}; end
    out = mkout_(res, f, first, Cl, res.ms);
    lv.Sc = S1; lv.prevFr = f; lv.hist(end + 1) = struct('frame', f, 'real', [realL(1) realR(1)]); if numel(lv.hist) > 8, lv.hist = lv.hist(end - 7:end); end
    lv.Q(1) = [];
end

% ================================================================ PostRules (앞뒤 프레임 보고 버릴 후보 정하기) — 이름 post_<이름>_
function [exL, exR] = post_Guard_(ctx)                                              % 헤딩 가드: 좌우 a1(기울기) 차이가 계속 크면 그 구간의 L1 을 버림
    o = ctx.o; T = ctx.T; exL = ctx.exL; exR = ctx.exR; n = height(T); real_ = @(x) strcmp(x, 'measured') | strcmp(x, 'fused');
    cands = ctx.D.cands(ctx.idx); nc = cellfun(@numel, cands(:));
    ok = real_(T.left_src) & real_(T.right_src) & T.W >= o.WidthRange(1) & T.W <= o.WidthRange(2) & nc <= o.GuardMaxCand;       % 양쪽 실측, 폭 정상, 후보 수 적음
    sp = false(n, 1);
    for r = find(ok)', C = cands{r}; il = T.left_id(r); ir = T.right_id(r); sp(r) = il >= 1 && ir >= 1 && il <= numel(C) && ir <= numel(C) && diff(C(il).xr) >= o.GuardMinSpan && diff(C(ir).xr) >= o.GuardMinSpan; end
    hit = ok & sp & abs(T.left_a1 - T.right_a1) > o.GuardThr; r = 1;
    while r <= n
        if ~hit(r), r = r + 1; continue; end
        e = r; while e < n && hit(e + 1) && T.frame(e + 1) - T.frame(e) == 1, e = e + 1; end
        if e - r + 1 >= o.GuardK, for m = r:e, exL(T.frame(m)) = T.left_id(m); end, end
        r = e + 1;
    end
    if o.Verbose, fprintf('Guard: |L1-R1 a1 차이| > %.2f 가 %d프레임 이상 연속인 구간 %d프레임에서 L1 제외\n', o.GuardThr, o.GuardK, exL.Count); end
end
function [exL, exR] = post_MinRun_(ctx)                                             % 한쪽 실측이 MinRun 프레임 미만으로만 이어지면 그 짧은 검출을 버림 (반대쪽이 실측일 때만)
    o = ctx.o; T = ctx.T; exL = ctx.exL; exR = ctx.exR; if o.MinRun <= 1, return; end; real_ = @(x) strcmp(x, 'measured') | strcmp(x, 'fused'); fr2 = T.frame;
    for side = 1:2
        if side == 1, rs = real_(T.left_src); other = real_(T.right_src); ids = T.left_id; else, rs = real_(T.right_src); other = real_(T.left_src); ids = T.right_id; end
        r = 1; nIso = 0;
        while r <= numel(rs)
            if ~rs(r), r = r + 1; continue; end
            e = r; while e < numel(rs) && rs(e + 1) && fr2(e + 1) - fr2(e) == 1, e = e + 1; end
            bounded = r > 1 && e < numel(rs) && fr2(r) - fr2(r - 1) == 1 && fr2(e + 1) - fr2(e) == 1;                  % 앞뒤가 실제로 이어진 프레임일 때만
            if bounded && e - r + 1 < o.MinRun, for m = r:e, if other(m), if side == 1, exL(fr2(m)) = ids(m); else, exR(fr2(m)) = ids(m); end, nIso = nIso + 1; end, end, end
            r = e + 1;
        end
        if o.Verbose, fprintf('MinRun: %s 차선 %d프레임 미만 연속 검출 %d프레임 제외\n', tern_(side == 1, '왼쪽', '오른쪽'), o.MinRun, nIso); end
    end
end

% ================================================================ 전체 한 번에 (PostRules 포함)
function [outs, T] = batch_(args, o)
    if isempty(args), error('사용: lane_std_beta2(''batch'', ''lane_poly.mat 또는 .csv 또는 폴더'', 옵션...)'); end
    src = args{1}; rest = args(2:end); range = []; every = 1; csv = '';
    for q = 1:2:numel(rest) - 1
        switch lower(rest{q}), case 'range', range = rest{q + 1}; case 'every', every = rest{q + 1}; case 'csv', csv = rest{q + 1}; otherwise, o = setopts_(o, rest(q:q + 1)); end
    end
    D = loadfit_(resolve_(src)); keep = true(size(D.frames)); if ~isempty(range), keep = D.frames >= range(1) & D.frames <= range(2); end
    idx = find(keep); idx = idx(1:every:end); if isempty(idx), error('프레임이 없습니다.'); end
    exL = emp_(); exR = emp_(); tagL = containers.Map('KeyType', 'double', 'ValueType', 'any'); tagR = containers.Map('KeyType', 'double', 'ValueType', 'any');
    for r = 1:numel(o.PostRules)
        name = o.PostRules{r}; [outs, ids] = runseq_(D, idx, o, exL, exR); ctx = struct('T', table_(outs, ids), 'D', D, 'idx', idx, 'o', o, 'exL', exL, 'exR', exR);
        bL = cell2mat([keys(exL) {}]); bR = cell2mat([keys(exR) {}]);                 % (Map 은 핸들 객체라 규칙이 직접 고칠 수 있음 → 규칙 적용 전 키를 기억해 새로 추가된 것만 표시)
        [exL, exR] = feval(str2func(['post_' name '_']), ctx);
        for k = keys(exL), if ~any(bL == k{1}), tagL(k{1}) = name; end, end; for k = keys(exR), if ~any(bR == k{1}), tagR(k{1}) = name; end, end
    end
    [outs, ids] = runseq_(D, idx, o, exL, exR); T = table_(outs, ids);
    eL = repmat({''}, height(T), 1); eR = eL;
    for i = 1:height(T), if isKey(tagL, T.frame(i)), eL{i} = tagL(T.frame(i)); end; if isKey(tagR, T.frame(i)), eR{i} = tagR(T.frame(i)); end, end
    T.excl_L = eL; T.excl_R = eR;                                                   % 어떤 후보정 규칙이 그 프레임의 L/R 후보를 버렸는지
    if ~isempty(csv), writetable(T, csv); end
    st = T.state; fprintf('완료: %d프레임 (both %d, left_only %d, right_only %d, coast %d, lost %d)\n', numel(st), sum(strcmp(st, 'both')), sum(strcmp(st, 'left_only')), sum(strcmp(st, 'right_only')), sum(strcmp(st, 'coast')), sum(strcmp(st, 'lost')));
end
function [outs, ids] = runseq_(D, idx, o, exL, exR)
    S = []; prevFr = -inf; n = numel(idx); outs = repmat(struct('x', []), 1, 0); ids = nan(n, 2);
    for q = 1:n
        f = D.frames(idx(q)); first = isempty(S) || isnan(f) || f - prevFr ~= 1;
        [res, S, Cl] = frame_(D.cands{idx(q)}, f, S, prevFr, o, exL, exR); prevFr = f; ids(q, :) = [res.lid res.rid];
        out = mkout_(res, f, first, Cl, res.ms); if q == 1, outs = out; else, outs(q) = out; end %#ok<AGROW>
    end
end
function T7 = t7table_(outs)                                                       % T7 입력 형식 표: frame, left_src, right_src(숫자 1/2/0), left_a0~a3, right_a0~a3, W
    A = zeros(numel(outs), 8); sl = zeros(numel(outs), 1); sr = sl;
    for i = 1:numel(outs), A(i, :) = [outs(i).t7.tl outs(i).t7.tr]; sl(i) = outs(i).t7.srcL; sr(i) = outs(i).t7.srcR; end
    T7 = [table([outs.frame]', sl, sr, 'VariableNames', {'frame', 'left_src', 'right_src'}) array2table(A, 'VariableNames', cellstr([strcat('left_a', string(0:3)) strcat('right_a', string(0:3))])) table([outs.W]', 'VariableNames', {'W'})];
end
function T = table_(outs, ids)                                                      % lane_select.csv 와 같은 열
    n = numel(outs); A = zeros(n, 12); for i = 1:n, A(i, :) = [outs(i).L outs(i).R outs(i).C]; end
    names = [strcat('left_a', string(0:3)) strcat('right_a', string(0:3)) strcat('center_a', string(0:3))];
    T = table([outs.frame]', {outs.state}', {outs.srcL}', {outs.srcR}', [outs.W]', [outs.conf]', 'VariableNames', {'frame', 'state', 'left_src', 'right_src', 'W', 'conf'});
    T = [T array2table(A, 'VariableNames', cellstr(names)) table(ids(:, 1), ids(:, 2), 'VariableNames', {'left_id', 'right_id'})];
end

% ================================================================ 그림
function plot_(out)
    figure('Color', 'w'); ax = axes; hold(ax, 'on'); box(ax, 'on');
    for q = 1:numel(out.cand), X = linspace(out.cand(q).xr(1), out.cand(q).xr(2), 30); plot(ax, ev_(out.cand(q), X), X, '-', 'Color', [0.7 0.7 0.7], 'LineWidth', 1); end
    xs = linspace(2.4, 7, 60); sty = @(src) tern_(any(strcmp(src, {'virtual', 'predicted'})), '--', '-');
    if ~any(isnan(out.L)), plot(ax, polyval(fliplr(out.L), xs), xs, sty(out.srcL), 'Color', [0 0.45 0.9], 'LineWidth', 2.5); end
    if ~any(isnan(out.R)), plot(ax, polyval(fliplr(out.R), xs), xs, sty(out.srcR), 'Color', [0.9 0.2 0.1], 'LineWidth', 2.5); end
    if ~any(isnan(out.C)), plot(ax, polyval(fliplr(out.C), xs), xs, ':', 'Color', 'k', 'LineWidth', 1.5); end
    set(ax, 'XDir', 'reverse'); axis(ax, [-3 3 0 7]); grid(ax, 'on'); xlabel(ax, 'Y 좌측 (m)'); ylabel(ax, 'X 전방 (m)');
    title(ax, sprintf('frame %g  %s   L1(파랑) R1(빨강) C0(점선)  W=%.2f m', out.frame, out.state, out.W), 'Interpreter', 'none');
end

% ================================================================ 한 프레임 선정 (lane_bev_select 루프 본문)
function [res, S] = select_(Cl, f, S, prevFr, o, deg, dt)
    if isnan(f) || f - prevFr ~= 1, S = []; end                                                                        % 번호가 끊기면 초기화
    [dx, dy, dpsi] = ego_(f, [], o, dt);
    pred = []; if ~isempty(S), pred.L = move_(S.L, dx, dy, dpsi, deg); pred.R = move_(S.R, dx, dy, dpsi, deg); if ~isempty(pred.L) && ~isempty(pred.R), pred.C = center_(pred.L, pred.R, deg); end, end
    if ~isempty(pred) && (isempty(pred.L) || isempty(pred.R) || ~isfield(pred, 'C') || isempty(pred.C)), pred = []; end
    path = struct('p', zeros(1, deg + 1), 'xr', [0 20], 'conf', 1); if ~isempty(pred), path = pred.C; end
    pg = pred; if ~isempty(pg) && S.vL, pg.L = []; end; if ~isempty(pg) && S.vR, pg.R = []; end
    Wprev = o.Wnom; if ~isempty(S), Wprev = S.W; end
    hL = 0; hR = 0; FL = []; FR = []; FC = []; state = 'lost'; srcL = ''; srcR = ''; W = Wprev; lid = NaN; rid = NaN; conf = 0; coast = 0; iL = 0; iR = 0;
    if strcmp(o.SelectMode, 'nearest'), [iL, iR] = pick_nearest_(Cl, path, pg, o); else, [iL, iR] = pick_pair_(Cl, path, pg, Wprev, o); end
    if iL > 0
        [FL, fl] = fuse_(Cl(iL), predOf_(pg, 'L'), o, deg); [FR, fr_] = fuse_(Cl(iR), predOf_(pg, 'R'), o, deg); state = 'both'; srcL = tern_(fl, 'fused', 'measured'); srcR = tern_(fr_, 'fused', 'measured');
        X = common_(FL, FR); if ~isempty(X), Wm = mean(ev_(FL, X) - ev_(FR, X)); if isempty(S), W = Wm; else, W = 0.8 * Wprev + 0.2 * Wm; end, end
        FC = center_(FL, FR, deg); lid = Cl(iL).id; rid = Cl(iR).id; conf = (Cl(iL).conf + Cl(iR).conf) / 2;
    else
        if o.AxisSingle, [k, j, side] = pick_axis_(Cl, o);
        else, [k, side] = pick_single_(Cl, path, pg, o); j = 0; if k > 0, j = pick_other_(Cl, k, side, path, pg, o); end
        end
        if j > 0
            if side > 0, iL = k; iR = j; else, iL = j; iR = k; end
            [FL, fl] = fuse_(Cl(iL), predOf_(pg, 'L'), o, deg); [FR, fr_] = fuse_(Cl(iR), predOf_(pg, 'R'), o, deg); state = 'both'; srcL = tern_(fl, 'fused', 'measured'); srcR = tern_(fr_, 'fused', 'measured');
            X = common_(FL, FR); if ~isempty(X), Wm = mean(ev_(FL, X) - ev_(FR, X)); if Wm >= o.WidthRange(1) && Wm <= o.WidthRange(2), W = tern_(isempty(S), Wm, 0.8 * Wprev + 0.2 * Wm); end, end
            FC = center_(FL, FR, deg); lid = Cl(iL).id; rid = Cl(iR).id; conf = (Cl(iL).conf + Cl(iR).conf) / 2;
        elseif k > 0
            if side > 0
                [FL, fl] = fuse_(Cl(k), predOf_(pg, 'L'), o, deg); [FR, hR] = virt_(pred, 'R', FL, Wprev, S, o, deg); state = 'left_only'; srcL = tern_(fl, 'fused', 'measured'); srcR = 'virtual'; FC = center_(FL, FR, deg); lid = Cl(k).id;
            else
                [FR, fr_] = fuse_(Cl(k), predOf_(pg, 'R'), o, deg); [FL, hL] = virt_(pred, 'L', FR, Wprev, S, o, deg); state = 'right_only'; srcR = tern_(fr_, 'fused', 'measured'); srcL = 'virtual'; FC = center_(FL, FR, deg); rid = Cl(k).id;
            end
            conf = Cl(k).conf;
        elseif ~isempty(pred) && S.coast < o.MaxCoast
            FL = pred.L; FR = pred.R; FC = pred.C; state = 'coast'; srcL = 'predicted'; srcR = 'predicted'; coast = S.coast + 1; conf = S.conf * 0.7;
        end
    end
    if isempty(FL), S = []; else, S = struct('L', FL, 'R', FR, 'W', W, 'coast', coast, 'conf', conf, 'vL', strcmp(srcL, 'virtual'), 'vR', strcmp(srcR, 'virtual'), 'hL', hL, 'hR', hR); end
    res = struct('state', state, 'srcL', srcL, 'srcR', srcR, 'L', FL, 'R', FR, 'C', FC, 'W', W, 'conf', conf, 'lid', lid, 'rid', rid);
end

% ================================================================ 선택 (lane_bev_select 와 동일)
function [k, j, side] = pick_axis_(C, o)       % 차량 축(Y=0) 기준: 가장 가까운 선 k, 반대쪽 가장 가까운 선 j (간격이 차로 폭 범위). 짝이 있으면 side=1 로 k=왼쪽, j=오른쪽, 없으면 j=0 과 side=k의 쪽
    k = 0; j = 0; side = 0; n = numel(C); if n == 0, return; end; rel = nan(1, n);
    for i = 1:n, xq = min(max(o.AxisX, C(i).xr(1)), C(i).xr(2)); rel(i) = ev_(C(i), xq); end                 % AxisX 지점(선 범위로 제한)의 횡방향 위치(+ 왼쪽)
    cand = find(abs(rel) <= o.WidthRange(2)); if isempty(cand), return; end
    [~, o1] = min(abs(rel(cand))); a = cand(o1); sa = sign(rel(a)); if sa == 0, sa = 1; end
    opp = find(sign(rel) == -sa & abs(rel) <= o.WidthRange(2)); d = abs(rel(opp) - rel(a)); ok = d >= 0.8 * o.WidthRange(1) & d <= o.WidthRange(2); opp = opp(ok); d = d(ok);
    if isempty(opp), k = a; side = sa; return; end
    [~, o2] = min(d); b = opp(o2); side = 1; if sa > 0, k = a; j = b; else, k = b; j = a; end
end
function [iL, iR] = pick_nearest_(C, path, pred, o)       % 중앙(진행 경로)에서 가장 가까운 선을 L1 또는 R1 로 잡고, 반대쪽에서 그 선에 가장 가까운 선을 짝으로
    iL = 0; iR = 0; n = numel(C); if n < 2, return; end; rel = nan(1, n);
    for i = 1:n, X = linspace(C(i).xr(1), C(i).xr(2), 10); rel(i) = mean(ev_(C(i), X) - ev_(path, X)); end                % 진행 경로 기준 횡방향 위치(+ 왼쪽)
    for i = 1:n, if ~isempty(pred) && ~(abs(rel(i)) <= o.WidthRange(2)), rel(i) = NaN; end, end
    cand = find(~isnan(rel) & abs(rel) <= o.WidthRange(2)); if isempty(cand), return; end
    [~, o1] = sort(abs(rel(cand))); a = cand(o1(1));                                                                         % 중앙에 가장 가까운 선 = 기준선
    opp = find(sign(rel) == -sign(rel(a)) & ~isnan(rel)); d = abs(rel(opp) - rel(a)); ok = d >= 0.8 * o.WidthRange(1) & d <= o.WidthRange(2);      % 반대쪽 선: 기준선과의 간격이 차로 폭 범위
    opp = opp(ok); d = d(ok); if isempty(opp), return; end
    [~, o2] = min(d); b = opp(o2);                                                                                           % 기준선에서 가장 가까운 반대쪽 선
    if rel(a) > 0, iL = a; iR = b; else, iL = b; iR = a; end
end

function [iL, iR] = pick_pair_(C, path, pred, Wprev, o)
    best = inf; iL = 0; iR = 0;
    for i = 1:numel(C)
        for j = 1:numel(C)
            if i == j, continue; end
            X = common_(C(i), C(j)); if isempty(X), continue; end
            Yi = ev_(C(i), X); Yj = ev_(C(j), X); Yp = ev_(path, X);
            if ~(all(Yi > Yp) && all(Yj < Yp)), continue; end                                                              % 1. 진행 경로를 사이에 둠
            W = mean(Yi - Yj); if W < o.WidthRange(1) || W > o.WidthRange(2), continue; end                               % 2. 차로 폭
            dsl = mean(abs(slope_(C(i), X) - slope_(C(j), X))); dcv = mean(abs(curv_(C(i), X) - curv_(C(j), X)));          % 3. 기울기·곡률 유사
            cost = abs(W - Wprev) + 2 * dsl + 5 * dcv - 0.5 * (C(i).conf + C(j).conf);
            if ~isempty(pred)                                                                                              % 4. 이전(예측) 차선과 연속
                cl = devg_(C(i), pred.L); cr = devg_(C(j), pred.R); if isnan(cl) || isnan(cr) || cl > o.Gate || cr > o.Gate, continue; end; cost = cost + cl + cr;
            end
            if cost < best, best = cost; iL = i; iR = j; end
        end
    end
end

function j = pick_other_(C, k, side, path, pred, o)                                  % k 의 반대편(진행 경로 기준)에 실제 후보가 있는지
    best = inf; j = 0;
    for i = 1:numel(C)
        if i == k, continue; end
        X = linspace(C(i).xr(1), C(i).xr(2), 10); rel = mean(ev_(C(i), X) - ev_(path, X));
        if ~(rel * side < -0.4 && abs(rel) <= o.WidthRange(2)), continue; end
        if ~isempty(pred), ref = pred.R; if side < 0, ref = pred.L; end; d = devg_(C(i), ref); if isnan(d) || d > o.Gate, continue; end; cost = d - C(i).conf; else, cost = abs(abs(rel) - o.Wnom / 2) - C(i).conf; end
        if cost < best, best = cost; j = i; end
    end
end

function [k, side] = pick_single_(C, path, pred, o)
    best = inf; k = 0; side = 0;
    for i = 1:numel(C)
        X = linspace(C(i).xr(1), C(i).xr(2), 10); rel = mean(ev_(C(i), X) - ev_(path, X));
        if rel >= 0.4 && rel <= o.WidthRange(2), s = 1; elseif rel <= -0.4 && rel >= -o.WidthRange(2), s = -1; else, continue; end
        if ~isempty(pred), ref = pred.L; if s < 0, ref = pred.R; end; d = devg_(C(i), ref); if isnan(d) || d > o.Gate, continue; end; cost = d - C(i).conf;
        else, cost = abs(abs(rel) - o.Wnom / 2) - C(i).conf; end
        if cost < best, best = cost; k = i; side = s; end
    end
end

% ================================================================ Ego Motion 예측 / 융합
function l = move_(l, dx, dy, dpsi, deg)                                           % p' = R(-dpsi) (p - [dx; dy]) 후 재적합
    X = linspace(l.xr(1), l.xr(2), 30); P = [X; ev_(l, X)] - [dx; dy]; c = cos(-dpsi); s = sin(-dpsi); Q = [c -s; s c] * P; k = Q(1, :) >= 0.3;
    if nnz(k) < 6, l = []; return; end
    l = struct('p', fit_(Q(1, k), Q(2, k), deg), 'xr', [min(Q(1, k)) max(Q(1, k))], 'conf', l.conf);
end
function [F, fused] = fuse_(M, P, o, deg)                                          % Y_F = a Y_M + (1-a) Y_P  (Gate 통과 시)
    F = struct('p', M.p, 'xr', M.xr, 'conf', M.conf); fused = false; if isempty(P), return; end
    d = dev_(M, P); if isnan(d) || d > o.Gate, return; end
    a = min(0.95, max(0.3, o.Alpha * (0.5 + M.conf))); X = linspace(M.xr(1), M.xr(2), 30); F.p = fit_(X, a * ev_(M, X) + (1 - a) * ev_(P, X), deg); fused = true;
end
function [dx, dy, dpsi] = ego_(f, ego, o, dt)
    v = o.Speed; w = o.YawRate;
    if ~isempty(ego), r = find(ego.frame == f, 1); if ~isempty(r), v = ego.speed(r); w = ego.yaw_rate_deg_s(r); end, end
    dpsi = deg2rad(w) * dt; dx = v * dt * cos(dpsi / 2); dy = v * dt * sin(dpsi / 2);
end

% ================================================================ 곡선 도우미
function y = ev_(l, X), y = polyval(fliplr(l.p), X); end
function s = slope_(l, X), s = polyval(polyder(fliplr(l.p)), X); end
function s = curv_(l, X), s = polyval(polyder(polyder(fliplr(l.p))), X); end
function p = fit_(X, Y, deg), c = polyfit(X(:), Y(:), deg); p = fliplr(c); end
function p = pad_(p, n), p = [p zeros(1, n - numel(p))]; end
function X = common_(a, b)
    xr = [max(a.xr(1), b.xr(1)) min(a.xr(2), b.xr(2))]; if diff(xr) < 1.5, X = []; else, X = linspace(xr(1), xr(2), 12); end
end
function d = devg_(a, b), if isempty(b), d = 0; else, d = dev_(a, b); end, end
function d = dev_(a, b), X = common_(a, b); if isempty(X), d = NaN; else, d = mean(abs(ev_(a, X) - ev_(b, X))); end, end
function c = center_(L, R, deg)
    X = common_(L, R);
    if isempty(X)                                                                                                            % 겹치는 구간이 짧으면(짧은 선은 직선) 더 긴 선의 범위에서 짧은 선을 연장해 계산
        if diff(L.xr) >= diff(R.xr), xr = L.xr; else, xr = R.xr; end; if diff(xr) < 1.5, c = []; return; end; X = xr;
    end
    X = linspace(X(1), X(end), 30); c = struct('p', fit_(X, (ev_(L, X) + ev_(R, X)) / 2, deg), 'xr', [X(1) X(end)], 'conf', min(L.conf, R.conf));
end
function [V, h] = virt_(pred, side, F, Wprev, S, o, deg)                                % 없는 쪽(side)의 가상 차선 (F = 실측된 반대쪽 선)
    % 'prev': 이전 프레임의 그 쪽 선(Ego Motion 반영)의 위치(횡방향 간격)는 이어 쓰되, 기울기·곡률은 F 에 SlopeBlend 비율만큼 맞춤(1 = 완전 평행, 0 = 이전 그대로).
    %         간격은 Wprev ± GapTol 로 제한(잘못 잡힌 선의 위치를 물려받지 않게). HoldMax 프레임까지 이어 쓰고 그 뒤에는 'width' 방식.
    % 'width': F 에서 차로 폭 Wprev 만큼 평행 이동.
    h0 = 0; if ~isempty(S), h0 = S.(['h' side]); end; pr = predOf_(pred, side); sg = tern_(side == 'R', -1, 1);
    if strcmp(o.VirtualMode, 'prev') && ~isempty(pr) && h0 < o.HoldMax
        X = linspace(F.xr(1), F.xr(2), 30); gp = sg * (ev_(pr, X) - ev_(F, X)); g0 = min(max(mean(gp), Wprev - o.GapTol), Wprev + o.GapTol);   % 이전 선과 F 의 간격(양수)
        g = g0 + (1 - o.SlopeBlend) * (gp - mean(gp)); V = struct('p', fit_(X, ev_(F, X) + sg * g, deg), 'xr', F.xr, 'conf', pr.conf); h = h0 + 1;
    else
        V = shift_(F, sg * Wprev); h = 0; if strcmp(o.VirtualMode, 'prev') && ~isempty(pr), h = o.HoldMax; end
    end
end
function l = shift_(l, dy), l.p(1) = l.p(1) + dy; end
function p = predOf_(pred, side), if isempty(pred), p = []; else, p = pred.(side); end, end
function r = row_(l), if isempty(l), r = nan(1, 4); else, r = pad_(l.p, 4); r = r(1:4); end, end
function s = tern_(c, a, b), if c, s = a; else, s = b; end, end
