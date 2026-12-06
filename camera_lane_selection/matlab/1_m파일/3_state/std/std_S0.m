function S = std_S0()
%#codegen
% 선정 상태 벡터(47): [v, L(9), R(9), W, coast, conf, vL, vR, hL, hR, gL, gR, mL(9), mR(9), nF, cL, cR] (cL·cR = 실측 선 a0 가 범위 밖인 연속 프레임 수, gL·gR = a0 변화 제한으로 기존 선 유지한 연속 프레임 수, mL·mR = 마지막 실측 선 = 가상선 조건 기준, nF = 시작·초기화 후 처리 프레임 수).  처음/끊김 후의 빈 상태
    cfg = std_cfg(); S = [0 zeros(1, 18) cfg.Wnom 0 0 0 0 0 0 0 0 zeros(1, 18) 0 0 0];
end
