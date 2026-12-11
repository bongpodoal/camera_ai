function Wk = lp_estimate(S, Wk, in, P)
%#codegen
% [노드 C0Estimate] 차선 C0 추정: 자기 H 차선은 가중 평균(blend), 보이지 않는 차선은 반대쪽 H 차선 ± 차로 폭 W 로 가상 차선(V_H > 자기 L > V_L > 없음).
    xo = S.xo;  st = S.st;  v = S.v;  rc = S.rc;  Wh = S.Wh;  nW = S.nW;  seen = S.seen;  rawPrev = S.rawPrev;
    m = Wk.m;  r = Wk.r;  dt = Wk.dt;
    isG1 = (rawPrev == 1) & (r == 1);
    Wuse = P.W0;
    if nW > 0                                                                   % 최근 nW 개의 중앙값 (크기가 바뀌는 Wh(1:nW) 대신 고정 크기 20 + NaN 로 가림)
        wtmp = nan(1, 20);
        for j = 1:20
            if j <= nW, wtmp(j) = Wh(j); end
        end
        Wuse = median(wtmp, 'omitnan');
    end
    if P.WModeT7 && ~isnan(in.W), Wuse = in.W; end
    cur = nan(1, 2);  ty = zeros(1, 2);  xnew = nan(1, 2);  a = nan(1, 2);
    for s = 1:2
        if r(s) == 1
            cur(s) = m(s);  ty(s) = 1;
            [xnew(s), a(s)] = lp_blend(xo(s), st(s), v, dt, cur(s), ty(s), P.Strength, rc(s), P, in.road);
        end
    end
    for s = 1:2
        if r(s) ~= 1
            q = 3 - s;  sgn = 1;  if s == 2, sgn = -1; end
            if (isG1(q) || (~seen && r(q) == 1)) && ~isnan(xnew(q))
                cur(s) = xnew(q) + sgn * Wuse;  ty(s) = 3;
            elseif r(s) == 2
                cur(s) = m(s);  ty(s) = 2;
            elseif r(q) == 1 && ~isnan(xnew(q))
                cur(s) = xnew(q) + sgn * Wuse;  ty(s) = 4;
            end
            [xnew(s), a(s)] = lp_blend(xo(s), st(s), v, dt, cur(s), ty(s), P.Strength, rc(s), P, in.road);
        end
    end
    Wk.isG1 = isG1;  Wk.Wuse = Wuse;  Wk.cur = cur;  Wk.ty = ty;  Wk.xnew = xnew;  Wk.a = a;
end

function [x, a] = lp_blend(xp, prevSt, v, dt, cur, ty, w, rcs, P, road)
%#codegen
    a = NaN;
    if prevSt == 0
        x = NaN;
        if ty == 1 || ty == 3, x = cur; end
        return
    end
    moved = xp + v * dt;
    if ty == 1 || ty == 3
        if prevSt == 1 || prevSt == 3
            rd = 1 + (road == 1);                                                 % 직선 / 곡선
            if ty == 1, a = P.PastVisReal(rd, 1); else, a = P.PastVisVirtual(rd, 1); end     % 실제 검출(H) / 가상(V_H) 보일 때 과거 비중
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
