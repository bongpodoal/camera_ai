function [Cl2, nC2] = std_exclude(Cl, nC, exL, exR)
%#codegen
% ④-b 후보 제외: MinRun 이 버리기로 한 후보(번호 exL/exR)를 목록에서 뺀다 (0 = 없음)
    Cl2 = zeros(8, 9); nC2 = 0;
    for q = 1:nC, if Cl(q, 9) ~= exL && Cl(q, 9) ~= exR, nC2 = nC2 + 1; Cl2(nC2, :) = Cl(q, :); end, end
end
