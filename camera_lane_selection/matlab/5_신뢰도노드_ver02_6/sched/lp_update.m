function [S, Wk] = lp_update(S, Wk, P)
%#codegen
% [노드 StateUpdate] 다음 프레임을 위한 기억(S.lane) 갱신: 차로 폭 이력(W), 횡속도 v(게이트·상한·감쇠), 회복 가중치 남은 프레임, 직전 C0·상태·측정.
    isG1 = Wk.isG1;  xnew = Wk.xnew;  newSt = Wk.newSt;  newSig = Wk.newSig;  m = Wk.m;  r = Wk.r;  dt = Wk.dt;  f = Wk.f;
    st = S.st;  Wh = S.Wh;  nW = S.nW;  seen = S.seen;  v = S.v;  measPrev = S.measPrev;  rc = S.rc;
    if isG1(1) && isG1(2) && ~isnan(xnew(1)) && ~isnan(xnew(2))
        wv = xnew(1) - xnew(2);
        if nW < 20
            nW = nW + 1;  Wh(nW) = wv;
        else
            Wh(1:19) = Wh(2:20);  Wh(20) = wv;
        end
        seen = true;
    end
    if isG1(1) || isG1(2)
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
    if newSt(1) == 0 && newSt(2) == 0, nW = 0;  seen = false; end
    for s = 1:2
        vis = newSt(s) == 1 || newSt(s) == 3;  wasVis = st(s) == 1 || st(s) == 3;
        if vis && ~wasVis
            rc(s) = P.RecN - 1;
        elseif vis && rc(s) > 0
            rc(s) = rc(s) - 1;
        elseif ~vis
            rc(s) = 0;
        end
    end
    S.rc = rc;  S.xo = xnew;  S.st = newSt;  S.sig = newSig;  S.rawPrev = r;  S.measPrev = m;  S.fPrev = f;  S.v = v;  S.Wh = Wh;  S.nW = nW;  S.seen = seen;
end
