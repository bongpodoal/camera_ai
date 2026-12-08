function a = std_a3(l)
%#codegen
% (12-08) X = 3 m 에서 선 각도(도)
    a = atand(l.p(2) + 6 * l.p(3) + 27 * l.p(4));
end
