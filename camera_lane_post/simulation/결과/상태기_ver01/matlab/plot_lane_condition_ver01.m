function plot_lane_condition_ver01(runDir)
%PLOT_LANE_CONDITION_VER01  차선 조건별 상태 비율 (시나리오 11,340장을 환경이 아니라 차선 조건으로 묶음)
%   1) 좌우 차선 종류(H/L/V/X) 조합별  2) 점수 구간별  3) 그 프레임 점수를 정한 차선 조건별 (8장 이상)
%   각 줄: Good·Normal·Bad 비율 막대 + 프레임 수 · 실제 틀림(5 m 앞 0.3 m 넘게) · 카메라인데 틀림(위험)
%   결과: 결과_matlab/차선조건별_좌우차선종류_ver01.png · 차선조건별_점수구간_ver01.png · 차선조건별_조건_ver01.png
S = style_ver01(runDir);
T = read_scen_ver01(S);
st = lane_state_machine_ver01(T.score_v1, T.valid == 1, findgroups(T.sid));
T.st = st;

draw(T, T.pair, '좌우 차선 종류별 상태 (H 카메라로 봄 · L 예측 · V_H 가상(실측 기준) · V_L 가상(예측 기준) · X 없음, 왼쪽/오른쪽)', ...
    '차선조건별_좌우차선종류_ver01.png', S, 0);
edges = [-1 9 29 49 59 69 79 84 89 94 100];
labs = {'0~9', '10~29', '30~49', '50~59', '60~69', '70~79', '80~84', '85~89', '90~94', '95~100'};
b = discretize(T.score_v1, edges, 'categorical', labs);
draw(T, "점수 " + string(b), '점수 구간별 상태', '차선조건별_점수구간_ver01.png', S, 1);
draw(T, T.condition, '그 프레임 점수를 정한 차선 조건별 상태 (8장 이상인 조건)', '차선조건별_조건_ver01.png', S, 0, 8);
end

function draw(T, key, ttl, fname, S, sortByName, minN)
if nargin < 7, minN = 1; end
key = string(key); key(ismissing(key)) = "-";
[g, names] = findgroups(key);
n = splitapply(@numel, T.st, g);
pc = zeros(numel(names), 3);
for k = 1:3, pc(:, k) = splitapply(@(s) mean(s == k) * 100, T.st, g); end
ok = T.ref_ok == 1;
wr = splitapply(@(w, o) mean(w(o == 1)) * 100, T.wrong, double(ok), g);
dang = splitapply(@(s, w, o) sum(s < 3 & w == 1 & o == 1), T.st, T.wrong, double(ok), g);
sc = splitapply(@median, T.score_v1, g);
keep = n >= minN; names = names(keep); n = n(keep); pc = pc(keep, :); wr = wr(keep); dang = dang(keep); sc = sc(keep);
if sortByName, [~, o] = sort(sc, 'descend'); else, [~, o] = sort(n, 'descend'); end
names = names(o); n = n(o); pc = pc(o, :); wr = wr(o); dang = dang(o); sc = sc(o);
m = numel(names);
f = figure('Position', [20 20 2000 160 + 30 * m], 'Visible', 'off');
ax = axes(f, 'Position', [0.40 60 / (160 + 30 * m) 0.36 (30 * m) / (160 + 30 * m)]);
hb = barh(ax, pc, 'stacked', 'BarWidth', 0.72, 'EdgeColor', 'w', 'LineWidth', 1);
for k = 1:3, hb(k).FaceColor = S.col(k, :); end
ax.YDir = 'reverse'; yticks(ax, 1:m); lab = names;
lab(strlength(lab) > 70) = extractBefore(lab(strlength(lab) > 70), 70) + "…";
yticklabels(ax, lab); ax.TickLabelInterpreter = 'none'; xlim(ax, [0 100]); ylim(ax, [0.4 m + 0.6]);
xlabel(ax, '상태 비율 (%)'); box(ax, 'off'); ax.TickLength = [0 0];
for i = 1:m
    left = 0;
    for k = 1:3
        if pc(i, k) >= 12
            c = 'w'; if k == 2, c = 'k'; end
            text(ax, left + pc(i, k) / 2, i, sprintf('%.0f%%', pc(i, k)), 'HorizontalAlignment', 'center', 'FontSize', 8, 'Color', c);
        end
        left = left + pc(i, k);
    end
    w = sprintf('%.1f%%', wr(i)); if isnan(wr(i)), w = '-'; end
    cw = [0.13 0.13 0.13]; if wr(i) >= 10, cw = [0.69 0.16 0.16]; end
    cd = [0.13 0.13 0.13]; if dang(i) > 0, cd = [0.69 0.16 0.16]; end
    text(ax, 102, i, sprintf('%d', n(i)), 'FontSize', 8.5);
    text(ax, 111, i, sprintf('%.0f', sc(i)), 'FontSize', 8.5);
    text(ax, 119, i, w, 'FontSize', 8.5, 'Color', cw);
    text(ax, 130, i, sprintf('%d', dang(i)), 'FontSize', 8.5, 'Color', cd);
end
hd = {'프레임', '점수', '실제 틀림', '카메라인데 틀림'}; xs = [102 111 119 130];
for h = 1:4, text(ax, xs(h), 0.2, hd{h}, 'FontSize', 8.5, 'Color', [0.42 0.42 0.42]); end
legend(ax, hb, S.name, 'Location', 'northoutside', 'Orientation', 'horizontal', 'Box', 'off');
annotation(f, 'textbox', [0.005 0.93 0.9 0.07], 'String', {ttl, ['상태 = 상태기 ver01 결과 · 실제 틀림 = 경로가 5 m 앞에서 0.3 m 넘게 틀린 비율 · ' ...
    '카메라인데 틀림 = Good·Normal(카메라 주행)인데 실제로 틀린 프레임 수 (빨간 글자 = 위험)']}, 'EdgeColor', 'none', 'FontSize', 11, 'FontName', S.font, 'Interpreter', 'none');
exportgraphics(f, fullfile(S.out, fname), 'Resolution', 110); close(f);
end
