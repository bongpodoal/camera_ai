function c = std_center(L, R)
%#codegen
% 좌우 선의 중심선 (겹침이 짧으면 더 긴 선의 범위를 씀)
    c = std_ln0(); [ok, X] = std_common(L, R); x1 = X(1); x2 = X(12);
    if ~ok
        if (L.xr(2) - L.xr(1)) >= (R.xr(2) - R.xr(1)), xr = L.xr; else, xr = R.xr; end
        if (xr(2) - xr(1)) < 1.5, return; end
        x1 = xr(1); x2 = xr(2);
    end
    X = linspace(x1, x2, 30); c = struct('v', true, 'p', std_fit(X, (std_ev(L, X) + std_ev(R, X)) / 2), 'xr', [X(1) X(30)], 'conf', min(L.conf, R.conf), 'id', 0);
end
