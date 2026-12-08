function S = analyze_segments(tRange, mode)
%ANALYZE_SEGMENTS  직선 · 곡선 · 차선 없는 구간을 시간축으로 보고, 라인 추정(T7 원래 값 vs 후처리)을 분석
%   analyze_segments            전체 (표준영상 7,301프레임)
%   analyze_segments([300 360]) 300~360 초만 확대해서 보기
%   analyze_segments([], 'near')        3.5 m 판 전체  ([780 830] 처럼 시간도 줄 수 있음)
%                                       그림 구성은 현재 판과 같고, 선 위치만 3.5 m 앞 값
%   analyze_segments([], 'compare')     3.5 m 판에 현재 적용본(분홍 점선)과 X=0 경로 칸을 덧붙임
%   데이터: run_pipeline_ver02_6 의 결과 (out/inputs.csv, out/node_cache.mat)
%   저장: 이 폴더의 결과/ (그림 2장, 구간 목록 CSV, 구간별 요약 CSV)
%   구간 정의: 차선 없음 = 좌우 모두 카메라 실측(src 1)이 아닌 상태가 1초(5프레임) 이상,
%             그 밖은 노드의 road_mode (0 직선 · 1 곡선, |C1| 0.07 이상이 5프레임)
if nargin < 1, tRange = []; end
compare = nargin > 1 && strcmpi(mode, 'compare');
near = compare || (nargin > 1 && strcmpi(mode, 'near'));
HERE = fileparts(mfilename('fullpath'));
DATA = fullfile(fileparts(fileparts(mfilename('fullpath'))), 'out');
assert(isfile(fullfile(DATA, 'node_cache.mat')), 'run_pipeline_ver02_6 을 먼저 실행해야 함: %s', DATA);
OUT = fullfile(HERE, '결과'); if ~isfolder(OUT), mkdir(OUT); end

Q = load(fullfile(DATA, 'node_cache.mat'), 'R', 'lines');
cur = Q;                                                       % 현재 적용본
x0 = 0; suffix = ''; note = '';
if near
    Q = load(fullfile(OUT, '앞3p5_node_cache.mat'), 'R', 'lines');
    x0 = 3.5; suffix = '_3p5'; note = ' [3.5 m 판]';
end
R = Q.R; L = Q.lines{1}; Rr = Q.lines{2}; P = Q.lines{3};      % 후처리 좌 · 우 · 경로 (N x 4)
at = @(c) c(:, 1) + x0 * c(:, 2) + x0 ^ 2 * c(:, 3) + x0 ^ 3 * c(:, 4);      % x0 m 앞의 위치
rawL = at(T_(DATA, 'tl')); rawR = at(T_(DATA, 'tr'));
T = readtable(fullfile(DATA, 'inputs.csv'), 'Encoding', 'UTF-8');
assert(isequal(T.frame, R.frame), '입력과 결과의 프레임이 다름');
N = height(R); FPS = 5; t = (R.frame - R.frame(1)) / FPS;

% ---- 구간 나누기: 1 직선 · 2 곡선 · 3 차선 없음
NAME = ["직선" "곡선" "차선 없음"]; COL = [0.55 0.75 1.00; 1.00 0.70 0.35; 0.65 0.65 0.65];
noSee = R.srcL ~= 1 & R.srcR ~= 1;
seg = 1 + (R.road_mode == 1);
[a, b] = runs_(noSee);
for k = 1:numel(a), if b(k) - a(k) + 1 >= FPS, seg(a(k):b(k)) = 3; end, end

[a, b] = runs_([true; diff(seg) ~= 0], seg);
list = table((1:numel(a))', NAME(seg(a))', t(a), t(b), (b - a + 1) / FPS, R.frame(a), R.frame(b), ...
    'VariableNames', {'번호', '구간', '시작_초', '끝_초', '길이_초', '시작_프레임', '끝_프레임'});
writetable(list, fullfile(OUT, ['구간목록' suffix '.csv']), 'Encoding', 'UTF-8');

% ---- 구간별 요약
rows = cell(3, 11);
for s = 1:3
    m = seg == s;
    jr = [jump_(rawL, R.srcL == 1 & m); jump_(rawR, R.srcR == 1 & m)];          % 실측 프레임끼리의 위치 변화
    jp = [jump_(at(L), R.srcL == 1 & m); jump_(at(Rr), R.srcR == 1 & m)];
    rows(s, :) = {NAME(s), sum(m) / FPS, pct_(R.state(m) == 1), pct_(R.state(m) == 2), pct_(R.state(m) == 3), ...
        pct_(R.srcL(m) == 1), pct_(R.srcR(m) == 1), mean(R.W(m), 'omitnan'), prct_(jr, 95), prct_(jp, 95), pct_(R.path_state(m) == 1)};
