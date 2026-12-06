function l = std_ln(v)
%#codegen
% 9원소 벡터 [v p1 p2 p3 p4 xr1 xr2 conf id] → 선 구조체
    l = struct('v', v(1) > 0, 'p', [v(2) v(3) v(4) v(5)], 'xr', [v(6) v(7)], 'conf', v(8), 'id', v(9));
end
