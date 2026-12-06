function [F, fused] = std_fuse(M, P, cfg)
%#codegen
% 예측-측정 융합: Y_F = a Y_M + (1-a) Y_P  (두 선 거리가 Gate 이내일 때)
    F = M; fused = 0; if ~P.v, return; end
    d = std_dev(M, P); if isnan(d) || d > cfg.Gate, return; end
    a = min(0.95, max(0.3, cfg.Alpha * (0.5 + M.conf))); X = linspace(M.xr(1), M.xr(2), 30); F.p = std_fit(X, a * std_ev(M, X) + (1 - a) * std_ev(P, X)); fused = 1;
end
