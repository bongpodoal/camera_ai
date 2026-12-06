function [W, Wh, nW] = std_wupd(W, Wm, Wh, nW, CL, CR, Sv, Wprev, cfg)
%#codegen
% (12-06) 차로 폭: 양쪽 모두 믿을 만한 실측(신뢰도 ≥ WConf · 길이 ≥ WSpan)일 때만 기록(최근 20개), 3개 이상이면 중앙값
    good = CL.conf >= cfg.WConf && CR.conf >= cfg.WConf && (CL.xr(2) - CL.xr(1)) >= cfg.WSpan && (CR.xr(2) - CR.xr(1)) >= cfg.WSpan && Wm >= cfg.WidthMin && Wm <= cfg.WidthMax;
    if good
        if nW < 20, nW = nW + 1; Wh(nW) = Wm; else, Wh(1:19) = Wh(2:20); Wh(20) = Wm; end
    end
    if nW >= 3
        t = sort(Wh(1:nW)); if mod(nW, 2) == 1, W = t((nW + 1) / 2); else, W = (t(nW / 2) + t(nW / 2 + 1)) / 2; end
    elseif ~Sv, W = Wm; else, W = 0.8 * Wprev + 0.2 * Wm; end
end
