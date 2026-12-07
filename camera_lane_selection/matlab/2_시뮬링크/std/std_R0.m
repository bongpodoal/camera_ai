function r = std_R0()
%#codegen
% 결과 벡터(25): [state srcL srcR L(9) R(9) W conf lid rid]. state 1 both 2 left_only 3 right_only 4 coast 5 lost; src 0 없음 1 measured 2 fused 3 virtual 4 predicted
    cfg = std_cfg(); r = [5 0 0 zeros(1, 18) cfg.Wnom 0 0 0];
end
