function [S1, pred] = std_ego(S, item, prevFr)
%#codegen
% ④-c Ego Motion 예측: 이전 L/R 선을 자차 이동(속도·dt, 헤딩 변화)만큼 옮기고 진행 경로(중심선)를 만든다. 번호가 끊기면 상태 초기화.
%    pred = [예측 L(9) 예측 R(9) 예측 중심선(9) havePred W useW]  (30)
    f = item(1); dt = item(3); vE = item(4); dpsi = item(5); S1 = S;
    if isnan(f) || f - prevFr ~= 1, W0 = S(20); S1 = std_S0(); S1(20) = W0; S1(55:75) = S(55:75); end   % 번호가 끊겨도 마지막 차로 폭은 기억 (11-26)
    dx = vE * dt * cos(dpsi / 2); dy = vE * dt * sin(dpsi / 2);
    pL = std_ln0(); pR = std_ln0(); pC = std_ln0(); have = false;
    if S1(1) > 0
        pL = std_move(std_ln(S1(2:10)), dx, dy, dpsi); pR = std_move(std_ln(S1(11:19)), dx, dy, dpsi);
        if pL.v && pR.v, pC = std_center(pL, pR); have = pC.v; end
    end
    if ~have, pL = std_ln0(); pR = std_ln0(); end
    cfg = std_cfg(); pred = [std_lnv(pL) std_lnv(pR) std_lnv(pC) double(have) S1(20) double(S1(55) >= cfg.WMinN)];   % (12-06) 29 차로 폭, 30 폭 기록 충분한가
end
