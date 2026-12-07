function [F, src, n] = std_a0gate(F, src, P, n0, fake, cfg)
%#codegen
% a0·a1 변화 제한 (11-25 추가): 후보에서 잡은 선 F 가 기존 선 P(직전 선을 ego 이동한 것)보다
%   |a0 새 − a0 기존| > A0Gate(30%) × |a0 기존|  또는 |a1 새 − a1 기존| > A1Gate 또는 |a0 새 − a0 기존| ≥ A0Abs(1 m, 11-25 사용; A0Gate·A1Gate 는 0 = 끔)  → 오감지로 보고 기존 선을 그대로 씀(src 4 = 예측, 출력 2). 연속 A0HoldMax 프레임까지만 (n = 연속 유지 수)
    n = 0; if fake && F.conf >= cfg.StrongConf && (F.xr(2) - F.xr(1)) >= cfg.StrongSpan, return; end   % (12-06) 직전 선이 가상선에서 이어진 것이면 강한 실측 후보는 제한 없이 받음
    if ~P.v || (cfg.A0Gate <= 0 && cfg.A1Gate <= 0 && cfg.A0Abs <= 0), return; end
    jump = (cfg.A0Gate > 0 && abs(F.p(1) - P.p(1)) > cfg.A0Gate * abs(P.p(1))) || (cfg.A1Gate > 0 && abs(F.p(2) - P.p(2)) > cfg.A1Gate) || (cfg.A0Abs > 0 && abs(F.p(1) - P.p(1)) >= cfg.A0Abs);
    if jump && n0 < cfg.A0HoldMax, F = P; src = 4; n = n0 + 1; end
end
