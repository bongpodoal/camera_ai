function lane_L1R1_c0c1_plot(csvPath, frameRange, prevCsv)
% LANE_L1R1_C0C1_PLOT  스테이트머신 출력 L1·R1 의 C0(횡 위치)·C1(기울기)을 시간축으로 비교하는 figure.
%   입력: 시뮬레이터(lane_sim_v5.py)가 저장한 프레임별 CSV  out/v5_*_frames.csv
%         (headless 실행 또는 화면에서 E 키로 저장. 개루프면 스테이트머신 출력 그대로 = 녹화 차 기준)
%   차량 좌표: X 전방, Y 왼쪽 +, m.  차선 Y = C0 + C1 X + C2 X^2 + C3 X^3
%
% 사용:
%   lane_L1R1_c0c1_plot                                  % out/ 에서 가장 최근 *_frames.csv, 전체 프레임
%   lane_L1R1_c0c1_plot([], [2800 2900])                 % 프레임 범위만
%   lane_L1R1_c0c1_plot('out/v5_2502-7000_seed1_frames.csv', [5300 5400])
%   lane_L1R1_c0c1_plot('out/..._c0thr0.2_frames.csv', [], 'out/..._c0thr0.3_frames.csv')   % 빨간 선 = 직전 설정(0.3) 결과
%
% 그릴 때마다 바탕화면에 PNG 저장 (바탕화면의 이전 L1R1_C0C1_*.png 는 'New Folder 1' 로 옮김): ~/Desktop/L1R1_C0C1_<첫 프레임>-<끝 프레임>_<날짜_시각>.png
% 빨간 선 = 직전 결과: prevCsv 를 주면 그 CSV 의 L1·R1 (예: 기준 0.3 → 0.2 로 바꿨을 때 0.3 결과), 안 주면 후보정 전 원래 출력.
%           prevCsv 를 줄 때는 후보정 전 원래 출력을 회색 가는 선으로 함께 그림. 모두 지금 선 아래에 깔려서 갈라진 곳만 보임.
% 그림: 위 = C0 (L1 파랑 · R1 주황) + 오른쪽 축 차로 폭 W, 가운데 = C1 (점선 = 직선/곡선 기준 ±0.07),
%       아래 띠 = 출력 status(Good 초록·Normal 노랑·Bad 빨강) · 직선/곡선 판정(lane_road_mode_step, 실시간) · 11-11 구간 분류(비교용, 있으면)
%       점 모양: ● 측정(src 1) · ○ 예측(src 2) · × 그 외/가상(src 0).  세 축은 x 가 함께 움직임 (확대·이동).
%       가로축 = 시간 s (프레임 2502 = 0 s, 5 fps). 데이터 팁에 프레임 번호 표시.

    here = fileparts(mfilename('fullpath'));
    if nargin < 1 || isempty(csvPath)
        d = dir(fullfile(here, 'out', '*_frames.csv'));
        if isempty(d), error('out/ 에 *_frames.csv 가 없음 → python3 lane_sim_v5.py --headless 로 먼저 만드세요'); end
        [~, i] = max([d.datenum]); csvPath = fullfile(d(i).folder, d(i).name);
    elseif ~isfile(csvPath) && isfile(fullfile(here, csvPath))
        csvPath = fullfile(here, csvPath);
    end
    T = readtable(csvPath, 'TextType', 'string');
    if nargin >= 2 && ~isempty(frameRange)
        T = T(T.frame >= frameRange(1) & T.frame <= frameRange(end), :);
        if isempty(T), error('범위 %d~%d 에 프레임이 없음', frameRange(1), frameRange(end)); end
    end
    % 직선/곡선 판정: 전체 프레임 순서대로 lane_road_mode_step 을 돌린 뒤 범위만 자름 (시뮬레이터 CSV 의 road_mode 와 대조)
    A = readtable(csvPath, 'TextType', 'string'); st = []; mAll = zeros(height(A), 1);
    hasRaw = ismember('L1raw_c0', A.Properties.VariableNames);                 % 직선 C0 안정화(시험) 열이 있는 CSV
    if hasRaw, c1L = A.L1raw_c1; c1R = A.R1raw_c1; else, c1L = A.L1_c1; c1R = A.R1_c1; end   % 판정은 안정화 전 원래 출력으로
    for k = 1:height(A), [mAll(k), st] = lane_road_mode_step(st, A.srcL(k), A.srcR(k), c1L(k), c1R(k)); end
    if ismember('road_mode', A.Properties.VariableNames)
        nd = nnz(mAll ~= A.road_mode);
        if nd, warning('lane_road_mode_step 결과가 시뮬레이터 road_mode 와 %d 프레임 다름', nd); else, fprintf('직선/곡선 판정: MATLAB = 시뮬레이터 (%d 프레임 일치)\n', height(A)); end
    end
    thr = NaN; if ismember('c0_thr', A.Properties.VariableNames), thr = A.c0_thr(1); end
    if hasRaw && A.c0hold_on(1) == 1 && isfinite(thr) && ismember('updL', A.Properties.VariableNames)                         % 직선 C0 안정화: MATLAB 함수로 다시 계산해 시뮬레이터와 대조
        sL = []; sR = []; nd = 0;
        for k = 1:height(A)
            [oL, sL, hL, uL] = lane_c0_hold_step(sL, [A.L1raw_c0(k) A.L1raw_c1(k) A.L1raw_c2(k) A.L1raw_c3(k)], mAll(k), thr);
            [oR, sR, hR, uR] = lane_c0_hold_step(sR, [A.R1raw_c0(k) A.R1raw_c1(k) A.R1raw_c2(k) A.R1raw_c3(k)], mAll(k), thr);
            nd = nd + (hL ~= A.holdL(k)) + (hR ~= A.holdR(k)) + (uL ~= A.updL(k)) + (uR ~= A.updR(k)) + any(abs(oL - [A.L1_c0(k) A.L1_c1(k) A.L1_c2(k) A.L1_c3(k)]) > 1e-6) + any(abs(oR - [A.R1_c0(k) A.R1_c1(k) A.R1_c2(k) A.R1_c3(k)]) > 1e-6);
        end
        if nd, warning('lane_c0_hold_step 결과가 시뮬레이터와 %d 곳 다름', nd); else, fprintf('직선 C0 안정화 (기준 %g m): MATLAB = 시뮬레이터 (유지 L1 %d · R1 %d 프레임, 갱신 L1 %d · R1 %d 번)\n', thr, nnz(A.holdL), nnz(A.holdR), nnz(A.updL), nnz(A.updR)); end
    end
    [~, ia] = ismember(T.frame, A.frame); mode = mAll(ia);
    hasPrev = nargin >= 3 && ~isempty(prevCsv); prevLab = '후보정 전 (빨강)';
    if hasPrev                                                                % 빨간 선 = 직전 결과 CSV
        if ~isfile(prevCsv) && isfile(fullfile(here, prevCsv)), prevCsv = fullfile(here, prevCsv); end
        P = readtable(prevCsv, 'TextType', 'string'); [okp, ip] = ismember(T.frame, P.frame);
        pv = @(c) subsasgn(nan(height(T), 1), struct('type', '()', 'subs', {{okp}}), P.(c)(ip(okp)));
        T.prevL0 = pv('L1_c0'); T.prevR0 = pv('R1_c0'); T.prevL1 = pv('L1_c1'); T.prevR1 = pv('R1_c1');
        pthr = NaN; if ismember('c0_thr', P.Properties.VariableNames), pthr = P.c0_thr(1); end
        [~, pn] = fileparts(prevCsv); prevLab = sprintf('직전 (빨강): %s', strrep(pn, '_frames', ''));
    elseif hasRaw
        T.prevL0 = T.L1raw_c0; T.prevR0 = T.R1raw_c0; T.prevL1 = T.L1raw_c1; T.prevR1 = T.R1raw_c1;
    end
    if ~hasRaw, T.holdL = zeros(height(T), 1); T.holdR = T.holdL; T.c0hold_on = T.holdL; end
    if ~ismember('updL', T.Properties.VariableNames), T.updL = zeros(height(T), 1); T.updR = T.updL; end
    segF = fullfile(here, '..', 'ayolom_result', '구간분류', 'frame_labels.csv'); seg = nan(height(T), 1);
    if isfile(segF)
        S = readtable(segF, 'TextType', 'string'); [ok, is] = ismember(T.frame, S.frame);
        seg(ok) = double(S.type(is(ok)) == "곡선"); seg(ok & S.type(max(is, 1)) == "안보임") = -1;
    end
    t = (T.frame - 2502) * 0.2;
    cL = [0.27 0.55 1.00]; cR = [1.00 0.59 0.16];

    [~, nm] = fileparts(csvPath);
    f = figure('Name', sprintf('L1·R1 C0·C1 — %s (%d~%d)', nm, T.frame(1), T.frame(end)), 'Color', 'w', 'Position', [80 80 1400 820]);
    tl = tiledlayout(f, 6, 1, 'TileSpacing', 'compact', 'Padding', 'compact');
    onoff = {'끔', '켬'};
    title(tl, sprintf('스테이트머신 출력 L1·R1  C0·C1  (%s · %s · 직선 C0 안정화 %s · 프레임 %d~%d)', nm, T.loop(1), [onoff{T.c0hold_on(1) + 1} sprintf(' %g m', thr)], T.frame(1), T.frame(end)), 'Interpreter', 'none');

    ax1 = nexttile(tl, [2 1]); hold(ax1, 'on'); grid(ax1, 'on');
    red = [0.85 0.10 0.10];                                                   % 빨간 선 = 직전 후보정(직선 C0 안정화) 전 차선 (스테이트머신 원래 출력)
    if hasPrev && hasRaw                                                      % 후보정 전 원래 출력 (회색 가는 선)
        pgr = plot(ax1, t, T.L1raw_c0, '-', 'Color', [0.55 0.55 0.55], 'LineWidth', 0.7);
        plot(ax1, t, T.R1raw_c0, '-', 'Color', [0.55 0.55 0.55], 'LineWidth', 0.7, 'HandleVisibility', 'off');
    end
    if hasPrev || hasRaw
        prw = plot(ax1, t, T.prevL0, '-', 'Color', red, 'LineWidth', 1.0);
        plot(ax1, t, T.prevR0, '-', 'Color', red, 'LineWidth', 1.0, 'HandleVisibility', 'off');
    end
    pl = series_(ax1, t, T.L1_c0, T.srcL, cL, 'L1', T.frame);
    pr = series_(ax1, t, T.R1_c0, T.srcR, cR, 'R1', T.frame);
    yline(ax1, 0, ':', 'Color', [0.4 0.4 0.4]);
    ylabel(ax1, 'C0  횡 위치 [m]  (왼쪽 +)');
    yyaxis(ax1, 'right'); plot(ax1, t, T.W, '-', 'Color', [0.6 0.6 0.6 0.5], 'LineWidth', 0.8); ylabel(ax1, '차로 폭 W [m]'); ax1.YAxis(2).Color = [0.5 0.5 0.5];
    yyaxis(ax1, 'left');
    if hasPrev && hasRaw                                                      % (12-02 사용자: 차선 갱신 표시 ▲·띠는 뺌)
        legend(ax1, [pl pr prw pgr], {'L1 C0', 'R1 C0', prevLab, '후보정 전 (회색)'}, 'Location', 'northeast');
    elseif hasRaw
        legend(ax1, [pl pr prw], {'L1 C0', 'R1 C0', prevLab}, 'Location', 'northeast');
    else
        legend(ax1, [pl pr], {'L1 C0', 'R1 C0'}, 'Location', 'northeast');
    end

    ax2 = nexttile(tl, [2 1]); hold(ax2, 'on'); grid(ax2, 'on');
    if hasPrev && hasRaw
        plot(ax2, t, T.L1raw_c1, '-', 'Color', [0.55 0.55 0.55], 'LineWidth', 0.7, 'HandleVisibility', 'off');
        plot(ax2, t, T.R1raw_c1, '-', 'Color', [0.55 0.55 0.55], 'LineWidth', 0.7, 'HandleVisibility', 'off');
    end
    if hasPrev || hasRaw
        plot(ax2, t, T.prevL1, '-', 'Color', red, 'LineWidth', 1.0, 'HandleVisibility', 'off');
        plot(ax2, t, T.prevR1, '-', 'Color', red, 'LineWidth', 1.0, 'HandleVisibility', 'off');
    end
    series_(ax2, t, T.L1_c1, T.srcL, cL, 'L1', T.frame);
    series_(ax2, t, T.R1_c1, T.srcR, cR, 'R1', T.frame);
    yline(ax2, 0, ':', 'Color', [0.4 0.4 0.4]); yline(ax2, [-0.07 0.07], '--', 'Color', [0.55 0.55 0.55]);
    ylabel(ax2, 'C1  기울기 [-]');

    ax3 = nexttile(tl, [2 1]); hold(ax3, 'on');
    sband_(ax3, t, T.status, 2.5);                                            % 실제 출력 status (Good 초록 · Normal 노랑 · Bad 빨강)
    mband_(ax3, t, mode, 1.5); mband_(ax3, t, seg, 0.5);
    set(ax3, 'YTick', 0.5:1:2.5, 'YTickLabel', {'11-11 구간', '직선/곡선', '출력 status'}, 'YLim', [0 3]); box(ax3, 'on');
    xlabel(ax3, '시간 [s]  (프레임 2502 = 0 s, 5 fps)');
    text(ax3, 0.01, 1.08, '출력 status: 초록 Good · 노랑 Normal · 빨강 Bad    (선 위 점: ● 측정 · ○ 예측 · × 그 외)    직선/곡선: 파랑 직선 · 주황 곡선 · 회색 안보임(11-11)', 'Units', 'normalized', 'FontSize', 9);
    linkaxes([ax1 ax2 ax3], 'x'); xlim(ax1, [t(1) t(end)]);
    % 바탕화면에 이미지 저장 (2026-12-02 사용자 요청). 바탕화면에 있던 이전 이미지(L1R1_C0C1_*.png)는 먼저 'New Folder 1' 로 옮김
    dsk = fullfile(getenv('HOME'), 'Desktop'); old = dir(fullfile(dsk, 'L1R1_C0C1_*.png'));
    if ~isempty(old)
        arc = fullfile(dsk, 'New Folder 1'); if ~isfolder(arc), mkdir(arc); end
        for i = 1:numel(old), movefile(fullfile(dsk, old(i).name), fullfile(arc, old(i).name)); end
        fprintf('이전 이미지 %d개 → %s\n', numel(old), arc);
    end
    png = fullfile(getenv('HOME'), 'Desktop', sprintf('L1R1_C0C1_%d-%d_C0기준%g_%s.png', T.frame(1), T.frame(end), thr, datestr(now, 'yyyymmdd_HHMMSS')));
    exportgraphics(f, png, 'Resolution', 150); fprintf('저장: %s\n', png);
