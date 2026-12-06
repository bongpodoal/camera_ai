function [FL, FR, sL, sR, cL, cR] = std_range(FL, FR, sL, sR, pL, pR, c0L, c0R, Wprev, cfg)
%#codegen
% a0 범위 검사 (11-25 추가): 실측 선(src 1·2)의 a0 가 왼쪽 0 < a0 < RangeMax(4 m) · 오른쪽 −RangeMax < a0 < 0 밖이면
%   RangeHold(5프레임 = 1 s) 동안 대기 — 이전 선(pL·pR)이 있으면 유지(src 4), 없으면 반대쪽이 정상 실측일 때 그 선에서 가상선(src 3),
%   그것도 안 되면(양쪽 다 밖) 출력 없음. RangeHold 프레임 넘게 계속 밖이면 그 선을 인정. cL·cR = 범위 밖 연속 프레임 수
    oL = (sL == 1 || sL == 2) && ~(FL.p(1) > 0 && FL.p(1) < cfg.RangeMax);
    oR = (sR == 1 || sR == 2) && ~(FR.p(1) < 0 && FR.p(1) > -cfg.RangeMax);
    cL = 0; cR = 0; if oL, cL = c0L + 1; end, if oR, cR = c0R + 1; end
    wL = oL && cL <= cfg.RangeHold; wR = oR && cR <= cfg.RangeHold;
    if wL && pL.v, FL = pL; sL = 4; wL = false; end
    if wR && pR.v, FR = pR; sR = 4; wR = false; end
    if wL && ~wR && (sR == 1 || sR == 2), [FL, ~] = std_virt(pL, 0, 1, FR, Wprev, cfg); sL = 3; wL = false; end
    if wR && ~wL && (sL == 1 || sL == 2), [FR, ~] = std_virt(pR, 0, -1, FL, Wprev, cfg); sR = 3; wR = false; end
    if wL || wR, FL = std_ln0(); FR = std_ln0(); sL = 0; sR = 0; end
end
