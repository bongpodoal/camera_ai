function d = std_dev(a, b)
%#codegen
    [ok, X] = std_common(a, b); if ok, d = mean(abs(std_ev(a, X) - std_ev(b, X))); else, d = NaN; end
end
