function [sl, sr] = lane_status_3p5()
%LANE_STATUS_3P5  3.5 m 판 후처리의 좌우 차선 상태를 프레임마다 뽑음 (0 X · 1 H · 2 L · 3 V_H · 4 V_L)
%   모델 파일은 수정하지 않음: 불러온 모델에서 lane_post 출력 신호만 기록하고 저장 없이 닫음
%   결과는 결과/앞3p5_status.mat 에 저장. 모델이나 out/inputs.csv 가 더 새것이면 다시 계산 (약 1분)
HERE = fileparts(mfilename('fullpath')); NODE = fileparts(HERE); m = 'lane_node_codegen_3p5';
cache = fullfile(HERE, '결과', '앞3p5_status.mat'); slx = fullfile(NODE, [m '.slx']); in = fullfile(NODE, 'out', 'inputs.csv');
if isfile(cache) && dir(cache).datenum > max(dir(slx).datenum, dir(in).datenum)
    Q = load(cache); sl = Q.sl; sr = Q.sr; return
end
fprintf('좌우 상태 계산 중 (한 번만)...\n');
T = readtable(in, 'Encoding', 'UTF-8'); N = height(T); col = @(p) T{:, cellstr(p)};
P = zeros(8, 4, N); X = zeros(8, 2, N); C = zeros(8, N);
for k = 0:7, P(k+1, :, :) = col("p"+k+"_"+(0:3)).'; X(k+1, :, :) = col("xr"+k+["_min" "_max"]).'; C(k+1, :) = T.("conf"+k).'; end
V = {double(T.valid == 1), T.frame, T.srcL, T.srcR, col("tl"+(0:3)).', col("tr"+(0:3)).', T.W, T.n_cand, P, X, C};
t = (0:N-1)' * 0.2;
old = cd(tempdir); back = onCleanup(@() cd(old));
bdclose(m); load_system(slx);
ip = find_system(m, 'SearchDepth', 1, 'BlockType', 'Inport'); ds = Simulink.SimulationData.Dataset;
for i = 1:numel(ip)
    dim = str2num(get_param(ip{i}, 'PortDimensions')); v = V{i}; %#ok<ST2NM>
    if isscalar(dim), if dim > 1, v = reshape(v, dim, N).'; end, ts = timeseries(v, t); else, ts = timeseries(reshape(v, [dim N]), t); end
    ds = ds.addElement(ts, get_param(ip{i}, 'Name'));
end
ph = get_param([m '/lane_node/1_후처리/lane_post'], 'PortHandles'); nm = {'status_l', 'status_r'};
for k = 1:2, set_param(ph.Outport(2 + k), 'DataLogging', 'on', 'DataLoggingNameMode', 'Custom', 'DataLoggingName', nm{k}); end
si = Simulink.SimulationInput(m).setExternalInput(ds);
si = si.setModelParameter('StopTime', num2str(t(end), 17), 'SignalLogging', 'on', 'SignalLoggingName', 'logsout', 'ReturnWorkspaceOutputs', 'on');
o = sim(si); L = o.get('logsout'); sl = squeeze(L.get('status_l').Values.Data); sr = squeeze(L.get('status_r').Values.Data);
sl(isnan(sl)) = 0; sr(isnan(sr)) = 0; sl = sl(:); sr = sr(:);
close_system(m, 0);
save(cache, 'sl', 'sr');
end
