function [S, Wk] = lp_outlier(S, Wk, P)
%#codegen
% [노드 OutlierGuard] 이상값 방어: 예상값(직전 C0 + v*dt)에서 OutGate 넘게 벗어난 H 의 첫 프레임을 거절(가상 취급, r = 3).
    xo = S.xo;  st = S.st;  v = S.v;  cand = S.cand;  rej = S.rej;  m = Wk.m;  r = Wk.r;  dt = Wk.dt;
    if isfinite(P.OutGate)
        for s = 1:2
            if r(s) == 1
                if st(s) ~= 0 && ~isnan(xo(s)) && (~P.OutVisOnly || st(s) == 1 || st(s) == 3)
                    if abs(m(s) - (xo(s) + v * dt)) > P.OutGate
                        if (~isnan(cand(s)) && abs(m(s) - cand(s)) < P.OutConf) || rej(s) >= P.OutMax
                            cand(s) = NaN;  rej(s) = 0;
                        else
                            r(s) = 3;  cand(s) = m(s);  rej(s) = rej(s) + 1;
                        end
                    else
                        cand(s) = NaN;  rej(s) = 0;
                    end
                end
            end
        end
    end
    S.cand = cand;  S.rej = rej;  Wk.r = r;
end
