function fg = dbg_plot_a0a1(R, outPng, ttl)
% DBG_PLOT_A0A1  L1·R1 의 a0(위, −3~3 m)·a1(아래, −1~1) 시간축 비교 그림 (step6_state · show_results 공용).
%   R = state 표 (행 = 프레임): [frame nCand valid srcL srcR tl0 tl1 tl2 tl3 tr0 tr1 tr2 tr3 W (reset)] — table 도 됨
%   실측(src 1) = 진한 점, 추정·가상 = 옅은 점, 프레임이 끊긴 곳은 선을 끊음.  outPng 를 주면 그림 저장.
    if istable(R), R = R{:, :}; end
    if nargin < 2, outPng = ''; end
    if nargin < 3 || isempty(ttl), ttl = 'L1·R1 a0·a1'; end
    R = sortrows(R, 1); f = R(:, 1); sL = R(:, 4); sR = R(:, 5);
    if size(R, 2) >= 15, nReset = sum(R(:, 15)); else, nReset = 1 + sum(diff(f) ~= 1); end
    cL = [0.10 0.30 0.95]; cR = [1.00 0.50 0.00];
    fg = figure('Name', ttl, 'Color', 'w', 'Position', [60 60 1400 720]); try, theme(fg, 'light'); catch, end
    t = tiledlayout(2, 1, 'TileSpacing', 'compact', 'Padding', 'compact');
    nm = {'a0 (m, 차량 위치에서 옆 거리)', 'a1 (기울기)'}; col = [6 10; 7 11];
    for k = 1:2
        ax = nexttile; hold on; grid on; yL = R(:, col(k, 1)); yR = R(:, col(k, 2));
        [x, y] = gap_(f, yL); plot(x, y, '-', 'Color', [cL 0.5], 'LineWidth', 0.5, 'DisplayName', 'L1');
        [x, y] = gap_(f, yR); plot(x, y, '-', 'Color', [cR 0.5], 'LineWidth', 0.5, 'DisplayName', 'R1');
        a = yL; a(sL ~= 1) = NaN; b = yL; b(sL == 1) = NaN;
        plot(f, a, '.', 'Color', cL, 'MarkerSize', 6, 'DisplayName', 'L1 실측'); plot(f, b, '.', 'Color', 0.5 * cL + 0.5, 'MarkerSize', 5, 'DisplayName', 'L1 추정·가상');
        a = yR; a(sR ~= 1) = NaN; b = yR; b(sR == 1) = NaN;
        plot(f, a, '.', 'Color', cR, 'MarkerSize', 6, 'DisplayName', 'R1 실측'); plot(f, b, '.', 'Color', 0.5 * cR + 0.5, 'MarkerSize', 5, 'DisplayName', 'R1 추정·가상');
        yline(0, 'k:', 'HandleVisibility', 'off'); ylabel(nm{k}); xlim([min(f) - 1, max(f) + 1]);
        if k == 1, ylim([-3 3]); else, ylim([-1 1]); end
        legend('Location', 'eastoutside');
    end
    xlabel(ax, '프레임');
    title(t, sprintf('%s: L1(파랑)·R1(주황) · %d프레임 (%d~%d) · 양쪽 실측 %d · 한쪽 %d · 없음 %d · 초기화 %d번', ttl, numel(f), min(f), max(f), ...
        sum(sL == 1 & sR == 1), sum(xor(sL == 1, sR == 1)), sum(sL ~= 1 & sR ~= 1), nReset), 'Interpreter', 'none');
    if ~isempty(outPng), exportgraphics(fg, outPng); end
end

function [x, y] = gap_(f, v)                                                         % 프레임이 끊긴 곳에 NaN 을 넣어 선을 끊음
    x = f(1); y = v(1);
    for i = 2:numel(f), if f(i) - f(i - 1) > 1, x(end + 1) = NaN; y(end + 1) = NaN; end, x(end + 1) = f(i); y(end + 1) = v(i); end %#ok<AGROW>
end
