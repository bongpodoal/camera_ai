% 곡선 진입 유지 프레임 1~15, 직선 복귀 유지 프레임 1~30 을 따로 바꾼 결과
% 데이터: gps_inout_sweep.py 가 만든 결과/gps_inout_sweep.csv  (평균 프레임은 1~15)
% 한 점 = 그 프레임 수를 고정하고, 나머지 값은 정확도가 가장 높은 것을 자동 선택
here = fileparts(mfilename('fullpath')); out = fullfile(here, '결과');
T = readtable(fullfile(out, 'gps_inout_sweep.csv'));
% 지연은 계산값: 직선에서 3 deg/s 로 돌기 시작했을 때 곡선 판정까지의 프레임.
% (영상과 GPS 를 추정으로 맞춰 정답지로는 초 단위 지연을 잴 수 없다)
T.delay = ceil(T.M .* T.on / 3 - 1e-9) + T.Nin - 1;
T.delay(T.on > 3) = NaN;   % 3 deg/s 로는 곡선 판정이 안 되는 설정
C1 = 68.1;   % 현재 방식(C1 0.07, 5프레임)의 정확도, 같은 GPS 정답

A = pick(T, T.Nin, 15);
B = pick(T, T.Nout, 30);

figure('Name', '진입 · 복귀 프레임에 따른 결과', 'NumberTitle', 'off', 'Color', 'w', 'Position', [60 40 1600 980]);
tl = tiledlayout(3, 2, 'TileSpacing', 'compact', 'Padding', 'compact');
title(tl, '곡선 진입 프레임과 직선 복귀 프레임을 따로 바꾼 결과  (5프레임 = 1초, 평균 프레임 1~15)');

nexttile; plotAcc(A, C1, '① 진입 프레임 1~15 : 얼마나 맞히나', '곡선으로 바꾸기까지 연속 프레임', 1);
nexttile; plotAcc(B, C1, '② 복귀 프레임 1~30 : 얼마나 맞히나', '직선으로 돌아오기까지 연속 프레임', 1);
nexttile; plotDelay(A, '③ ①의 각 설정의 지연 (3°/s 로 돌 때, 계산값)', '진입 프레임', 1);
nexttile; plotDelay(B, '④ ②의 각 설정의 지연 (3°/s 로 돌 때, 계산값)', '복귀 프레임', 1);

Z = nan(30, 15); D = Z;
for i = 1:15
    for j = 1:30
        r = T(T.Nin == i & T.Nout == j, :);
        [~, k] = max(r.acc);
        Z(j, i) = 100 * r.acc(k); D(j, i) = r.delay(k);
    end
end
heat(Z, '⑤ 진입 x 복귀 : 정확도 (밝을수록 정확)', '정확도 (%)', parula);
heat(D, '⑥ 진입 x 복귀 : ⑤ 설정의 지연 (계산값, 밝을수록 빠름)', '지연 (프레임)', flipud(parula));

exportgraphics(gcf, fullfile(out, 'GPS_진입복귀.png'), 'Resolution', 130);
writetable(table_ko(A, '진입프레임'), fullfile(out, 'GPS_진입프레임별.csv'), 'Encoding', 'UTF-8');
writetable(table_ko(B, '복귀프레임'), fullfile(out, 'GPS_복귀프레임별.csv'), 'Encoding', 'UTF-8');

function S = pick(T, key, n)
% 열: 1 키 · 2 평균 M · 3 진입 · 4 복귀 · 5 곡선기준 · 6 직선기준 · 7 직선 · 8 곡선 · 9 정확도 · 10 지연 · 11 알아챈 곡선 수
S = zeros(n, 11);
for k = 1:n
    r = T(key == k, :);
    [~, i] = max(r.acc);
    S(k, :) = [k, r.M(i), r.Nin(i), r.Nout(i), r.on(i), r.off(i), ...
        100 * r.straight(i), 100 * r.curve(i), 100 * r.acc(i), r.delay(i), r.found(i)];
end
end

function plotAcc(S, C1, ttl, xl, step)
hold on; grid on; box on;
plot(S(:,1), S(:,7), '-', 'Color', [0.27 0.46 0.77], 'LineWidth', 1.2);
plot(S(:,1), S(:,8), '-', 'Color', [0.95 0.62 0.22], 'LineWidth', 1.2);
plot(S(:,1), S(:,9), 'k.-', 'LineWidth', 1.8, 'MarkerSize', 14);
yline(C1, '--', '현재 C1 68.1%', 'Color', [0.8 0.15 0.15], 'LineWidth', 1.2, 'HandleVisibility', 'off');
xlim([1 S(end,1)]); ylim([40 100]); xticks(1:step:S(end,1));
title(ttl); xlabel(xl); ylabel('%');
legend({'직선을 맞힌 비율', '곡선을 맞힌 비율', '정확도 (둘의 평균)'}, 'Location', 'southeast');
end

function plotDelay(S, ttl, xl, step)
yyaxis left;
bar(S(:,1), S(:,10), 'FaceColor', [0.6 0.7 0.9]); ylabel('지연 (프레임)'); set(gca, 'YColor', 'k');
yyaxis right;
plot(S(:,1), S(:,11), 'k.-', 'MarkerSize', 12); ylim([0 11]); ylabel('알아챈 곡선 수 (10곳 중)'); set(gca, 'YColor', 'k');
grid on; box on; xlim([0.4 S(end,1) + 0.6]); xticks(1:step:S(end,1));
title(ttl); xlabel(xl);
end

function heat(Z, ttl, unit, map)
ax = nexttile;
imagesc(1:15, 1:30, Z, 'AlphaData', ~isnan(Z)); axis xy; colormap(ax, map); cb = colorbar; cb.Label.String = unit;
xticks(1:15); yticks(1:2:30); xlabel('진입 프레임'); ylabel('복귀 프레임');
title(ttl);
end

function U = table_ko(S, key)
U = array2table([S(:,1:6), round(S(:,7:10), 1), S(:,11)], 'VariableNames', ...
    {key, '평균프레임', '진입', '복귀', '곡선기준_deg_s', '직선기준_deg_s', '직선맞힘_pct', '곡선맞힘_pct', '정확도_pct', '지연_프레임_계산', '알아챈곡선수'});
end
