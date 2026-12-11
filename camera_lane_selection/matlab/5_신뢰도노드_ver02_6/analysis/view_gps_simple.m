% 선 그래프 2개: 한쪽 프레임을 고정하고 다른 쪽을 바꿨을 때의 정확도
% 데이터: gps_condition_table.py 가 만든 결과/gps_condition_table.csv (조건 8개)
HOLD = 17;   % ① 에서 고정하는 유지 프레임 (바꿔서 다시 실행하면 됨)
AVG  = 15;   % ② 에서 고정하는 평균 프레임

here = fileparts(mfilename('fullpath')); out = fullfile(here, '결과');
o = delimitedTextImportOptions('NumVariables', 14, 'Encoding', 'UTF-8', 'DataLines', [2 Inf]);
o.VariableNames = {'M_avg','N_hold','on','off','delay_frames','curves_found', ...
    'r50_gps','r100_gps','r150_gps','r50_const','r100_const','r150_const','front_half','back_half'};
o = setvartype(o, o.VariableNames, 'double');
T = readtable(fullfile(out, 'gps_condition_table.csv'), o);
C1 = mean(T{end, 7:14}); T = T(1:end-1, :);

figure('Name', '프레임별 정확도', 'NumberTitle', 'off', 'Color', 'w', 'Position', [80 60 1300 800]);
tiledlayout(2, 1, 'TileSpacing', 'compact', 'Padding', 'compact');

nexttile;
S = sortrows(T(T.N_hold == HOLD, :), 'M_avg');
draw(S.M_avg, S{:, 7:14}, C1);
title(sprintf('① 평균 프레임을 바꾸면  (유지 프레임 %d 로 고정)', HOLD)); xlabel('평균 프레임'); xticks([1 5:5:50]);

nexttile;
S = sortrows(T(T.M_avg == AVG, :), 'N_hold');
draw(S.N_hold, S{:, 7:14}, C1);
title(sprintf('② 유지 프레임을 바꾸면  (평균 프레임 %d 로 고정)', AVG)); xlabel('유지 프레임'); xticks(1:30);

exportgraphics(gcf, fullfile(out, 'GPS_선그래프.png'), 'Resolution', 130);

function draw(x, V, C1)
hold on; grid on; box on;
fill([x; flipud(x)], [min(V, [], 2); flipud(max(V, [], 2))], [0.75 0.82 0.95], 'EdgeColor', 'none');
plot(x, mean(V, 2), 'k.-', 'LineWidth', 2, 'MarkerSize', 16);
yline(C1, '--', 'Color', [0.85 0.1 0.1], 'LineWidth', 1.5);
xlim([x(1) x(end)]); ylim([55 95]); ylabel('정확도 (%)');
legend({'조건 8개 중 가장 낮은 값 ~ 가장 높은 값', '조건 8개의 평균', sprintf('현재 C1 평균 %.1f%%', C1)}, 'Location', 'southeast');
end
