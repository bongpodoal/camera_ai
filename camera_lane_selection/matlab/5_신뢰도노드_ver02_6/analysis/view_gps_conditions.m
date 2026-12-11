% 같은 1,500개 설정을 조건 8가지로 채점한 자료. 순위나 선정 없이 그대로 보여준다.
% 데이터: gps_condition_table.py 가 만든 결과/gps_condition_table.csv
here = fileparts(mfilename('fullpath')); out = fullfile(here, '결과');
o = delimitedTextImportOptions('NumVariables', 14, 'Encoding', 'UTF-8', 'DataLines', [2 Inf]);
o.VariableNames = {'M_avg','N_hold','on','off','delay_frames','curves_found', ...
    'r50_gps','r100_gps','r150_gps','r50_const','r100_const','r150_const','front_half','back_half'};
o = setvartype(o, o.VariableNames, 'double');
T = readtable(fullfile(out, 'gps_condition_table.csv'), o);
C1 = T(end, :); T = T(1:end-1, :);   % 마지막 줄은 현재 방식(C1)

cond = o.VariableNames(7:14);
name = {'① 반경 50 m', '② 반경 100 m  (기준값을 여기서 맞춤)', '③ 반경 150 m', '④ 반경 50 m · 다른 위치맞춤', ...
        '⑤ 반경 100 m · 다른 위치맞춤', '⑥ 반경 150 m · 다른 위치맞춤', '⑦ 앞 절반만', '⑧ 뒤 절반만'};

figure('Name', '조건 8가지 지도', 'NumberTitle', 'off', 'Color', 'w', 'Position', [40 40 1600 950]);
tl = tiledlayout(4, 2, 'TileSpacing', 'compact', 'Padding', 'compact');
title(tl, '같은 설정 1,500개를 조건만 바꿔 채점  (색 범위는 8개 모두 55~95%, 점을 누르면 값이 보임)');
for k = 1:8
    ax = nexttile;
    Z = nan(30, 50); Z(sub2ind(size(Z), T.N_hold, T.M_avg)) = T.(cond{k});
    imagesc(1:50, 1:30, Z, [55 95]); axis xy; colormap(ax, parula);
    title(sprintf('%s   (C1 = %.1f%%)', name{k}, C1.(cond{k})));
    xticks([1 5:5:50]); yticks([1 5:5:30]); xlabel('평균 프레임'); ylabel('유지 프레임');
end
cb = colorbar; cb.Layout.Tile = 'east'; cb.Label.String = '정확도 (%)';
exportgraphics(gcf, fullfile(out, 'GPS_조건8_지도.png'), 'Resolution', 120);

% 지금까지 대화에 나온 설정들 (선정한 것이 아님)
pickMN = [15 15; 15 17; 13 15; 16 21; 44 12];
V = zeros(8, size(pickMN, 1) + 1); lab = cell(1, size(pickMN, 1) + 1); tab = cell(size(V, 2), 14);
for i = 1:size(pickMN, 1)
    r = T(T.M_avg == pickMN(i,1) & T.N_hold == pickMN(i,2), :);
    V(:, i) = r{1, cond}';
    lab{i} = sprintf('평균 %d · 유지 %d (%.1f/%.1f)', r.M_avg, r.N_hold, r.on, r.off);
    tab(i, :) = num2cell(r{1, :});
end
V(:, end) = C1{1, cond}'; lab{end} = '현재 C1';
tab(end, :) = num2cell(C1{1, :}); tab{end, 1} = 'C1'; tab{end, 2} = 5;

f = figure('Name', '대화에 나온 설정 비교', 'NumberTitle', 'off', 'Color', 'w', 'Position', [80 80 1500 800]);
ax = axes(f, 'Position', [0.05 0.42 0.92 0.5]);
bar(ax, V); ylim(ax, [40 100]); grid(ax, 'on');
xticklabels(ax, {'반경50', '반경100', '반경150', '반경50 다른맞춤', '반경100 다른맞춤', '반경150 다른맞춤', '앞 절반', '뒤 절반'});
ylabel(ax, '정확도 (%)'); legend(ax, lab, 'Location', 'northoutside', 'NumColumns', 3);
uitable(f, 'Units', 'normalized', 'Position', [0.05 0.05 0.92 0.3], 'Data', tab, ...
    'ColumnName', {'평균', '유지', '곡선기준', '직선기준', '지연(프레임)', '알아챈곡선/10', '반경50', '반경100', '반경150', '50 다른', '100 다른', '150 다른', '앞절반', '뒤절반'});
exportgraphics(ax, fullfile(out, 'GPS_조건8_비교.png'), 'Resolution', 120);
