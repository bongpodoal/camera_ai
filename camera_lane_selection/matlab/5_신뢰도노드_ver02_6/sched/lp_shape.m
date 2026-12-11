function [S, Wk] = lp_shape(S, Wk, in, P)
%#codegen
% [노드 ShapeFilter] C1~C3 모양 필터(차선별 독립): 자기 H 차선 먼저, 보이지 않는 차선은 반대쪽 T7 원래 모양을 한 번 섞음. 계수별 과거 비중(보일 때 직선 0.4 · 곡선 0.3, 안 보일 때 0.6), 회복 가중치.
    f = Wk.f;  ty = Wk.ty;  newSt = Wk.newSt;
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
    order = zeros(1, 2);  no = 0;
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
            cu = own(q, :);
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
                        rd = 1 + (in.road == 1);
                        if t == 1, ak = P.PastVisReal(rd, k + 1); else, ak = P.PastVisVirtual(rd, k + 1); end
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
            ns(s) = lp_ty2st_s(tyS(s));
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
    Wk.sh = sh;  Wk.ns = ns;  Wk.sa = sa;
end

function st = lp_ty2st_s(t)
%#codegen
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
