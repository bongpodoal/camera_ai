function out = demo_lane_system_sl(frames)
% DEMO_LANE_SYSTEM_SL  표준영상 연속 프레임으로 lane_system_sl(3단계 통합 모델)을 실행하고 결과를 보여준다.
%   demo_lane_system_sl                 % 프레임 3600~3649 (50장, 약 1분)
%   demo_lane_system_sl(2700:2799)      % 구간 지정 (표준영상 100~7400, 연속이어야 state 가 이어짐)
%   그림 1 = 모델 (open_system) · 그림 2 = 고르게 뽑은 6프레임에 L1(파랑)·R1(주황) (가상선 점선) · 그림 3 = L1·R1 a0·a1 시간축
%   속도 1.0 m/s · 헤딩 0 은 임시값. 결과 out = Simulink.SimulationOutput (out.yout)
    if nargin < 1 || isempty(frames), frames = 3600:3649; end
    here = fileparts(mfilename('fullpath')); addpath(here, fullfile(here, 'std'), fullfile(here, '..', '1_m파일'));
    vdir = fullfile(here, '..', '..', '..', '표준영상');
    parts = {'표준데이터_20261204_0801_교내1바퀴_1of2_000100-003750_5fps.mp4', 100, 3750; '표준데이터_20261204_0801_교내1바퀴_2of2_003751-007400_5fps.mp4', 3751, 7400};
    f = frames(:); N = numel(f); RGB = zeros(384, 672, 3, N, 'uint8'); vr = cell(1, 2);
    fprintf('영상 읽는 중 (%d~%d, %d장)...\n', f(1), f(end), N);
    for k = 1:N
        ip = 1 + (f(k) >= 3751); if isempty(vr{ip}), vr{ip} = VideoReader(fullfile(vdir, parts{ip, 1})); end
        RGB(:, :, :, k) = read(vr{ip}, f(k) - parts{ip, 2} + 1);
    end
    m = 'lane_system_sl'; open_system(fullfile(here, [m '.slx'])); open_system([m '/LaneSystem']);
    t = (0:N - 1)' * 0.2; ds = Simulink.SimulationData.Dataset;
    ds = ds.addElement(timeseries(RGB, t), 'rgb'); ds = ds.addElement(timeseries(f, t), 'frameIn');
    ds = ds.addElement(timeseries(0.2 * ones(N, 1), t), 'dtIn'); ds = ds.addElement(timeseries(ones(N, 1), t), 'speed'); ds = ds.addElement(timeseries(zeros(N, 1), t), 'yaw');
    in = Simulink.SimulationInput(m); in = in.setExternalInput(ds);
    in = in.setModelParameter('StopTime', num2str(t(end)), 'SaveOutput', 'on', 'SaveFormat', 'Dataset', 'OutputSaveName', 'yout');
    fprintf('시뮬레이션 중 (프레임당 약 1초)...\n'); tic; out = sim(in); fprintf('완료 %.0f s\n', toc);
    y = out.yout; V = cell(1, 7); for i = 1:7, d = squeeze(y{i}.Values.Data); if size(d, 1) ~= N, d = d.'; end, V{i} = double(reshape(d, N, [])); end
    sL = V{3}; sR = V{4}; TL = V{5}; TR = V{6}; W = V{7};
    % ---- 그림 2: 프레임에 L1·R1 ----
    cam = struct('fx', 516.9537, 'fy', 516.8018, 'cx', 331.5627, 'cy', 191.5408, 'H', 1.1, 'pitch', 2.4 * pi / 180);
    sel = unique(round(linspace(1, N, min(6, N))));
    fg = figure('Name', 'lane_system_sl 결과 (프레임)', 'Color', 'w', 'Position', [40 80 1500 700]); try, theme(fg, 'light'); catch, end
    tl_ = tiledlayout(2, 3, 'TileSpacing', 'compact', 'Padding', 'compact');
    for i = 1:numel(sel)
        k = sel(i); nexttile; imshow(RGB(:, :, :, k)); hold on;
        line_(TL(k, :), sL(k), cam, [0.1 0.3 0.95]); line_(TR(k, :), sR(k), cam, [1 0.5 0]);
        title(sprintf('%d · srcL %d srcR %d · W %.2f m', f(k), sL(k), sR(k), W(k)));
    end
    title(tl_, 'lane_system_sl 출력: L1 파랑 · R1 주황 (실선 = 실측·추정, 점선 = 가상선)', 'Interpreter', 'none');
    % ---- 그림 3: a0·a1 시간축 ----
    fg = figure('Name', 'lane_system_sl 결과 (a0·a1)', 'Color', 'w', 'Position', [80 60 1300 650]); try, theme(fg, 'light'); catch, end
    tl_ = tiledlayout(2, 1, 'TileSpacing', 'compact');
    nm = {'a0 (m)', 'a1 (기울기)'}; yl = {[-3 3], [-1 1]};
    for c = 1:2
        nexttile; hold on; grid on;
        yL = TL(:, c); yL(sL == 1) = NaN; yR = TR(:, c); yR(sR == 1) = NaN;
        plot(f, TL(:, c), '-', 'Color', [0.1 0.3 0.95], 'LineWidth', 1.5, 'DisplayName', 'L1'); plot(f, TR(:, c), '-', 'Color', [1 0.5 0], 'LineWidth', 1.5, 'DisplayName', 'R1');
        plot(f, yL, 'o', 'Color', [0.1 0.3 0.95], 'MarkerSize', 4, 'DisplayName', 'L1 추정·가상'); plot(f, yR, 'o', 'Color', [1 0.5 0], 'MarkerSize', 4, 'DisplayName', 'R1 추정·가상');
        yline(0, 'k:', 'HandleVisibility', 'off'); ylim(yl{c}); xlim([f(1) f(end)]); ylabel(nm{c}); legend('Location', 'eastoutside');
    end
    xlabel('프레임'); title(tl_, sprintf('lane_system_sl: L1·R1 a0·a1 (%d~%d, 양쪽 실측 %d / %d프레임)', f(1), f(end), sum(sL == 1 & sR == 1), N), 'Interpreter', 'none');
end

function line_(p, src, cam, col)                                                     % 지면 선 → 카메라 화면
    if any(isnan(p)), return; end
    X = linspace(2.35, 7, 60)'; Y = p(1) + p(2) * X + p(3) * X .^ 2 + p(4) * X .^ 3;
    sp = sin(cam.pitch); cp = cos(cam.pitch); zc = X * cp + cam.H * sp;
    u = cam.cx + cam.fx * (-Y ./ zc); v = cam.cy + cam.fy * ((-X * sp + cam.H * cp) ./ zc);
    ls = '-'; if src == 0, ls = '--'; end
    plot(u, v, ls, 'Color', col, 'LineWidth', 3);
end