end
S = cell2table(rows, 'VariableNames', {'구간', '시간_초', 'Good_퍼센트', 'Normal_퍼센트', 'Bad_퍼센트', ...
    '왼쪽_실측_퍼센트', '오른쪽_실측_퍼센트', '평균_폭_m', 'T7_C0변화95_m', '후처리_C0변화95_m', '정상경로_퍼센트'});
writetable(S, fullfile(OUT, ['구간별_요약' suffix '.csv']), 'Encoding', 'UTF-8');
disp(S);
if near, disp('3.5 m 판: C0변화 두 열은 3.5 m 앞 위치의 변화'); end

if isempty(tRange), tRange = [t(1) t(end)]; tag = '전체'; else, tag = sprintf('%d_%d초', round(tRange)); end

% ---- 그림 1: 구간 · 상태 · 신뢰도 · 검출 · 폭
f1 = figure('Name', ['구간과 신뢰도' note], 'Color', 'w', 'Position', [60 60 1500 900]);
tl = tiledlayout(f1, 5, 1, 'TileSpacing', 'compact', 'Padding', 'compact');
title(tl, '직선 · 곡선 · 차선 없는 구간과 신뢰도 (파랑 직선 · 주황 곡선 · 회색 차선 없음)' + string(note));
ax = gobjects(1, 5);
ax(1) = nexttile(tl); band_(ax(1), t, seg, COL, [0 1], 1); yticks(ax(1), []); ylabel(ax(1), '구간');
ax(2) = nexttile(tl); band_(ax(2), t, seg, COL, [0.5 3.5]); stairs(ax(2), t, R.state, 'k');
yticks(ax(2), 1:3); yticklabels(ax(2), {'Good', 'Normal', 'Bad'}); set(ax(2), 'YDir', 'reverse'); ylabel(ax(2), '상태');
ax(3) = nexttile(tl); band_(ax(3), t, seg, COL, [0 105]); plot(ax(3), t, R.score_raw, 'Color', [0.8 0.3 0.3]); plot(ax(3), t, R.confidence, 'k', 'LineWidth', 1);
ylabel(ax(3), '점수'); legend(ax(3), findobj(ax(3), 'Type', 'line'), {'신뢰도', '프레임 점수'}, 'Location', 'southeast');
ax(4) = nexttile(tl); band_(ax(4), t, seg, COL, [-0.3 2.3]);
stairs(ax(4), t, R.srcL, 'b'); stairs(ax(4), t, R.srcR + 0.08, 'Color', [0.9 0.45 0]);
yticks(ax(4), 0:2); yticklabels(ax(4), {'없음/가상', '실측', '추정'}); ylabel(ax(4), 'T7 출처'); legend(ax(4), findobj(ax(4), 'Type', 'stair'), {'오른쪽', '왼쪽'}, 'Location', 'southeast');
ax(5) = nexttile(tl); band_(ax(5), t, seg, COL, [2.5 5.5]); plot(ax(5), t, R.W, 'k'); yline(ax(5), [3.3 4.3], ':'); ylabel(ax(5), '차로 폭 (m)'); xlabel(ax(5), '시간 (초)');
linkaxes(ax, 'x'); xlim(ax(1), tRange);

% ---- 그림 2: 라인 추정 (T7 원래 값 vs 후처리)
f2 = figure('Name', ['라인 추정' note], 'Color', 'w', 'Position', [90 90 1500 900]);
rows2 = 4 + compare;
tl = tiledlayout(f2, rows2, 1, 'TileSpacing', 'compact', 'Padding', 'compact');
if near
    title(tl, '라인 추정 [3.5 m 판, 위치는 3.5 m 앞]: 회색 점 = T7 원래 값, 색 선 = 후처리'); where = '3.5 m 앞';
else
    title(tl, '라인 추정: 회색 점 = T7 원래 값, 색 선 = 후처리'); where = 'C0';
