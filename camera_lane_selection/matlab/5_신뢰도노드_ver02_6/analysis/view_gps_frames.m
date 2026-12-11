% 평균 프레임 1~50, 유지 프레임 1~30 의 결과를 그대로 펼쳐 본다 (어느 값도 골라 표시하지 않는다).
% 데이터: gps_frame_sweep.py 가 만든 결과/gps_frame_sweep.csv
% 한 점 = 그 프레임 수를 고정하고, 나머지 값(다른 프레임 수, 곡선/직선 기준)은 가장 높은 것을 자동 선택
here = fileparts(mfilename('fullpath')); out = fullfile(here, '결과');
T = readtable(fullfile(out, 'gps_frame_sweep.csv'));

A = pick(T, 'M', 'N', 50);   % 평균 프레임별
B = pick(T, 'N', 'M', 30);   % 유지 프레임별

figure('Name', '프레임 수에 따른 결과', 'NumberTitle', 'off', 'Color', 'w', 'Position', [60 40 1600 980]);
tl = tiledlayout(3, 2, 'TileSpacing', 'compact', 'Padding', 'compact');
title(tl, '1프레임부터 바꿔 본 결과  (5프레임 = 1초, 정답 = GPS 곡률 반경 100 m 이하)');

nexttile; plotAcc(A, '① 평균 프레임 1~50 : 얼마나 맞히나', '평균에 쓰는 프레임 수', 2);
nexttile; plotAcc(B, '② 유지 프레임 1~30 : 얼마나 맞히나', '연속으로 넘어야 하는 프레임 수', 1);
nexttile; plotPick(A, '③ ①의 각 점에서 자동으로 고른 값', '평균에 쓰는 프레임 수', '짝이 된 유지 프레임', 2);
nexttile; plotPick(B, '④ ②의 각 점에서 자동으로 고른 값', '연속으로 넘어야 하는 프레임 수', '짝이 된 평균 프레임', 1);

nexttile([1 2]);
Z = nan(30, 50);
Z(sub2ind(size(Z), T.N, T.M)) = 100 * T.acc;
imagesc(1:50, 1:30, Z); axis xy; colormap(gca, parula); cb = colorbar; cb.Label.String = '정확도 (%)';
xticks(1:50); yticks(1:2:30); xtickangle(90);
xlabel('평균 프레임'); ylabel('유지 프레임');
title('⑤ 모든 조합 1500개 : 색이 밝을수록 정확 (점을 누르면 값이 보임)');

exportgraphics(gcf, fullfile(out, 'GPS_프레임별.png'), 'Resolution', 130);
writetable(table_ko(A, '평균프레임', '유지프레임'), fullfile(out, 'GPS_평균프레임별.csv'), 'Encoding', 'UTF-8');
writetable(table_ko(B, '유지프레임', '평균프레임'), fullfile(out, 'GPS_유지프레임별.csv'), 'Encoding', 'UTF-8');

function S = pick(T, key, other, n)
S = zeros(n, 7);
for k = 1:n
    r = T(T.(key) == k, :);
    [~, i] = max(r.acc);
    S(k, :) = [k, r.(other)(i), r.on(i), r.off(i), 100 * r.straight(i), 100 * r.curve(i), 100 * r.acc(i)];
end
end

function plotAcc(S, ttl, xl, step)
hold on; grid on; box on;
plot(S(:,1), S(:,5), '-', 'Color', [0.27 0.46 0.77], 'LineWidth', 1.2);
plot(S(:,1), S(:,6), '-', 'Color', [0.95 0.62 0.22], 'LineWidth', 1.2);
plot(S(:,1), S(:,7), 'k.-', 'LineWidth', 1.8, 'MarkerSize', 14);
xlim([1 S(end,1)]); ylim([40 100]); xticks(unique([1, step:step:S(end,1)]));
title(ttl); xlabel(xl); ylabel('%');
legend({'직선을 맞힌 비율', '곡선을 맞힌 비율', '정확도 (둘의 평균)'}, 'Location', 'southeast');
end

function plotPick(S, ttl, xl, partner, step)
yyaxis left; hold on;
plot(S(:,1), S(:,3), '.-', 'Color', [0.85 0.2 0.2]);
plot(S(:,1), S(:,4), '.-', 'Color', [0.2 0.55 0.3]);
ylabel('요레이트 기준 (°/s)'); ylim([0 5]); set(gca, 'YColor', 'k');
yyaxis right;
stairs(S(:,1), S(:,2), ':', 'Color', [0.45 0.45 0.45], 'LineWidth', 1.2);
ylabel([partner ' 수']); set(gca, 'YColor', [0.45 0.45 0.45]);
grid on; box on; xlim([1 S(end,1)]); xticks(unique([1, step:step:S(end,1)]));
title(ttl); xlabel(xl);
legend({'곡선 기준 (이상)', '직선 기준 (미만)', partner}, 'Location', 'northeast');
end

function U = table_ko(S, key, other)
U = array2table([S(:,1:4), round(S(:,5:7), 1)], 'VariableNames', ...
    {key, other, '곡선기준_deg_s', '직선기준_deg_s', '직선맞힘_pct', '곡선맞힘_pct', '정확도_pct'});
end
