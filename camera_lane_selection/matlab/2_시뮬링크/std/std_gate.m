function [Sc, hist] = std_gate(Sc_d, hist_d, reset)
%#codegen
% ③ 상태 게이트: 프레임 번호가 끊겼으면(reset) 확정 상태와 검출 이력을 비운다.  hist = [개수 프레임8 실측여부(8×2)]
    Sc = Sc_d; hist = hist_d; if reset > 0, W0 = Sc_d(20); Sc = std_S0(); Sc(20) = W0; Sc(55:75) = Sc_d(55:75); hist = zeros(1, 25); end   % 차로 폭은 기억 (11-26)
end