end

function h = series_(ax, t, v, src, col, nm, fr)
    h = plot(ax, t, v, '-', 'Color', col, 'LineWidth', 1.1, 'DisplayName', nm);
    h.DataTipTemplate.DataTipRows(1).Label = 't [s]';
    h.DataTipTemplate.DataTipRows(end + 1) = dataTipTextRow('frame', fr);
    h.DataTipTemplate.DataTipRows(end + 1) = dataTipTextRow('src', src);
    m = src == 1; plot(ax, t(m), v(m), '.', 'Color', col, 'MarkerSize', 9, 'HandleVisibility', 'off');
    m = src == 2; plot(ax, t(m), v(m), 'o', 'Color', col, 'MarkerSize', 3, 'HandleVisibility', 'off');
    m = src == 0 & isfinite(v); plot(ax, t(m), v(m), 'x', 'Color', col * 0.6, 'MarkerSize', 4, 'HandleVisibility', 'off');
end

function band_(ax, t, src, y0)
    cols = [0.85 0.30 0.25; 0.25 0.70 0.35; 0.95 0.75 0.20];   % src 0 · 1 · 2
    dt = 0.2;
    for s = 0:2
        m = src == s;
        if any(m)
            x = [t(m)' ; t(m)' + dt; t(m)' + dt; t(m)'];
            y = repmat([y0 - 0.4; y0 - 0.4; y0 + 0.4; y0 + 0.4], 1, nnz(m));
            patch(ax, x, y, cols(s + 1, :), 'EdgeColor', 'none');
        end
    end
