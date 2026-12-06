function y = std_ev(l, X)
%#codegen
    y = l.p(1) + X .* (l.p(2) + X .* (l.p(3) + X .* l.p(4)));
end
