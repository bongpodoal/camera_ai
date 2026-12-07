function [Cl, nC] = std_linconf(item)
%#codegen
% ④-a 후보 정리 + LinConf: 신뢰도 0.35 미만 후보는 곡률(a2,a3)을 버리고 직선으로 다시 피팅. Cl = 8×9 (각 행 [v p1..p4 xr1 xr2 conf id])
    cfg = std_cfg(); nC = item(2); P = reshape(item(6:37), 8, 4); X = reshape(item(38:53), 8, 2); C = item(54:61); Cl = zeros(8, 9);
    n0 = nC; nC = 0;
    for q = 1:n0
        if ~(C(q) >= cfg.WeakConf && (X(q, 2) - X(q, 1)) >= cfg.WeakSpan), continue; end   % (12-06) 짧거나 신뢰도 낮은 후보는 버림 (번호 id 는 원래 순번 유지)
        nC = nC + 1;
        l = struct('v', true, 'p', P(q, :), 'xr', X(q, :), 'conf', C(q), 'id', q);
        if l.conf < cfg.LinConf && (abs(l.p(3)) > 0 || abs(l.p(4)) > 0)
            xx = linspace(l.xr(1), l.xr(2), 20); c = polyfit(xx(:), std_ev(l, xx(:)), 1); l.p = [c(2) c(1) 0 0];
        end
        Cl(nC, :) = std_lnv(l);
    end
end
