function l = std_move(l0, dx, dy, dpsi)
%#codegen
% Ego Motion: 이전 선을 자차 이동량만큼 옮겨 현재 프레임 좌표로 (X >= 0.3 인 점만 다시 피팅, 고정 크기 마스크)
    l = std_ln0(); X = linspace(l0.xr(1), l0.xr(2), 30); P = [X; std_ev(l0, X)] - [dx; dy]; c = cos(-dpsi); s = sin(-dpsi); Q = [c -s; s c] * P; k = Q(1, :) >= 0.3;
    if nnz(k) < 6, return; end
    xs = Q(1, :); ys = Q(2, :); m = double(k); lo = inf; hi = -inf;
    for j = 1:30, if k(j), lo = min(lo, xs(j)); hi = max(hi, xs(j)); end, end
    V = [xs' .^ 3 xs' .^ 2 xs' ones(30, 1)] .* m'; cc = V \ (ys' .* m');
    l = struct('v', true, 'p', [cc(4) cc(3) cc(2) cc(1)], 'xr', [lo hi], 'conf', l0.conf, 'id', 0);
end
