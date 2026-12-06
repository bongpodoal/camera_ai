function pick = std_pick(Cl, nC, pred)
%#codegen
% ④-d 차선 선택: ① 진행 경로에서 가장 가까운 선 + 반대쪽에서 가장 가까운 선(nearest) → 없으면 ② 차량 축 기준(AxisSingle).  pick = [iL iR k j side]
    cfg = std_cfg(); have = pred(28) > 0; path = struct('v', true, 'p', zeros(1, 4), 'xr', [0 20], 'conf', 1, 'id', 0); if have, path = std_ln(pred(19:27)); end
    Wref = pred(29); useW = pred(30) > 0;   % (12-06) 학습한 차로 폭과 WTol 넘게 다른 짝은 안 씀
    iL = 0; iR = 0; k = 0; j = 0; side = 0; n = nC; rel = nan(1, 8);
    if n >= 2
        for i = 1:n, l = std_ln(Cl(i, :)); X = linspace(l.xr(1), l.xr(2), 10); rel(i) = mean(std_ev(l, X) - std_ev(path, X)); end
        for i = 1:n, if have && ~(abs(rel(i)) <= cfg.WidthMax), rel(i) = NaN; end, end
        a = 0; best = inf;
        for i = 1:n, if ~isnan(rel(i)) && abs(rel(i)) <= cfg.WidthMax && abs(rel(i)) < best, best = abs(rel(i)); a = i; end, end
        if a > 0
            b = 0; bd = inf;
            for i = 1:n
                if ~isnan(rel(i)) && sign(rel(i)) == -sign(rel(a))
                    d = abs(rel(i) - rel(a)); if d >= 0.8 * cfg.WidthMin && d <= cfg.WidthMax && (~useW || abs(d - Wref) <= cfg.WTol) && d < bd, bd = d; b = i; end
                end
            end
            if b > 0, if rel(a) > 0, iL = a; iR = b; else, iL = b; iR = a; end, end
        end
    end
    if iL == 0 && n > 0                                                              % 축 기준 선택
        relA = nan(1, 8);
        for i = 1:n, l = std_ln(Cl(i, :)); xq = min(max(cfg.AxisX, l.xr(1)), l.xr(2)); relA(i) = std_ev(l, xq); end
        a = 0; best = inf;
        for i = 1:n, if abs(relA(i)) <= cfg.WidthMax && abs(relA(i)) < best, best = abs(relA(i)); a = i; end, end
        if a > 0
            sa = sign(relA(a)); if sa == 0, sa = 1; end
            b = 0; bd = inf;
            for i = 1:n
                if sign(relA(i)) == -sa && abs(relA(i)) <= cfg.WidthMax
                    d = abs(relA(i) - relA(a)); if d >= 0.8 * cfg.WidthMin && d <= cfg.WidthMax && (~useW || abs(d - Wref) <= cfg.WTol) && d < bd, bd = d; b = i; end
                end
            end
            if b == 0, k = a; side = sa; else, side = 1; if sa > 0, k = a; j = b; else, k = b; j = a; end, end
        end
    end
    pick = [iL iR k j side];
end
