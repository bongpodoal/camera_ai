function [ok, X] = std_common(a, b)
%#codegen
    xr = [max(a.xr(1), b.xr(1)) min(a.xr(2), b.xr(2))]; ok = (xr(2) - xr(1)) >= 1.5; X = zeros(1, 12); if ok, X = linspace(xr(1), xr(2), 12); end
end
