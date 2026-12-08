function build_lane_system_sl()
% BUILD_LANE_SYSTEM_SL  lane_system_sl.slx (3단계 통합 모델)를 이 폴더에 만든다.
%   원본 RGB → P1 추론(lane_infer_sl 참조) → P2 BEV·후보(lane_cand_sl 참조) → P3 state(lane_std_sl 참조) → L1·R1
%   입력 5개: rgb(384×672×3 uint8), frameIn, dtIn, speed, yaw     출력 11개: valid, frame, srcL, srcR, tl, tr, W (P3) + nCand, candP, candXr, candConf (P2 후보, 12-08 lane_post 입력용)
%   하위 모델 3개는 참조만 하고 수정·저장하지 않는다. 하위 모델 로직을 바꾸면 이 통합 모델은 그대로 따라간다.
%   코드 언어·타깃은 lane_std_sl 설정을 따른다 (모델 참조 빌드는 부모·자식 언어가 같아야 함).
%   열 때 경로: 이 폴더, std/, ../1_m파일 (lane_cand.m, lane_perception.m)
% 사용: build_lane_system_sl    →   open_system('lane_system_sl')
    here = fileparts(mfilename('fullpath')); addpath(here, fullfile(here, 'std'), fullfile(here, '..', '1_m파일'));
    mdl = 'lane_system_sl'; if bdIsLoaded(mdl), close_system(mdl, 0); end
    new_system(mdl);
    set_param(mdl, 'SolverType', 'Fixed-step', 'Solver', 'FixedStepDiscrete', 'FixedStep', '0.2', 'StopTime', '100', 'SaveFormat', 'Dataset');
    load_system(fullfile(here, 'lane_std_sl.slx'));
    for p = {'SystemTargetFile', 'TargetLang', 'TargetLangStandard', 'ProdHWDeviceType'}
        try, set_param(mdl, p{1}, get_param('lane_std_sl', p{1})); catch, end
    end
    sub = [mdl '/LaneSystem']; add_block('simulink/Ports & Subsystems/Subsystem', sub, 'Position', [260 40 520 330]);
    delete_line(sub, 'In1/1', 'Out1/1'); delete_block([sub '/In1']); delete_block([sub '/Out1']); set_param(sub, 'TreatAsAtomicUnit', 'on');
    ins = {'rgb', '[384 672 3]', 'uint8'; 'frameIn', '1', 'double'; 'dtIn', '1', 'double'; 'speed', '1', 'double'; 'yaw', '1', 'double'};
    outs = {'valid'; 'frame'; 'srcL'; 'srcR'; 'tl'; 'tr'; 'W'; 'nCand'; 'candP'; 'candXr'; 'candConf'};   % (12-08) 8~11 = P2 후보 (lane_post 입력용, 같은 프레임)
    for i = 1:5
        add_block('simulink/Sources/In1', [mdl '/' ins{i, 1}], 'Position', [30 40 + 55 * i 60 54 + 55 * i], 'PortDimensions', ins{i, 2}, 'SampleTime', '0.2', 'OutDataTypeStr', ins{i, 3});
        add_block('simulink/Sources/In1', [sub '/' ins{i, 1}], 'Position', [30 60 + 130 * i 60 74 + 130 * i], 'PortDimensions', ins{i, 2}, 'OutDataTypeStr', ins{i, 3});
    end
    for i = 1:11
        add_block('simulink/Sinks/Out1', [mdl '/' outs{i}], 'Position', [700 40 + 45 * i 730 54 + 45 * i]);
        add_block('simulink/Sinks/Out1', [sub '/' outs{i}], 'Position', [1600 60 + 90 * i 1630 74 + 90 * i]);
    end
    for i = 1:5, add_line(mdl, [ins{i, 1} '/1'], ['LaneSystem/' num2str(i)]); end
    for i = 1:11, add_line(mdl, ['LaneSystem/' num2str(i)], [outs{i} '/1']); end
    % ---- LaneSystem 안: 모델 참조 3개 ----
    add_block('simulink/Ports & Subsystems/Model', [sub '/P1_Inference'], 'ModelName', 'lane_infer_sl', 'Position', [250 80 520 260]);
    set_param([sub '/P1_Inference'], 'AttributesFormatString', 'P1 추론 (lane_infer_sl): RGB → 차선 확률맵 384x672');
    add_block('simulink/Ports & Subsystems/Model', [sub '/P2_LaneCand'], 'ModelName', 'lane_cand_sl', 'Position', [650 60 900 260]);
    set_param([sub '/P2_LaneCand'], 'AttributesFormatString', 'P2 BEV·후보 (lane_cand_sl): BEV → 후보 점 → 순차 RANSAC → 후보 8개');
    add_block('simulink/Ports & Subsystems/Model', [sub '/P3_LaneSTD'], 'ModelName', 'lane_std_sl', 'Position', [1100 60 1350 500]);
    set_param([sub '/P3_LaneSTD'], 'AttributesFormatString', 'P3 state (lane_std_sl, std/std_*.m): L1·R1 선택·추적');
    L = @(a, b) add_line(sub, a, b, 'autorouting', 'on');
    L('rgb/1', 'P1_Inference/1'); L('P1_Inference/1', 'P2_LaneCand/1'); L('frameIn/1', 'P2_LaneCand/2');
    for i = 1:5, L(sprintf('P2_LaneCand/%d', i), sprintf('P3_LaneSTD/%d', i)); end   % frame, nCand, candP, candXr, candConf
    L('dtIn/1', 'P3_LaneSTD/6'); L('speed/1', 'P3_LaneSTD/7'); L('yaw/1', 'P3_LaneSTD/8');
    for i = 1:7, L(sprintf('P3_LaneSTD/%d', i), [outs{i} '/1']); end
    for i = 2:5, L(sprintf('P2_LaneCand/%d', i), [outs{i + 6} '/1']); end   % (12-08) P2 후보 nCand·candP·candXr·candConf 도 밖으로 (P3 로 가는 선에서 갈라짐)
    t = sprintf(['[입력]  rgb 원본 384x672x3 uint8 | frameIn 프레임 순번(+1 씩, 끊기면 state 초기화) | dtIn 프레임 간격(s, NaN=0.2) | speed 속도(m/s, NaN=1.0) | yaw 헤딩(도, 좌회전+, NaN=변화 0)\n' ...
        '[출력]  valid 출력 유효(MinRun 1 → 첫 프레임부터 1) | frame 출력 프레임(= 입력) | srcL/srcR 1 실측 · 2 추정 · 0 가상/없음 | tl/tr 왼쪽/오른쪽 [a0 a1 a2 a3](없으면 NaN) | W 차로 폭(m)\n' ...
        '[출력 8~11, P2 후보 · lane_post 입력용]  nCand 후보 수(0~8) | candP 8x4 후보별 [a0 a1 a2 a3] | candXr 8x2 후보별 보인 구간 [시작 끝](m) | candConf 8x1 후보별 확신도 (nCand 행까지만 유효, 출력 frame 과 같은 프레임)\n' ...
        '[P1→P2] prob 384x672 (0~1)   [P2→P3] frame, nCand, candP 8x4, candXr 8x2, candConf 8x1\n' ...
        '[설정]  12-08 판: 카메라 높이 1.1 m · 피치 0.6° (1_m파일/lane_cand.m), state 규칙 (2_시뮬링크/std/std_cfg.m · 1_m파일/lane_std_core.m)\n' ...
        '[C 코드] P1 은 외부 C 함수 lane_infer_c(외부함수/, 지금은 0 을 내는 스텁)']);
    a = Simulink.Annotation(sub, t); a.Position = [30 760]; a.FontSize = 13; a.ForegroundColor = 'black'; a.BackgroundColor = '[1.0, 0.98, 0.8]';
    D = containers.Map(); D('rgb') = '원본 RGB 384x672x3 uint8'; D('frameIn') = '프레임 순번'; D('dtIn') = '프레임 간격(s), NaN=0.2'; D('speed') = '속도(m/s), NaN=1.0'; D('yaw') = '헤딩(도, 좌회전+), NaN=변화 0';
    D('valid') = '출력 유효'; D('frame') = '출력 프레임 순번'; D('srcL') = '왼쪽 1실측/2추정/0그외'; D('srcR') = '오른쪽 1실측/2추정/0그외'; D('tl') = '왼쪽 [a0 a1 a2 a3]'; D('tr') = '오른쪽 [a0 a1 a2 a3]'; D('W') = '차로 폭(m)'; D('nCand') = '후보 수(0~8)'; D('candP') = '후보별 [a0 a1 a2 a3] 8x4'; D('candXr') = '후보별 보인 구간 [시작 끝](m) 8x2'; D('candConf') = '후보별 확신도 8x1';
    for h = [find_system(mdl, 'FindAll', 'on', 'SearchDepth', 2, 'BlockType', 'Inport'); find_system(mdl, 'FindAll', 'on', 'SearchDepth', 2, 'BlockType', 'Outport')]'
        nm = get_param(h, 'Name'); if isKey(D, nm), set_param(h, 'Description', D(nm), 'AttributesFormatString', D(nm)); end
    end
    cbk = ['try, p = get_param(bdroot, ''FileName''); catch, p = which(''lane_system_sl''); end, ' ...
        'if ~isempty(p), d = fileparts(p); addpath(d); if isfolder(fullfile(d, ''std'')), addpath(fullfile(d, ''std'')); end, ' ...
        'm = fullfile(fileparts(d), ''1_m파일''); if isfolder(m), addpath(m); end, end'];
    set_param(mdl, 'PreLoadFcn', cbk, 'InitFcn', cbk);
    save_system(mdl, fullfile(here, [mdl '.slx']));
    fprintf('저장: %s\n', fullfile(here, [mdl '.slx']));
end
