function view_t7_c0c1(range)
%VIEW_T7_C0C1  T7 좌우 선과 후처리 좌우 선의 C0 · C1 비교 (지금 모델, 3.5 m 판)
%   view_t7_c0c1                 전체 7,301프레임
%   view_t7_c0c1([1000 1100])    그 프레임 구간만
%   그래프 2개: C0 (위 왼쪽 · 아래 오른쪽), C1 (위 왼쪽 · 아래 오른쪽). 회색 = T7, 색 = 후처리. 가로축은 네 그래프가 함께 움직임
%   값은 차 위치(0 m) 기준 계수. 제목의 차이 · 흔들림은 T7 이 실측(출처 1)인 프레임만 계산
HERE = fileparts(mfilename('fullpath')); H = fileparts(HERE);
T = sortrows(readtable(fullfile(H, 'out', 'inputs.csv'), 'Encoding', 'UTF-8'), 'frame'); fr = T.frame;
src = [T.srcL, T.srcR]; raw = {T{:, {'tl0','tl1','tl2','tl3'}}, T{:, {'tr0','tr1','tr2','tr3'}}};
S = load(fullfile(HERE, '결과', '모델3개_출력_cache_T7_fcd1223.mat'), 'R'); post = S.R{2}(1:2);
if nargin < 1 || isempty(range), range = [fr(1) fr(end)]; end
in = fr >= range(1) & fr <= range(2);
side = ["왼쪽" "오른쪽"]; col = [0 0.447 0.741; 0.85 0.325 0.098];
unit = ["[m]" "[m/m]"]; what = ["위치 C0" "방향 C1"]; scale = [100 1]; su = ["cm" "m/m"]; fmt = ["%.2f" "%.4f"];
ax = gobjects(2, 2);
for k = 1:2
    name = sprintf('T7 와 후처리 - C%d', k - 1); delete(findall(0, 'Type', 'figure', 'Name', name));
    f = figure('Name', name, 'NumberTitle', 'off', 'Color', 'w', 'Position', [60 + 80 * (k - 1), 80 - 30 * (k - 1), 1200, 680]);
    tl = tiledlayout(f, 2, 1, 'TileSpacing', 'compact', 'Padding', 'compact');
    title(tl, sprintf('%s : T7 (회색) 와 후처리 (색)  ·  직선 과거 0.4 · 곡선 0.3', what(k)));
    for s = 1:2
        a = raw{s}(:, k); b = post{s}(:, k);
        m = in & src(:, s) == 1 & isfinite(a) & isfinite(b);
        d = scale(k) * mean(abs(a(m) - b(m)));
        two = m(1:end - 1) & m(2:end);
        ja = diff(a); jb = diff(b);
        ja = scale(k) * mean(abs(ja(two))); jb = scale(k) * mean(abs(jb(two)));
        fprintf('T7C %s %s: 평균 차이 %.4g %s · 프레임 간 변화 T7 %.4g → 후처리 %.4g %s (프레임 %d)\n', side(s), what(k), d, su(k), ja, jb, su(k), nnz(m));
        ax(k, s) = nexttile(tl); hold(ax(k, s), 'on'); grid(ax(k, s), 'on');
        h = [plot(ax(k, s), fr, a, '-', 'Color', [0.6 0.6 0.6], 'LineWidth', 1.6), plot(ax(k, s), fr, b, '-', 'Color', col(s, :), 'LineWidth', 0.9)];
        legend(ax(k, s), h, {'T7', '후처리'}, 'Location', 'northeast');
        title(ax(k, s), sprintf(['%s 선 %s  ·  평균 차이 ' char(fmt(k)) ' %s  ·  프레임 간 흔들림 T7 ' char(fmt(k)) ' → 후처리 ' char(fmt(k)) ' %s'], ...
            side(s), unit(k), d, su(k), ja, jb, su(k)));
        v = [a(in); b(in)]; v = v(isfinite(v));
        if ~isempty(v), q = prctile(v, [0.5 99.5]); pad = 0.15 * (q(2) - q(1)) + eps; ylim(ax(k, s), [q(1) - pad, q(2) + pad]); end
    end
    xlabel(ax(k, 2), '프레임  (돋보기로 확대하면 네 그래프가 함께 움직임)');
end
linkaxes(ax(:), 'x'); xlim(ax(1, 1), range);
end
