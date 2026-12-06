function [res, Sf] = std_final(exL, exR, res1, S1, res4, S4)
%#codegen
% ⑦ 결과 선택: 버린 후보가 있으면 다시 계산한 결과(res4,S4), 없으면 가계산 결과(res1,S1)
    if exL > 0 || exR > 0, res = res4; Sf = S4; else, res = res1; Sf = S1; end
end
