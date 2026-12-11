function [S, out] = lane_filter_step_cg(S, in, P)
%#codegen
% LANE_FILTER_STEP_CG  MATLAB Coder 진입점 함수. 프레임 하나의 T7 결과를 받아 최종 C0~C3 후처리(lane_filter 'step' + c0_filter_w 'step')를 수행한다.
%   기존 lane_filter.m / c0_filter_w.m 을 수정하지 않고, 같은 규칙을 Coder 가 지원하는 문법(숫자 코드·고정 크기 배열·구조체 상태)으로 옮겼다.
%   표(table)·문자열·inputParser·파일 입출력은 쓰지 않는다. 길이 기반 MinLen(짧은 H 제외)은 프레임 단위에서 지원되지 않으므로 포함하지 않는다.
%
% 입력
%   S   : lane_filter_init_cg() 가 만든 상태 (호출마다 반환값을 다시 넣는다)
%   in  : 구조체 (모든 필드 double)
%           frame  프레임 번호
%           dtIn   실제 프레임 간격(초). 모르면 NaN (그러면 (frame - 이전 frame)/FPS)
%           srcL, srcR  T7 차선 출처 코드: 1 = measured/fused(실제 검출) · 2 = predicted(T7 추정, coast) · 0 = 그 외(virtual·없음)
%           tl, tr  1x4  T7 의 왼쪽/오른쪽 차선 [a0 a1 a2 a3] (없으면 NaN)
%           W      T7 이 쓴 차로 폭 (없으면 NaN)
%           road   직선 0 · 곡선 1 (lane_road_mode_step) -> 보일 때 과거 비중 P.PastVisible 의 행을 고름
%   P   : lane_filter_params_cg() 설정
% 출력
%   S   : 갱신된 상태
%   out : left, right (1x4 최종 [C0 C1 C2 C3], lost 면 NaN) · statusL/R 상태 코드(0 X,1 H,2 L,3 V_H,4 V_L) · curL/R 현재 값 종류(0 none,1 H,2 L,3 V_H,4 V_L)
%         shapeState · shapePastW · dt · scoreL/R(차선 점수 0~10, 0 = lost) · v · W

    f = in.frame;
    pv = P.PastVisible(1 + (in.road == 1), :);          % 보일 때 과거 비중 [C0 C1 C2 C3]
    m0 = [in.tl(1), in.tr(1)];
    isRealL = in.srcL == 1;  isRealR = in.srcR == 1;
    isReal = [isRealL, isRealR];
    isCo = [in.srcL == 2, in.srcR == 2] & ~isnan(m0);
    m = m0;  r = 3 * ones(1, 2);
    for s = 1:2
        if isReal(s)
            r(s) = 1;
        elseif P.CoastL && isCo(s)
            r(s) = 2;
        else
            m(s) = NaN;
        end
    end

    % ============================================================ C0 필터 (c0_filter_w 의 step_)
    xo = S.xo;  st = S.st;  sig = S.sig;  rawPrev = S.rawPrev;  measPrev = S.measPrev;  v = S.v;
    Wh = S.Wh;  nW = S.nW;  seen = S.seen;  fPrev = S.fPrev;  rc = S.rc;  cand = S.cand;  rej = S.rej;  u = S.u;  vr = S.vr;
    dt = 1 / P.FPS;
    if ~isnan(fPrev), dt = (f - fPrev) / P.FPS; end
    if ~isnan(in.dtIn), dt = in.dtIn; end
    if isnan(fPrev) || dt <= 0 || dt > P.MaxDt                                  % 처음 / 번호 역행 / 프레임이 너무 많이 건너뜀 -> 처음부터
        xo = nan(1, 2);  st = zeros(1, 2);  sig = zeros(1, 2);  rawPrev = 3 * ones(1, 2);  measPrev = nan(1, 2);  v = 0;
        nW = 0;  seen = false;  rc = zeros(1, 2);  cand = nan(1, 2);  rej = zeros(1, 2);  u = zeros(1, 2);  vr = zeros(1, 2);  dt = 1 / P.FPS;
    end

    if isfinite(P.OutGate)                                                      % 이상값 방어: 예상값에서 OutGate 넘게 벗어난 H 의 첫 프레임을 거절(가상 취급)
        for s = 1:2
            if r(s) == 1
                if st(s) ~= 0 && ~isnan(xo(s)) && (~P.OutVisOnly || st(s) == 1 || st(s) == 3)
                    if abs(m(s) - (xo(s) + v * dt)) > P.OutGate
                        if (~isnan(cand(s)) && abs(m(s) - cand(s)) < P.OutConf) || rej(s) >= P.OutMax
                            cand(s) = NaN;  rej(s) = 0;
                        else
                            r(s) = 3;  cand(s) = m(s);  rej(s) = rej(s) + 1;     % 거절 (뒤 코드에서 r 이 3 이므로 H 로 취급되지 않음)
                        end
                    else
                        cand(s) = NaN;  rej(s) = 0;
                    end
                end
            end
        end
    end
    isG1 = (rawPrev == 1) & (r == 1);
    Wuse = P.W0;
    if nW > 0, Wuse = ln_median(Wh, nW); end
    if P.WModeT7 && ~isnan(in.W), Wuse = in.W; end

    cur = nan(1, 2);  ty = zeros(1, 2);  xnew = nan(1, 2);  a = nan(1, 2);
    for s = 1:2                                                                 % 자기 H 차선 먼저
        if r(s) == 1
            cur(s) = m(s);  ty(s) = 1;
            [xnew(s), a(s)] = blend_cg(xo(s), st(s), v, dt, cur(s), ty(s), P.Strength, rc(s), P, pv(1));
        end
    end
    for s = 1:2                                                                 % 나머지: V_H > 자기 L > V_L > 없음
        if r(s) ~= 1
            q = 3 - s;  sgn = 1;  if s == 2, sgn = -1; end
            if (isG1(q) || (~seen && r(q) == 1)) && ~isnan(xnew(q))
                cur(s) = xnew(q) + sgn * Wuse;  ty(s) = 3;
            elseif r(s) == 2
                cur(s) = m(s);  ty(s) = 2;
            elseif r(q) == 1 && ~isnan(xnew(q))
                cur(s) = xnew(q) + sgn * Wuse;  ty(s) = 4;
            end
            [xnew(s), a(s)] = blend_cg(xo(s), st(s), v, dt, cur(s), ty(s), P.Strength, rc(s), P, pv(1));
        end
    end

    newSt = zeros(1, 2);  newSig = sig;
    if P.ScoreMode                                                              % 확장 점수 규칙 (기본 꺼짐)
        for s = 1:2
            if st(s) == 0
                if ty(s) == 1
                    u(s) = 10;  vr(s) = 0;  newSt(s) = 1;  newSig(s) = 0;
                elseif ty(s) == 3
                    vr(s) = vr(s) + 1;
                    if vr(s) >= P.VHRun
                        u(s) = P.VHStart;  newSt(s) = 3;  newSig(s) = 0;
                    else
                        xnew(s) = NaN;  newSt(s) = 0;  u(s) = 0;
                    end
                else
                    vr(s) = 0;  xnew(s) = NaN;  newSt(s) = 0;  u(s) = 0;
                end
            else
                vr(s) = 0;
                if ty(s) == 1
                    u(s) = 10;  newSig(s) = 0;
                elseif ty(s) == 3
                    u(s) = min(10, u(s) + P.VHUp);  newSig(s) = sig(s);
                else
                    u(s) = u(s) - 10 / P.MaxHold * dt;  newSig(s) = sig(s) + dt;
                end
                if u(s) <= 0 || isnan(xnew(s))
                    xnew(s) = NaN;  newSt(s) = 0;  u(s) = 0;  vr(s) = 0;
                else
                    newSt(s) = ty2st_cg(ty(s));
                end
            end
        end
    else
        for s = 1:2
            if isnan(xnew(s))
                newSt(s) = 0;
                continue;
            end
            reset = (st(s) == 0);                                               % lost / 처음 뒤 첫 유효 프레임
            newSt(s) = ty2st_cg(ty(s));
            if reset
                newSig(s) = 0;
            elseif ty(s) == 1
                newSig(s) = 0;
            elseif ty(s) == 3                                                   % V_H: ΣΔt 를 쌓지 않음 (VHBudget > 0 이면 최대 그 값까지)
                newSig(s) = max(sig(s), min(sig(s) + dt, P.VHBudget));
            else
                newSig(s) = sig(s) + dt;
            end
            if newSig(s) > P.MaxHold
                xnew(s) = NaN;  newSt(s) = 0;
            end
        end
        for s = 1:2                                                             % 점수 = 10 - 10*ΣΔt/MaxHold 의 올림, 0 = lost
            u(s) = 0;
            if newSt(s) ~= 0, u(s) = max(10 * (1 - newSig(s) / P.MaxHold), 1e-3); end
        end
    end

    if isG1(1) && isG1(2) && ~isnan(xnew(1)) && ~isnan(xnew(2))                 % W 갱신: 좌우 모두 연속 H (최근 20개 보관)
        wv = xnew(1) - xnew(2);
        if nW < 20
            nW = nW + 1;  Wh(nW) = wv;
        else
            Wh(1:19) = Wh(2:20);  Wh(20) = wv;
        end
        seen = true;
    end
    if isG1(1) || isG1(2)                                                       % v 갱신. 한 스텝에 Gate 넘게 튄 차선은 뺌
        sv = 0;  cn = 0;
        for s = 1:2
            if isG1(s)
                dv = m(s) - measPrev(s);
                if abs(dv) <= P.Gate
                    sv = sv + dv / dt;  cn = cn + 1;
                end
            end
        end
        if cn > 0, v = sv / cn; end
        v = max(-P.VMax, min(P.VMax, v));
    end
    if ~(isG1(1) || isG1(2)) && isfinite(P.VTau), v = v * exp(-dt / P.VTau); end
    if newSt(1) == 0 && newSt(2) == 0, nW = 0;  seen = false; end               % 양쪽 lost -> W 3.5 m 로 복귀
    for s = 1:2                                                                 % 회복 남은 프레임 수
        vis = newSt(s) == 1 || newSt(s) == 3;  wasVis = st(s) == 1 || st(s) == 3;
        if vis && ~wasVis
            rc(s) = P.RecN - 1;
        elseif vis && rc(s) > 0
            rc(s) = rc(s) - 1;
        elseif ~vis
            rc(s) = 0;
        end
    end
    S.u = u;  S.vr = vr;  S.rc = rc;  S.cand = cand;  S.rej = rej;  S.xo = xnew;  S.st = newSt;  S.sig = newSig;  S.rawPrev = r;  S.measPrev = m;
    S.fPrev = f;  S.v = v;  S.Wh = Wh;  S.nW = nW;  S.seen = seen;

    % ============================================================ C1~C3 모양 필터 (lane_filter 의 sep_step_, 차선별 독립)
    own = [in.tl(2:4); in.tr(2:4)];
    sS = S.sS;  sSt = S.sSt;  sUn = S.sUn;  sRc = S.sRc;  sHold = S.sHold;
    sdt = NaN;
    if ~isnan(S.sF), sdt = (f - S.sF) / P.FPS; end
    if ~isnan(in.dtIn), sdt = in.dtIn; end
    if isnan(S.sF) || sdt <= 0 || sdt > P.MaxDt
        sS = nan(2, 3);  sSt = zeros(1, 2);  sHold = 0;  sUn = inf(1, 2);  sRc = zeros(1, 2);
    end
    sh = nan(2, 3);  sa = nan(1, 2);
    tyS = ty;  ty0 = ty;
    order = zeros(1, 2);  no = 0;                                               % 자기 H 차선 먼저, 나머지(가상)는 반대쪽 새 모양을 가져옴
    for s = 1:2
        if tyS(s) == 1, no = no + 1;  order(no) = s; end
    end
    for s = 1:2
        if tyS(s) ~= 1, no = no + 1;  order(no) = s; end
    end
    for oi = 1:2
        s = order(oi);  q = 3 - s;  cu = nan(1, 3);  t = tyS(s);
        if t == 1 || t == 2
            cu = own(s, :);
        elseif (t == 3 || t == 4) && ~any(isnan(sh(q, :)))
            cu = sh(q, :);
        else
            t = 0;
        end
        if P.BorrowRaw && (t == 3 || t == 4) && ~any(isnan(sh(q, :))) && (ty0(q) == 1 || ty0(q) == 2) && ~any(isnan(own(q, :)))
            cu = own(q, :);                                                     % 반대쪽의 필터 결과가 아니라 T7 원래 모양을 한 번만 섞음
        end
        if (t == 3 || t == 4) && sUn(s) < P.HoldOwn && ~any(isnan(sS(s, :)))
            cu(:) = NaN;  t = 0;
        end
        if any(isnan(cu))
            cu(:) = NaN;  t = 0;
        end
        tyS(s) = t;  p = sSt(s);
        if p == 0
            if t == 1 || t == 3, sh(s, :) = cu; end
        else
            for k = 1:3
                if t == 1 || t == 3
                    if p == 1 || p == 3
                        ak = pv(k + 1);
                        if sRc(s) > 0, ak = P.RecA; end
                    else
                        ak = P.RecA;
                    end
                elseif t == 2 || t == 4
                    ak = P.ShapePastUnseen(k);
                else
                    ak = 1;
                end
                if ak == 1
                    sh(s, k) = sS(s, k);
                else
                    sh(s, k) = ak * sS(s, k) + (1 - ak) * cu(k);
                end
                if k == 1, sa(s) = ak; end
            end
        end
    end
    for s = 1:2
        if ty0(s) == 1
            sUn(s) = 0;
        elseif ~isnan(sdt)
            sUn(s) = sUn(s) + sdt;
        end
    end
    ns = zeros(1, 2);
    for s = 1:2
        if newSt(s) == 0 || any(isnan(sh(s, :)))
            sh(s, :) = NaN;  ns(s) = 0;
        else
            ns(s) = ty2st_cg(tyS(s));
        end
    end
    for s = 1:2
        vis = ns(s) == 1 || ns(s) == 3;  wasVis = sSt(s) == 1 || sSt(s) == 3;
        if vis && ~wasVis
            sRc(s) = P.RecN - 1;
        elseif vis && sRc(s) > 0
            sRc(s) = sRc(s) - 1;
        elseif ~vis
            sRc(s) = 0;
        end
    end
    if tyS(1) == 0 && tyS(2) == 0 && (ns(1) > 0 || ns(2) > 0), sHold = sHold + 1; else, sHold = 0; end
    S.sS = sh;  S.sSt = ns;  S.sF = f;  S.sUn = sUn;  S.sRc = sRc;  S.sHold = sHold;
    st1 = 0;
    if ns(1) == 1 || ns(2) == 1
        st1 = 1;
    elseif ns(1) > 0 || ns(2) > 0
        st1 = 2;
    end
    ia = NaN;
    if ~isnan(sa(1)), ia = sa(1); elseif ~isnan(sa(2)), ia = sa(2); end

    % ============================================================ 출력
    sl = sh(1, :);  sr = sh(2, :);
    if isnan(xnew(1)), sl(:) = NaN; end
    if isnan(xnew(2)), sr(:) = NaN; end
    out.left = [xnew(1), sl];
    out.right = [xnew(2), sr];
    out.statusL = newSt(1);  out.statusR = newSt(2);
    out.curL = ty(1);  out.curR = ty(2);
    out.shapeState = st1;  out.shapePastW = ia;  out.dt = dt;
    out.scoreL = ceil(u(1) - 1e-9);  out.scoreR = ceil(u(2) - 1e-9);
    out.v = v;  out.W = Wuse;
end

function [x, a] = blend_cg(xp, prevSt, v, dt, cur, ty, w, rcs, P, pastC0)
%#codegen
% 가중 평균: x = a*(과거 + v*dt) + (1-a)*현재.  prevSt: 1 H, 2 L, 3 V_H, 4 V_L, 0 lost/처음
    a = NaN;
    if prevSt == 0                                          % lost 뒤 / 처음: H, V_H 만 받아들임
        x = NaN;
        if ty == 1 || ty == 3, x = cur; end
        return
    end
    moved = xp + v * dt;
    if ty == 1 || ty == 3
        if prevSt == 1 || prevSt == 3
            a = pastC0;
            if rcs > 0, a = P.RecA; end
        else
            a = P.RecA;
        end
    elseif ty == 2 || ty == 4
        a = w;
    else
        a = 1;
    end
    if a == 1
        x = moved;
    else
        x = a * moved + (1 - a) * cur;
    end
end

function st = ty2st_cg(t)
%#codegen
% 현재 값 종류 -> 상태 코드: 1 H, 2 L, 3 V_H, 그 외(V_L, 없음) 4
    if t == 1
        st = 1;
    elseif t == 2
        st = 2;
    elseif t == 3
        st = 3;
    else
        st = 4;
    end
end
