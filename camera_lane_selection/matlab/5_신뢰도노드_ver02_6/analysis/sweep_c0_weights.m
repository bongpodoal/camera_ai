function sweep_c0_weights(pairs, work)
%SWEEP_C0_WEIGHTS  C0(옆 위치) 가중치를 바꿔 가며 3.5 m 판 노드 전체를 표준영상 7,301프레임에 돌려 결과를 결과/c0w_*.mat 에 저장
%   pairs: N x 2 = [보일 때 과거 비중, 안 보일 때 과거 비중]. 확정값 = [0.4 0.6]. 이미 저장된 조합은 다시 계산하지 않음 (캐시)
%   모델 파일은 수정하지 않음: 불러온 사본의 후처리 블록 코드에서 두 줄만 바꿔 실행하고 저장 없이 닫음
%     - 'P.Strength = 0.6;'  → 안 보일 때(L · V_L) 과거 비중 (blend_cg 의 a = w)
%     - 'a = 1 - w;'          → 보일 때(H · V_H) 과거 비중 (P.VisPast)
warning('off', 'all'); HERE = fileparts(mfilename('fullpath'));
MODEL = fullfile(HERE, '..', 'simulink_ver02_6'); OUT = fullfile(HERE, '결과');
if nargin < 2, work = tempname; end, if ~isfolder(work), mkdir(work); end
cd(work); addpath(MODEL);
D = fileparts(HERE);
T = readtable(fullfile(D, 'out', 'inputs.csv'), 'Encoding', 'UTF-8');
N = height(T); col = @(p) T{:, cellstr(p)};
P = zeros(8, 4, N); X = zeros(8, 2, N); C = zeros(8, N);
for k = 0:7, P(k+1, :, :) = col("p"+k+"_"+(0:3)).'; X(k+1, :, :) = col("xr"+k+["_min" "_max"]).'; C(k+1, :) = T.("conf"+k).'; end
V = {double(T.valid == 1), T.frame, T.srcL, T.srcR, col("tl"+(0:3)).', col("tr"+(0:3)).', T.W, T.n_cand, P, X, C};
t = (0:N-1)' * 0.2; m = 'lane_node_codegen_3p5';
for q = 1:size(pairs, 1)
    pv = pairs(q, 1); pu = pairs(q, 2);
    f = fullfile(OUT, sprintf('c0w_%02d_%02d.mat', round(100*pv), round(100*pu)));
    if isfile(f), fprintf('있음: %s\n', f); continue; end
    bdclose('all'); load_system(fullfile(MODEL, [m '.slx']));
    c = sfroot().find('-isa', 'Stateflow.EMChart', 'Path', [m '/lane_node/1_후처리/lane_post']); s = c.Script;
    a1 = 'P.Strength = 0.6;'; a2 = 'a = pastC0;';
    assert(count(s, a1) == 1 && count(s, a2) == 1, '바꿀 줄을 찾지 못함');
    s = strrep(s, a1, sprintf('P.Strength = %.17g;  P.VisPast = %.17g;', pu, pv)); s = strrep(s, a2, 'a = P.VisPast;');
    c.Script = s;
    ip = find_system(m, 'SearchDepth', 1, 'BlockType', 'Inport'); ds = Simulink.SimulationData.Dataset;
    for i = 1:numel(ip)
        dim = str2num(get_param(ip{i}, 'PortDimensions')); v = V{i}; %#ok<ST2NM>
        if isscalar(dim), if dim > 1, v = reshape(v, dim, N).'; end, ts = timeseries(v, t); else, ts = timeseries(reshape(v, [dim N]), t); end
        ds = ds.addElement(ts, get_param(ip{i}, 'Name'));
    end
    si = Simulink.SimulationInput(m).setExternalInput(ds);
    si = si.setModelParameter('StopTime', num2str(t(end), 17), 'SaveOutput', 'on', 'SaveFormat', 'Dataset', 'ReturnWorkspaceOutputs', 'on');
    tic; o = sim(si); y = o.get(get_param(m, 'OutputSaveName'));
    g = @(i) double(squeeze(y{i}.Values.Data)); fix = @(x) reshape(x, [], N).';
    r = struct('pv', pv, 'pu', pu, 'left', fix(g(1)), 'right', fix(g(2)), 'center', fix(g(3)), 'path', fix(g(4)), 'path_state', g(5), ...
        'state', g(6), 'confidence', g(7), 'road_mode', g(15)); %#ok<NASGU>
    save(f, '-struct', 'r'); bdclose('all'); clear functions
    fprintf('저장 %s (%.0f초)\n', f, toc);
end
end
