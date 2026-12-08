function [Cl, nC] = std_linconf(item, S, prevFr)
%#codegen
% ④-a 후보 정리 + LinConf: 신뢰도 0.35 미만 후보는 곡률(a2,a3)을 버리고 직선으로 다시 피팅. Cl = 8×9 (각 행 [v p1..p4 xr1 xr2 conf id])
% (12-08) 후보 거르기 = lane_std_core frame_ 앞부분: S = 직전 상태(75), prevFr = 직전 프레임 번호
%   - 강한 후보: 신뢰도 ≥ WeakConf(0.2) · 길이 ≥ WeakSpan(2.5 m)
%   - 추적 게이트: 약한 후보라도 신뢰도 ≥ TGConf(0.12) · 길이 ≥ TGSpan(1.5 m) 이고 직전 자기 선(HoldOwnN 안 실측) 예측과 평균 TGate(0.3 m) 안이면 받음
%   - X = 3 m 각도 > MaxAng(12도) 후보 버림(추적 포함) · |Y(3 m)| < MinOff(0.9 m) 차 밑 후보 버림(추적 제외)
    cfg = std_cfg(); f = item(1); nC = item(2); P = reshape(item(6:37), 8, 4); X = reshape(item(38:53), 8, 2); C = item(54:61); Cl = zeros(8, 9);
    pL = std_ln0(); pR = std_ln0();
    if S(1) > 0 && isfinite(prevFr) && f - prevFr == 1
        dt = item(3); vE = item(4); dpsi = item(5); dx = vE * dt * cos(dpsi / 2); dy = vE * dt * sin(dpsi / 2);
        if S(2) > 0 && ~(S(23) > 0) && S(52) < cfg.HoldOwnN, pL = std_move(std_ln(S(2:10)), dx, dy, dpsi); end
        if S(11) > 0 && ~(S(24) > 0) && S(53) < cfg.HoldOwnN, pR = std_move(std_ln(S(11:19)), dx, dy, dpsi); end
    end
    n0 = nC; nC = 0;
    for q = 1:n0
        l = struct('v', true, 'p', P(q, :), 'xr', X(q, :), 'conf', C(q), 'id', q);
        sp = X(q, 2) - X(q, 1); strong = C(q) >= cfg.WeakConf && sp >= cfg.WeakSpan; trk = false;
        if cfg.TGate > 0 && C(q) >= cfg.TGConf && sp >= cfg.TGSpan
            dL = std_dev(l, pL); dR = std_dev(l, pR); trk = (pL.v && ~isnan(dL) && dL < cfg.TGate) || (pR.v && ~isnan(dR) && dR < cfg.TGate);
        end
        y3 = std_ev(l, 3); a3 = std_a3(l);
        if abs(a3) > cfg.MaxAng, strong = false; trk = false; end
        if isfinite(cfg.AngDiff)                                                       % (12-08 v2 보강 2, 끔) 각도 > AngSoft 후보는 같은 쪽 예측 선과 각도 차 ≤ AngDiff 일 때만
            pp = pR; if y3 > 0, pp = pL; end
            if pp.v && abs(a3) > cfg.AngSoft && abs(a3 - std_a3(pp)) > cfg.AngDiff, strong = false; trk = false; end
        end
        if ~trk && abs(y3) < cfg.MinOff, strong = false; end
        if ~(strong || trk), continue; end                                              % 번호 id 는 원래 순번 유지
        nC = nC + 1;
        if l.conf < cfg.LinConf && (abs(l.p(3)) > 0 || abs(l.p(4)) > 0)
            xx = linspace(l.xr(1), l.xr(2), 20); c = polyfit(xx(:), std_ev(l, xx(:)), 1); l.p = [c(2) c(1) 0 0];
        end
        Cl(nC, :) = std_lnv(l);
    end
end
