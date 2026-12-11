function view_by_road()
%VIEW_BY_ROAD  직선 · 곡선 · 차선 없음 구간의 프레임만 각각 이어 붙여 좌우 C0 · C1 을 그림 (T7 회색, 후처리 색, 3.5 m 판)
%   구간 정의는 view_segments 와 같음: 직선/곡선 = 노드의 road_mode, 차선 없음 = 좌우 모두 실측(출처 1)이 아닌 상태가 1초(5프레임) 이상
%   가로축은 이어 붙인 순서이고 눈금 숫자는 실제 프레임 번호. 그래프를 클릭하면 그 프레임의 영상 화면(view_t7_frame)이 열림
HERE = fileparts(mfilename('fullpath')); H = fileparts(HERE);
T = sortrows(readtable(fullfile(H, 'out', 'inputs.csv'), 'Encoding', 'UTF-8'), 'frame'); fr = T.frame; N = height(T);
src = [T.srcL, T.srcR]; raw = {T{:, {'tl0','tl1','tl2','tl3'}}, T{:, {'tr0','tr1','tr2','tr3'}}};
S = load(fullfile(HERE, '결과', '모델3개_출력_cache_T7_fcd1223.mat'), 'R'); R = S.R{2}; post = R(1:2);
seg = 1 + (R{15} == 1);
d = diff([false; src(:, 1) ~= 1 & src(:, 2) ~= 1; false]); a = find(d == 1); b = find(d == -1) - 1;
for k = 1:numel(a), if b(k) - a(k) + 1 >= 5, seg(a(k):b(k)) = 3; end, end

NAME = ["직선" "곡선" "차선 없음"]; side = ["왼쪽" "오른쪽"]; col = [0 0.447 0.741; 0.85 0.325 0.098];
viewer = [];
for t = 1:3
    id = find(seg == t); cut = find(diff(id) > 1);                  % 이어 붙인 곳에서는 선을 끊음
    name = sprintf('구간 모음 - %s', NAME(t)); delete(findall(0, 'Type', 'figure', 'Name', name));
    f = figure('Name', name, 'NumberTitle', 'off', 'Color', 'w', 'Position', [60 + 40 * (t - 1), 90 - 30 * (t - 1), 1400, 720]);
    tl = tiledlayout(f, 2, 2, 'TileSpacing', 'compact', 'Padding', 'compact');
    title(tl, sprintf('%s 구간 %d프레임 (%.0f초, 구간 %d곳)  ·  회색 T7 · 색 후처리  ·  그래프를 클릭하면 영상', ...
        NAME(t), numel(id), numel(id) / 5, numel(cut) + 1));
    x = (1:numel(id)).';
    gx = x; for q = numel(cut):-1:1, gx = [gx(gx <= cut(q)); cut(q) + 0.5; gx(gx > cut(q))]; end
    brk = mod(gx, 1) ~= 0; at = max(1, floor(gx));
    ax = gobjects(2, 2);
    for k = 1:2
        for s = 1:2
            ax(k, s) = nexttile(tl); hold(ax(k, s), 'on'); grid(ax(k, s), 'on');
            va = raw{s}(id(at), k); vb = post{s}(id(at), k); va(brk) = NaN; vb(brk) = NaN;
            plot(ax(k, s), gx, va, '-', 'Color', [0.6 0.6 0.6], 'LineWidth', 1.7, 'HitTest', 'off');
            plot(ax(k, s), gx, vb, '-', 'Color', col(s, :), 'LineWidth', 0.9, 'HitTest', 'off');
            m = id(src(id, s) == 1 & isfinite(raw{s}(id, k)) & isfinite(post{s}(id, k)));
            blank = nnz(~isfinite(post{s}(id, k)));
            if isempty(m)
                info = sprintf('T7 실측 없음 · 후처리 값 없는 프레임 %d', blank);
            else
                e = mean(abs(post{s}(m, k) - raw{s}(m, k)));
                if k == 1, info = sprintf('실측 프레임 평균 차이 %.2f cm', 100 * e); else, info = sprintf('실측 프레임 평균 차이 %.4f m/m', e); end
            end
            title(ax(k, s), sprintf('%s C%d %s  ·  %s', side(s), k - 1, pick_(["[m]" "[m/m]"], k), info));
            v = [va; vb]; v = v(isfinite(v));
            if ~isempty(v), q = prctile(v, [0.5 99.5]); pad = 0.15 * (q(2) - q(1)) + 0.02; ylim(ax(k, s), [q(1) - pad, q(2) + pad]); end
            ax(k, s).ButtonDownFcn = @(h, ~) jump_(h, fr(id));
        end
    end
    xlabel(ax(2, 1), '프레임 번호'); xlabel(ax(2, 2), '프레임 번호');
    linkaxes(ax(:), 'x'); xlim(ax(1, 1), [1 numel(id)]);
    for q = 1:4
        ticks_(ax(q), fr(id));
        addlistener(ax(q), 'XLim', 'PostSet', @(~, e) ticks_(e.AffectedObject, fr(id)));
    end
    fprintf('SEG %s: %d프레임, %d곳\n', NAME(t), numel(id), numel(cut) + 1);
end

    function jump_(h, frames)
        p = h.CurrentPoint; i = min(max(round(p(1, 1)), 1), numel(frames));
        if isempty(viewer) || ~isvalid(viewer.figure), viewer = view_t7_frame(frames(i));
        else, figure(viewer.figure); viewer.goto(frames(i)); end
    end
end

function ticks_(ax, frames)
% 가로 눈금: 이어 붙인 순서 위치에 실제 프레임 번호를 적음
xl = ax.XLim; p = unique(round(linspace(max(1, xl(1)), min(numel(frames), xl(2)), 7)));
if numel(p) > 1, set(ax, 'XTick', p, 'XTickLabel', compose('%d', frames(p))); end
end

function s = pick_(a, i), s = a(i); end