end

function mband_(ax, t, m, y0)
    cols = [0.55 0.55 0.55; 0.27 0.55 1.00; 1.00 0.59 0.16];   % -1 안보임 · 0 직선 · 1 곡선
    for v = -1:1
        k = m == v;
        if any(k)
            x = [t(k)' ; t(k)' + 0.2; t(k)' + 0.2; t(k)'];
            patch(ax, x, repmat([y0 - 0.4; y0 - 0.4; y0 + 0.4; y0 + 0.4], 1, nnz(k)), cols(v + 2, :), 'EdgeColor', 'none');
        end
    end
end

function hold_(ax, t, h, y0, col)
    k = h == 1;
    if any(k)
        x = [t(k)' ; t(k)' + 0.2; t(k)' + 0.2; t(k)'];
        patch(ax, x, repmat([y0 - 0.18; y0 - 0.18; y0 + 0.18; y0 + 0.18], 1, nnz(k)), col, 'EdgeColor', 'none');
    end
end


function sband_(ax, t, st, y0)
    names = ["Good", "Normal", "Bad"]; cols = [0.25 0.70 0.35; 0.95 0.75 0.20; 0.85 0.25 0.22];
    for i = 1:3
        k = st == names(i);
        if any(k)
            x = [t(k)' ; t(k)' + 0.2; t(k)' + 0.2; t(k)'];
            patch(ax, x, repmat([y0 - 0.4; y0 - 0.4; y0 + 0.4; y0 + 0.4], 1, nnz(k)), cols(i, :), 'EdgeColor', 'none');
        end
    end
end
