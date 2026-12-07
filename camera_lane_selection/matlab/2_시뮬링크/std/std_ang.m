function a = std_ang(l)
%#codegen
% [12-07] X = 4.5 m 에서 선 각도(도). 좌우 평행 검사(ParAng)에 씀
    x = 4.5; a = atand(l.p(2) + 2 * l.p(3) * x + 3 * l.p(4) * x ^ 2);
end
