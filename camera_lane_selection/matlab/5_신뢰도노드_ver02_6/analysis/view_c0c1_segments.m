function S = view_c0c1_segments(tRange, savePng)
%VIEW_C0C1_SEGMENTS  직선 · 곡선 · 차선 없음 구간을 한 시간축에서 — 구간 · 신뢰도 · 라인 추정을 C0 / C1 로 나눠서 봄
%   view_c0c1_segments                 전체 (표준영상 7,301프레임, 확대 · 이동은 그림에서, 가로축은 모든 칸이 같이 움직임)
%   view_c0c1_segments([780 830])      처음부터 이 시간(초) 범위로 확대
%   view_c0c1_segments(범위, true)     결과/ 에 png 저장
%   위에서 아래: 구간 · 상태 / 신뢰도 점수 / T7 출처 / C0 (옆 위치) / C1 (기울기)
%   C0 · C1 칸 안에 왼쪽(파랑) · 오른쪽(주황) · 경로(초록) 후처리 선, 회색 점 = T7 원래 값(카메라가 실제로 본 프레임만)
%   C1 칸의 빨간 점선 = 곡선 판정 기준 |C1| 0.07
%   구간별 C0 · C1 요약을 표로 출력하고 결과/구간별_C0C1_요약.csv 로 저장
%   데이터: run_pipeline_ver02_6 의 결과 (out/inputs.csv, out/node_cache.mat) — 현재 적용본, C0 · C1 은 X=0 기준 계수 그대로
%   구간 정의: 차선 없음 = 좌우 모두 카메라 실측(src 1)이 아닌 상태가 1초(5프레임) 이상, 그 밖은 노드의 road_mode (0 직선 · 1 곡선)
if nargin < 1, tRange = []; end, if nargin < 2, savePng = false; end
HERE = fileparts(mfilename('fullpath')); OUT = fullfile(HERE, '결과'); FPS = 5;
DATA = fullfile(fileparts(HERE), 'out');
assert(isfile(fullfile(DATA, 'node_cache.mat')), 'run_pipeline_ver02_6 을 먼저 실행해야 함: %s', DATA);
Q = load(fullfile(DATA, 'node_cache.mat'), 'R', 'lines'); R = Q.R; L = Q.lines{1}; Rr = Q.lines{2}; P = Q.lines{3};
T = readtable(fullfile(DATA, 'inputs.csv'), 'Encoding', 'UTF-8'); assert(isequal(T.frame, R.frame), '입력과 결과의 프레임이 다름');
N = height(R); t = (R.frame - R.frame(1)) / FPS;
rawL = T{:, {'tl0', 'tl1'}}; rawR = T{:, {'tr0', 'tr1'}}; rawL(R.srcL ~= 1, :) = NaN; rawR(R.srcR ~= 1, :) = NaN;

NAME = ["직선" "곡선" "차선 없음"]; COL = [0.55 0.75 1.00; 1.00 0.70 0.35; 0.65 0.65 0.65];
seg = 1 + (R.road_mode == 1); noSee = R.srcL ~= 1 & R.srcR ~= 1; d = diff([0; noSee; 0]); a = find(d == 1); b = find(d == -1) - 1;
for k = 1:numel(a), if b(k) - a(k) + 1 >= FPS, seg(a(k):b(k)) = 3; end, end

% ---- 구간별 요약 (변화 = 연속한 두 프레임이 모두 같은 구간 · 해당 값이 있을 때의 |차이|, 95번째 백분위수)
rows = cell(3, 12);
for s = 1:3
    m = seg == s;
    rows(s, :) = {NAME(s), sum(m) / FPS, pct_(R.state(m) == 1), pct_(R.state(m) == 2), pct_(R.state(m) == 3), round(mean(R.confidence(m)), 1), ...
        p95_([jump_(rawL(:, 1), m); jump_(rawR(:, 1), m)]), p95_([jump_(L(:, 1), m & R.srcL == 1); jump_(Rr(:, 1), m & R.srcR == 1)]), p95_(jump_(P(:, 1), m)), ...
        round(mean(abs(P(m, 2)), 'omitnan'), 3), p95_([jump_(rawL(:, 2), m); jump_(rawR(:, 2), m)]), p95_(jump_(P(:, 2), m))};
end
S = cell2table(rows, 'VariableNames', {'구간', '시간_초', 'Good_퍼센트', 'Normal_퍼센트', 'Bad_퍼센트', '평균_신뢰도', ...
    'T7_C0변화95_m', '후처리_C0변화95_m', '경로_C0변화95_m', '경로_C1_평균절댓값', 'T7_C1변화95', '경로_C1변화95'});
writetable(S, fullfile(OUT, '구간별_C0C1_요약.csv'), 'Encoding', 'UTF-8'); disp(S);
disp('C0 변화 = 연속 두 프레임의 옆 위치 차이(m), C1 변화 = 기울기 차이(rad). 모두 95번째 백분위수. T7 = 카메라 실측 프레임끼리, 후처리 = 같은 프레임');

