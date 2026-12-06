function [V, src] = std_vgate(V, src, R, on, cfg)
%#codegen
% 가상선 조건 (11-25 추가): 가상선 V 의 a0 가 그쪽 마지막 실측 선 R 보다 VGate(10%) 넘게 다르면
%   |a0 가상 − a0 실측| > VGate × |a0 실측|  → 가상선 대신 R 을 그대로 씀 (src 4 = 유지, 출력 2). 횟수 제한 없음.  on = 처음 GateWarm 프레임 지났는가
    if on && R.v && cfg.VGate > 0 && abs(V.p(1) - R.p(1)) > cfg.VGate * abs(R.p(1)), V = R; src = 4; end
end
