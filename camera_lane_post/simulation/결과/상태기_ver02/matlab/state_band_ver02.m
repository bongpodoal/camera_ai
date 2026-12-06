function state_band_ver02(ax, x, st, S)
%STATE_BAND_VER02  상태(1 Good · 2 Normal · 3 Bad)를 축 배경 띠로 깔기. 같은 상태가 이어진 구간마다 사각형 하나.
yl = [-1e9 1e9]; hold(ax, 'on');
j = 1; n = numel(st);
while j <= n
    k = j;
    while k < n && st(k + 1) == st(j), k = k + 1; end
    patch(ax, [x(j) - 0.5, x(k) + 0.5, x(k) + 0.5, x(j) - 0.5], [yl(1) yl(1) yl(2) yl(2)], S.bg(st(j), :), ...
        'EdgeColor', 'none', 'HandleVisibility', 'off');
    j = k + 1;
end
ax.Layer = 'top';
end
