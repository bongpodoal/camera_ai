function compare_post_m_vs_ros2(ros2Dir, refDir, saveDir)
% COMPARE_POST_M_VS_ROS2  MIL 검증 5절 그림: 기준 m파일(post/lane_post_entry.m) vs ROS2 Humble 노드(lane_post_node) 출력을 절대값으로 겹쳐 그린다.
%   시뮬레이션을 돌리지 않고 기록된 CSV 만 읽는다 (ROS2 쪽 = run_post_test.sh 결과 post.csv, 기준 = make_ref_post 결과 ref_post.csv).
%   파랑 굵은 선 = 기준 m파일, 빨강 가는 선 = ROS2 노드.  확대 칸 = 차이가 가장 큰 지점, 눈금 라벨 "값 = 중심값 + 눈금 × 10^n".
%   그림 5장: (1) 왼쪽 차선 left c0~c3  (2) 오른쪽 차선 right  (3) 상태 신호(계단)  (4) 중앙선·경로 계수 확대  (5) 오차 분포(누적 비율)
%   마지막에 판정 한 줄(최대 차이·불일치 개수)을 출력한다.  saveDir 를 주면 PNG 로도 저장.
% 사용: compare_post_m_vs_ros2                                            (기본: 전 프레임 시험 out/post_full_20261126)
%       compare_post_m_vs_ros2('ros2_ws/out/post_ego_20261126', 'ros2_ws/ref_full_post_ego_20261126')
    here = fileparts(mfilename('fullpath')); W = fullfile(here, 'ros2_ws');
    if nargin < 1 || isempty(ros2Dir), ros2Dir = fullfile(W, 'out', 'post_full_20261126'); end
    if nargin < 2 || isempty(refDir), [~, nm] = fileparts(ros2Dir); refDir = fullfile(W, ['ref_full_' nm]); end
    if nargin < 3, saveDir = ''; end
    opts = detectImportOptions(fullfile(ros2Dir, 'post.csv')); hdr = opts.VariableNames;
    P = readmatrix(fullfile(ros2Dir, 'post.csv'), 'NumHeaderLines', 1); R = readmatrix(fullfile(refDir, 'ref_post.csv'), 'NumHeaderLines', 1);
    n = min(size(P, 1), size(R, 1)); P = P(1:n, :); R = R(1:n, :); c = @(k) find(strcmp(hdr, k), 1);
    I = readmatrix(fullfile(ros2Dir, 'inputs.csv'), 'NumHeaderLines', 1); fr = I(1:n, 2); t = (0:n - 1)' * 0.2;
    v = R(:, c('valid')) == 1; cB = [0.00 0.30 0.85]; cR = [0.90 0.10 0.10];
    figs = gobjects(0);
    % ---- (1)(2) 왼쪽·오른쪽 차선 계수: 위 = 전체, 아래 = 차이가 가장 큰 지점 확대
    for side = {'left', '왼쪽 차선'; 'right', '오른쪽 차선'}'
        f = newfig_(sprintf('계수 %s', side{1})); figs(end + 1) = f; %#ok<AGROW>
        for k = 0:3
            col = c(sprintf('%s%d', side{1}, k)); a = R(:, col); b = P(:, col);
            ax = subplot(2, 4, k + 1); full_(ax, t, a, b, cB, cR); title(ax, sprintf('%s c%d (전체)', side{2}, k)); if k == 0, legend(ax, {'기준 m파일', 'ROS2 노드'}, 'Location', 'best'); end
            ax = subplot(2, 4, 4 + k + 1); zoom_(ax, t, fr, a, b, v, cB, cR, sprintf('%s c%d', side{2}, k));
        end
        sgtitle(f, sprintf('%s 계수 [c0 c1 c2 c3]  —  파랑 굵은 선 = 기준 m파일(lane\\_post\\_entry), 빨강 가는 선 = ROS2 Humble 노드(lane\\_post\\_node)', side{2}));
    end
    % ---- (3) 상태 신호 (계단, 정수 눈금)
    f = newfig_('상태 신호'); figs(end + 1) = f;
    sig = {'valid', 'valid'; 'frame', 'frame'; 'status_l', '왼쪽 상태 (0 X·1 H·2 L·3 V\_H·4 V\_L)'; 'status_r', '오른쪽 상태'; ...
           'center_state', '중앙선 상태 (0 lost·1 both·2 L만·3 R만)'; 'path_state', '경로 상태 (0 없음·1 유효·2 유지·3 직진·4 H확정)'; 'path_cat', '경로 분류 (0·1 H/H·2 V\_H·3 V\_L·4 L·5 H확정)'; 'status', '종합 status (1 Good·2 Normal·3 Bad·0 valid 아님)'};
    for q = 1:size(sig, 1)
        ax = subplot(size(sig, 1), 1, q); hold(ax, 'on'); grid(ax, 'on'); box(ax, 'on');
        a = R(:, c(sig{q, 1})); b = P(:, c(sig{q, 1}));
        stairs(ax, t, a, '-', 'Color', cB, 'LineWidth', 2.4); stairs(ax, t, b, '-', 'Color', cR, 'LineWidth', 0.9);
        ylabel(ax, strrep(sig{q, 1}, '_', '\_')); title(ax, sprintf('%s   불일치 %d', sig{q, 2}, nnz(a ~= b & ~(isnan(a) & isnan(b)))), 'FontWeight', 'normal');
        if ~strcmp(sig{q, 1}, 'frame'), lo = min([a; b]); hi = max([a; b]); ylim(ax, [lo - 0.5, hi + 0.5]); yticks(ax, lo:hi); end
        xlim(ax, [t(1) t(end)]); if q < size(sig, 1), ax.XTickLabel = []; else, xlabel(ax, '시간 (초) = 입력 순서 × 0.2 s'); end
    end
    sgtitle(f, '상태 신호  —  파랑 굵은 = 기준 m파일, 빨강 가는 = ROS2 노드 (정수는 정확히 같아야 함)');
    % ---- (4) 중앙선·경로 계수: 차이가 가장 큰 지점 확대
    f = newfig_('중앙선·경로 확대'); figs(end + 1) = f;
    for k = 0:3
        for g = {'center', '중앙선', 0; 'path', '경로', 4}'
            col = c(sprintf('%s%d', g{1}, k)); ax = subplot(2, 4, g{3} + k + 1); zoom_(ax, t, fr, R(:, col), P(:, col), v, cB, cR, sprintf('%s c%d', g{2}, k));
        end
    end
    sgtitle(f, '중앙선·진행 경로 계수 — 차이가 가장 큰 지점 확대 (파랑 = 기준 m파일, 빨강 = ROS2 노드)');
    % ---- (5) 오차 분포: 전체 프레임·성분의 절대 오차 누적 비율 (로그 가로축, 0 은 1e-17 로 표시)
    f = newfig_('오차 분포'); figs(end + 1) = f; ax = axes(f); hold(ax, 'on'); grid(ax, 'on'); box(ax, 'on');
    grp = {'left', 'right', 'center', 'path', 'path_raw'}; cols = lines(numel(grp)); tot = [];
    for q = 1:numel(grp)
        ii = arrayfun(@(k) c(sprintf('%s%d', grp{q}, k)), 0:3); d = abs(P(v, ii) - R(v, ii)); d = d(isfinite(d)); tot = [tot; d]; %#ok<AGROW>
        e = sort(max(d, 1e-17)); plot(ax, e, (1:numel(e))' / numel(e), '-', 'Color', cols(q, :), 'LineWidth', 1.6, 'DisplayName', sprintf('%s (최대 %.1e)', strrep(grp{q}, '_', '\_'), max([d; 0])));
    end
    set(ax, 'XScale', 'log'); xlim(ax, [1e-18 1e-6]); ylim(ax, [0 1.02]); xlabel(ax, '절대 오차 |ROS2 - m파일|  (0 은 1e-17 위치에 표시)'); ylabel(ax, '누적 비율'); legend(ax, 'Location', 'southeast');
    title(ax, sprintf('오차 분포 — valid %d프레임 × 계수 성분 %d개, 오차가 0 인 비율 %.1f%%', nnz(v), numel(tot), 100 * mean(tot == 0)));
    % ---- 판정 한 줄
    ints = {'valid', 'frame', 'status_l', 'status_r', 'center_state', 'center_valid', 'path_state', 'path_valid', 'path_cat', 'slewed', 'c0lim', 'status'};
    nb = sum(cellfun(@(k) nnz(P(:, c(k)) ~= R(:, c(k)) & ~(isnan(P(:, c(k))) & isnan(R(:, c(k))))), ints));
    cont = [5:12 15:21 23 25:32 34 35]; a = P(v, cont); b = R(v, cont); nanm = nnz(isfinite(a) ~= isfinite(b)); dd = abs(a - b); dd = max([dd(isfinite(dd)); 0]);
    ok = nb == 0 && nanm == 0 && dd <= 1e-9; okS = '불일치 있음'; if ok, okS = '기준과 일치'; end
    fprintf('판정: %s  (프레임 %d, valid %d, 정수 신호 불일치 %d, 연속 값 최대 차이 %.3g, NaN 위치 불일치 %d)\n', okS, n, nnz(v), nb, dd, nanm);
    if ~isempty(saveDir)
        if ~isfolder(saveDir), mkdir(saveDir); end
        for q = 1:numel(figs), exportgraphics(figs(q), fullfile(saveDir, sprintf('%d_%s.png', q, figs(q).Name)), 'Resolution', 90); end
        fprintf('그림 저장: %s\n', saveDir);
    end
end

function f = newfig_(name)
    f = figure('Name', name, 'NumberTitle', 'off', 'Color', 'w', 'Position', [60 60 1500 820]);
    try, theme(f, 'light'); catch, end
end

function full_(ax, t, a, b, cB, cR)
    hold(ax, 'on'); grid(ax, 'on'); box(ax, 'on');
    plot(ax, t, a, '-', 'Color', cB, 'LineWidth', 2.4); plot(ax, t, b, '-', 'Color', cR, 'LineWidth', 0.9);
    xlim(ax, [t(1) t(end)]); xlabel(ax, '시간 (초)');
end

function zoom_(ax, t, fr, a, b, v, cB, cR, name)                       % 차이가 가장 큰 지점 ±3프레임, 값 축 = 중심값 + 눈금 × 10^n
    hold(ax, 'on'); grid(ax, 'on'); box(ax, 'on');
    d = abs(a - b); d(~v | ~isfinite(d)) = -1; [dm, i] = max(d);
    if dm < 0, title(ax, sprintf('%s 확대: 비교할 값 없음', name)); return, end
    w = max(1, i - 3):min(numel(t), i + 3); cv = a(i);
    ex = floor(log10(max(dm, 1e-16))); if dm == 0, ex = -15; end, s = 10 ^ ex;
    plot(ax, t(w), (a(w) - cv) / s, '-o', 'Color', cB, 'LineWidth', 2.4, 'MarkerSize', 6);
    plot(ax, t(w), (b(w) - cv) / s, '-s', 'Color', cR, 'LineWidth', 0.9, 'MarkerSize', 4, 'MarkerFaceColor', cR);
    ylim(ax, [-5 5]); xlim(ax, [t(w(1)) - 0.05, t(w(end)) + 0.05]); xline(ax, t(i), ':', 'Color', [0.4 0.4 0.4]);
    ylabel(ax, sprintf('값 = %.6g + 눈금 × 10^{%d}', cv, ex)); xlabel(ax, '시간 (초)');
    title(ax, sprintf('%s 확대 (프레임 %d, 차이 %.1e)', name, fr(i), dm), 'FontWeight', 'normal');
end
