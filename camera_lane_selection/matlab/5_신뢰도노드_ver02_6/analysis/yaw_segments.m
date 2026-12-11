% 직선 · 곡선 · 차선 없음 구간 나누기 (직선/곡선은 요레이트 기준, yaw_road_mode.m)
% 차선 없음 = T7 의 좌우 선이 모두 실측(1)·추정(2)이 아닌 상태 3프레임째부터 (노드 fcn_no_lane 과 같은 정의, 2026-12-11)
% 선 · 신뢰도 결과는 그대로이고 구간 이름만 바꾼 것 (노드는 C1 기준 road_mode 로 계산한 값)
here = fileparts(mfilename('fullpath')); out = fullfile(here, '결과');
Q = load(fullfile(fileparts(here), 'out', 'node_cache.mat'), 'R'); R = Q.R;
N = height(R); t = (R.frame - R.frame(1)) / 5;
[mode, avg] = yaw_road_mode(R.frame);

NAME = ["직선" "곡선" "차선 없음"]; COL = [0.55 0.75 1.00; 1.00 0.70 0.35; 0.65 0.65 0.65];
noSee = ~ismember(R.srcL, [1 2]) & ~ismember(R.srcR, [1 2]);
d = diff([false; noSee; false]); a = find(d == 1); b = find(d == -1) - 1;
seg = 1 + mode; old = 1 + (R.road_mode == 1);
for k = 1:numel(a), if b(k) - a(k) + 1 >= 3, seg(a(k) + 2:b(k)) = 3; old(a(k) + 2:b(k)) = 3; end, end

sa = find([true; diff(seg) ~= 0]); sb = [sa(2:end) - 1; N];
list = table((1:numel(sa))', NAME(seg(sa))', R.frame(sa), R.frame(sb), t(sa), t(sb), (sb - sa + 1) / 5, ...
    'VariableNames', {'번호', '구간', '시작_프레임', '끝_프레임', '시작_초', '끝_초', '길이_초'});
writetable(list, fullfile(out, '요레이트_구간목록.csv'), 'Encoding', 'UTF-8');

% ---- 구간별 캐시: seg(k) = 구간 k 한 곳, byType = 직선 · 곡선 · 차선 없음끼리 모은 것
%      R = 노드 결과(상태 · 신뢰도 등), left · right · path = 후처리 선 3차식 (N x 4)
L = load(fullfile(fileparts(here), 'out', 'node_cache.mat'), 'lines'); L = L.lines;
cut = @(r) struct('frame', R.frame(r), 'yaw_avg', avg(r), 'R', R(r, :), 'left', L{1}(r, :), 'right', L{2}(r, :), 'path', L{3}(r, :));
segs = cell(numel(sa), 1);
for k = 1:numel(sa)
    c = cut((sa(k):sb(k))'); c.no = k; c.type = NAME(seg(sa(k))); segs{k} = c;
end
byType = struct('straight', cut(find(seg == 1)), 'curve', cut(find(seg == 2)), 'noLane', cut(find(seg == 3)));
frameType = table(R.frame, NAME(seg)', mode, avg, 'VariableNames', {'frame', 'type', 'yaw_mode', 'yaw_avg'});
rule = struct('avgFrames', 15, 'holdFrames', 17, 'curveOn', 1.3, 'straightOff', 0.4, 'noLaneFrames', 3);
seg_cache = struct('rule', rule, 'list', list, 'frameType', frameType, 'segs', {segs}, 'byType', byType);
save(fullfile(out, '요레이트_구간_cache.mat'), '-struct', 'seg_cache');

for s = 1:3
    m = seg == s;
    fprintf('%s: %d곳, %d프레임, %.0f초 (%.1f%%) | Good %.1f Normal %.1f Bad %.1f | 지금(C1) 기준 %.0f초\n', NAME(s), ...
        sum(seg(sa) == s), sum(m), sum(m) / 5, 100 * mean(m), 100 * mean(R.state(m) == 1), 100 * mean(R.state(m) == 2), ...
        100 * mean(R.state(m) == 3), sum(old == s) / 5);
end

figure('Name', '요레이트 기준 구간', 'NumberTitle', 'off', 'Color', 'w', 'Position', [60 80 1500 760]);
tl = tiledlayout(2, 1, 'TileSpacing', 'compact', 'Padding', 'compact');
title(tl, '구간 (파랑 직선 · 주황 곡선 · 회색 차선 없음),  검은 선 = 요레이트 15프레임 평균의 크기');
part = {R.frame <= 3750, R.frame > 3750};
for p = 1:2
    ax = nexttile; hold on; box on;
    r = find(part{p});
    for k = 1:numel(sa)
        i = max(sa(k), r(1)); j = min(sb(k), r(end));
        if i > j, continue; end
        patch(ax, [R.frame(i) R.frame(j) + 1 R.frame(j) + 1 R.frame(i)], [0 0 6 6], COL(seg(sa(k)), :), ...
            'EdgeColor', 'none', 'FaceAlpha', 0.45, 'HandleVisibility', 'off');
    end
    plot(R.frame(r), avg(r), 'k', 'LineWidth', 1);
    yline(1.3, 'r--', '곡선 1.3'); yline(0.4, '--', '직선 0.4', 'Color', [0 0.3 0.8], 'LabelVerticalAlignment', 'bottom');
    xlim([R.frame(r(1)) R.frame(r(end))]); ylim([0 6]); ylabel('°/s'); xlabel('프레임');
end
exportgraphics(gcf, fullfile(out, '요레이트_구간.png'), 'Resolution', 130);