full = isempty(tRange); if full, tRange = [t(1) t(end)]; end
f = figure('Color', 'w', 'Position', [40 40 1600 1000], 'Visible', iff_(savePng, 'off', 'on'));
tl = tiledlayout(f, 11, 1, 'TileSpacing', 'compact', 'Padding', 'compact');
title(tl, '직선 · 곡선 · 차선 없음 구간 — 신뢰도와 라인 추정(C0 · C1)  (파랑 직선 · 주황 곡선 · 회색 차선 없음)');
ax = gobjects(1, 5);
ax(1) = nexttile(tl, 1, [2 1]); band_(ax(1), t, seg, COL, [0.5 3.5]); stairs(ax(1), t, R.state, 'k', 'LineWidth', 1);
yticks(ax(1), 1:3); yticklabels(ax(1), {'Good', 'Normal', 'Bad'}); set(ax(1), 'YDir', 'reverse'); ylabel(ax(1), {'구간 · 확정판', '상태'});
hp3 = gobjects(1, 3); for s = 1:3, hp3(s) = patch(ax(1), NaN, NaN, COL(s, :)); end
legend(ax(1), hp3, arrayfun(@(s) sprintf('%s %.0f초', NAME(s), S.("시간_초")(s)), 1:3, 'UniformOutput', false), 'Location', 'eastoutside');
ax(2) = nexttile(tl, 3, [2 1]); band_(ax(2), t, seg, COL, [0 105]); h1 = plot(ax(2), t, R.score_raw, 'Color', [0.8 0.3 0.3]); h2 = plot(ax(2), t, R.confidence, 'k', 'LineWidth', 1);
ylabel(ax(2), '점수'); legend(ax(2), [h2 h1], {'신뢰도', '프레임 점수'}, 'Location', 'eastoutside');
ax(3) = nexttile(tl, 5); band_(ax(3), t, seg, COL, [-0.3 2.4]); sl = stairs(ax(3), t, R.srcL, 'b'); sr = stairs(ax(3), t, R.srcR + 0.08, 'Color', [0.9 0.45 0]);
yticks(ax(3), 0:2); yticklabels(ax(3), {'없음/가상', '실측', '추정'}); ylabel(ax(3), 'T7 출처'); legend(ax(3), [sl sr], {'왼쪽', '오른쪽'}, 'Location', 'eastoutside');
CL = [0 0.2 1]; CR = [0.9 0.45 0]; CP = [0 0.6 0.2];
ax(4) = nexttile(tl, 6, [3 1]); band_(ax(4), t, seg, COL, [-4 4]);
g = plot(ax(4), t, rawL(:, 1), '.', 'Color', [0.5 0.5 0.5], 'MarkerSize', 4); plot(ax(4), t, rawR(:, 1), '.', 'Color', [0.5 0.5 0.5], 'MarkerSize', 4);
hl = plot(ax(4), t, L(:, 1), 'Color', CL); hr = plot(ax(4), t, Rr(:, 1), 'Color', CR); hp = plot(ax(4), t, P(:, 1), 'Color', CP, 'LineWidth', 1.2);
yline(ax(4), 0, ':'); ylabel(ax(4), 'C0 — 옆 위치 (m)'); legend(ax(4), [g hl hr hp], {'T7 원래 값', '왼쪽 후처리', '오른쪽 후처리', '경로'}, 'Location', 'eastoutside');
ax(5) = nexttile(tl, 9, [3 1]); band_(ax(5), t, seg, COL, [-0.4 0.4]);
g = plot(ax(5), t, rawL(:, 2), '.', 'Color', [0.5 0.5 0.5], 'MarkerSize', 4); plot(ax(5), t, rawR(:, 2), '.', 'Color', [0.5 0.5 0.5], 'MarkerSize', 4);
hl = plot(ax(5), t, L(:, 2), 'Color', CL); hr = plot(ax(5), t, Rr(:, 2), 'Color', CR); hp = plot(ax(5), t, P(:, 2), 'Color', CP, 'LineWidth', 1.2);
yl = yline(ax(5), [-0.07 0.07], 'r--'); ylabel(ax(5), 'C1 — 기울기 (rad)'); xlabel(ax(5), '시간 (초)');
legend(ax(5), [g hl hr hp yl(1)], {'T7 원래 값', '왼쪽 후처리', '오른쪽 후처리', '경로', '곡선 기준 ±0.07'}, 'Location', 'eastoutside');
linkaxes(ax, 'x'); xlim(ax(1), tRange);
if savePng
    nm = fullfile(OUT, sprintf('C0C1_구간_%s.png', iff_(full, '전체', sprintf('%d_%d초', round(tRange(1)), round(tRange(2)))))); exportgraphics(f, nm, 'Resolution', 110); close(f); fprintf('저장: %s\n', nm);
end
if nargout == 0, clear S; end
end

function band_(ax, t, seg, col, yl)
hold(ax, 'on'); d = [true; diff(seg) ~= 0]; a = find(d); b = [a(2:end) - 1; numel(seg)];
for k = 1:numel(a), patch(ax, [t(a(k)) t(b(k)) + 0.2 t(b(k)) + 0.2 t(a(k))], yl([1 1 2 2]), col(seg(a(k)), :), 'FaceAlpha', 0.28, 'EdgeColor', 'none', 'HandleVisibility', 'off'); end
ylim(ax, yl); box(ax, 'on');
end
function j = jump_(x, ok)
k = ok(1:end-1) & ok(2:end); dd = abs(diff(x)); j = dd(k); j = j(isfinite(j));
end
function v = p95_(x), v = NaN; if ~isempty(x), x = sort(x); v = round(x(max(1, ceil(0.95 * numel(x)))), 3); end, end
function p = pct_(m), p = round(100 * mean(m), 1); end
function v = iff_(c, a, b), if c, v = a; else, v = b; end, end