end
ax2 = gobjects(1, rows2);
ax2(1) = nexttile(tl); pair_(ax2(1), t, seg, COL, rawL, at(L), 'b', [-1 4], ['왼쪽 ' where ' (m)']);
if compare, plot(ax2(1), t, at(cur.lines{1}), 'm:'); end
ax2(2) = nexttile(tl); pair_(ax2(2), t, seg, COL, rawR, at(Rr), [0.9 0.45 0], [-4 1], ['오른쪽 ' where ' (m)']);
if compare, plot(ax2(2), t, at(cur.lines{2}), 'm:'); end
ax2(3) = nexttile(tl); band_(ax2(3), t, seg, COL, [-2 2]); plot(ax2(3), t, at(P), 'Color', [0 0.6 0.2]); yline(ax2(3), 0, ':'); ylabel(ax2(3), ['경로 ' where ' (m)']);
if compare, plot(ax2(3), t, at(cur.lines{3}), 'm:'); end
ax2(4) = nexttile(tl); band_(ax2(4), t, seg, COL, [-0.35 0.35]);
c1 = T.tl1; c1(R.srcL ~= 1) = NaN; c2 = T.tr1; c2(R.srcR ~= 1) = NaN;
plot(ax2(4), t, c1, 'b.', 'MarkerSize', 3); plot(ax2(4), t, c2, '.', 'Color', [0.9 0.45 0], 'MarkerSize', 3);
plot(ax2(4), t, P(:, 2), 'Color', [0 0.6 0.2]); yline(ax2(4), [-0.07 0.07], 'r--'); ylabel(ax2(4), 'C1 (방향)');
if compare
    ax2(5) = nexttile(tl); band_(ax2(5), t, seg, COL, [-3 3]); plot(ax2(5), t, P(:, 1), 'Color', [0 0.6 0.2]); plot(ax2(5), t, cur.lines{3}(:, 1), 'm:');
    ylabel(ax2(5), '경로 X=0 (m)');
end
xlabel(ax2(end), '시간 (초)');
linkaxes(ax2, 'x'); xlim(ax2(1), tRange);

extra = ''; if compare, extra = '_비교'; end
exportgraphics(f1, fullfile(OUT, ['구간과_신뢰도_' tag suffix extra '.png']), 'Resolution', 110);
exportgraphics(f2, fullfile(OUT, ['라인추정_' tag suffix extra '.png']), 'Resolution', 110);
fprintf('구간 %d개. 저장: %s\n', height(list), OUT);
if nargout == 0, clear S; end
end

function c = T_(DATA, name)
T = readtable(fullfile(DATA, 'inputs.csv'), 'Encoding', 'UTF-8');
c = T{:, cellstr(string(name) + (0:3))};
end

function [a, b] = runs_(mask, val)
% mask 만: true 가 이어지는 구간의 시작·끝.  val 도 주면: mask 가 true 인 곳이 새 구간의 시작
n = numel(mask);
if nargin < 2
    d = diff([false; mask(:); false]); a = find(d == 1); b = find(d == -1) - 1;
else
    a = find(mask); b = [a(2:end) - 1; n];
end
end

function band_(ax, t, seg, col, yl, alpha)
if nargin < 6, alpha = 0.28; end
% 배경에 구간 색
hold(ax, 'on');
[a, b] = runs_([true; diff(seg) ~= 0], seg);
for s = 1:3
    k = find(seg(a) == s);
    if isempty(k), continue; end
    x = [t(a(k)) t(b(k)) + 0.2 t(b(k)) + 0.2 t(a(k))]';
    y = repmat([yl(1); yl(1); yl(2); yl(2)], 1, numel(k));
    patch(ax, x, y, col(s, :), 'EdgeColor', 'none', 'FaceAlpha', alpha, 'HandleVisibility', 'off');
end
ylim(ax, yl); box(ax, 'on');
end

function pair_(ax, t, seg, col, raw, post, c, yl, name)
band_(ax, t, seg, col, yl);
plot(ax, t, raw, '.', 'Color', [0.45 0.45 0.45], 'MarkerSize', 4);
plot(ax, t, post, 'Color', c);
ylabel(ax, name);
end

function j = jump_(x, ok)
% 연속한 두 프레임이 모두 ok 일 때의 |변화|
k = ok(1:end-1) & ok(2:end);
d = abs(diff(x)); j = d(k); j = j(isfinite(j));
end

function p = pct_(m), p = round(100 * mean(m), 1); end

function v = prct_(x, q)
v = NaN;
if ~isempty(x), x = sort(x); v = round(x(max(1, ceil(q / 100 * numel(x)))), 3); end
end
