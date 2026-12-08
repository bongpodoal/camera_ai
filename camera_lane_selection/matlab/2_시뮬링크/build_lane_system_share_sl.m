function build_lane_system_share_sl()
% BUILD_LANE_SYSTEM_SHARE_SL  공유용 lane_system_share_sl.slx 를 이 폴더에 만든다 (파일 하나만으로 열림).
%   lane_system_sl 과 같은 구조(P1 추론 → P2 BEV·후보 → P3 state)이되
%   - 모델 참조 대신 lane_infer_sl · lane_cand_sl · lane_std_sl 의 내용을 서브시스템으로 통째로 복사
%   - MATLAB Function 블록마다 부르던 외부 함수(1_m파일/lane_cand.m 의 단계 함수, std/std_*.m)를 블록 안 로컬 함수로 넣음
%     → 블록을 열면 그 단계 코드가 보이고, 다른 파일 없이 열기·시뮬레이션 가능 (MATLAB + Simulink)
%   - P1 추론은 자리 표시 (0 을 냄). 실제 추론은 OAK 칩 / lane_perception.m (가중치 4 MB 라 공유본에서 제외)
%   하위 모델·m파일은 수정하지 않는다. 로직을 바꾸면 이 스크립트를 다시 실행해 공유본을 새로 만든다.
% 사용: build_lane_system_share_sl
    here = fileparts(mfilename('fullpath')); addpath(here, fullfile(here, 'std'), fullfile(here, '..', '1_m파일'));
    mdl = 'lane_system_share_sl'; if bdIsLoaded(mdl), close_system(mdl, 0); end
    new_system(mdl);
    set_param(mdl, 'SolverType', 'Fixed-step', 'Solver', 'FixedStepDiscrete', 'FixedStep', '0.2', 'StopTime', '100', 'SaveFormat', 'Dataset');
    sub = [mdl '/LaneSystem']; add_block('simulink/Ports & Subsystems/Subsystem', sub, 'Position', [260 40 520 330]);
    empty_(sub); set_param(sub, 'TreatAsAtomicUnit', 'on');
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
    % ---- 하위 모델 내용을 서브시스템으로 복사 ----
    blk = {'P1_Inference', 'lane_infer_sl', [250 80 520 260], 'P1 추론 (자리 표시: 0 을 냄. 실제 = OAK 칩 / lane_perception.m)';
           'P2_LaneCand', 'lane_cand_sl', [650 60 900 260], 'P2 BEV·후보 (lane_cand.m): BEV → 후보 점 → 순차 RANSAC 8회 → 후보 8개';
           'P3_LaneSTD', 'lane_std_sl', [1100 60 1350 500], 'P3 state (std_*.m = lane_std_core.m): 대기열 → 가계산 → MinRun → 확정 → 출력'};
    for b = 1:3
        load_system(fullfile(here, [blk{b, 2} '.slx']));
        p = [sub '/' blk{b, 1}]; add_block('simulink/Ports & Subsystems/Subsystem', p, 'Position', blk{b, 3}); empty_(p);
        Simulink.BlockDiagram.copyContentsToSubsystem(blk{b, 2}, p);
        set_param(p, 'AttributesFormatString', blk{b, 4});
    end
    for h = find_system(sub, 'LookUnderMasks', 'all', 'BlockType', 'UnitDelay')'      % 초기값이 함수(std_S0() 등)면 숫자로 바꿔 넣음 (공유본은 std/ 가 없음)
        ic = get_param(h{1}, 'InitialCondition'); if contains(ic, 'std_'), set_param(h{1}, 'InitialCondition', mat2str(eval(ic))); end
    end
    L = @(a, b) add_line(sub, a, b, 'autorouting', 'on');
    L('rgb/1', 'P1_Inference/1'); L('P1_Inference/1', 'P2_LaneCand/1'); L('frameIn/1', 'P2_LaneCand/2');
    for i = 1:5, L(sprintf('P2_LaneCand/%d', i), sprintf('P3_LaneSTD/%d', i)); end
    L('dtIn/1', 'P3_LaneSTD/6'); L('speed/1', 'P3_LaneSTD/7'); L('yaw/1', 'P3_LaneSTD/8');
    for i = 1:7, L(sprintf('P3_LaneSTD/%d', i), [outs{i} '/1']); end
    for i = 2:5, L(sprintf('P2_LaneCand/%d', i), [outs{i + 6} '/1']); end   % (12-08) P2 후보 nCand·candP·candXr·candConf 도 밖으로 (P3 로 가는 선에서 갈라짐)
    % ---- MATLAB Function 블록에 외부 함수 코드를 로컬 함수로 넣기 ----
    LC = funcs_(fileread(which('lane_cand')));                                        % lane_cand.m 의 로컬 함수들
    SD = containers.Map(); d = dir(fullfile(here, 'std', 'std_*.m'));
    for q = 1:numel(d), [~, nm] = fileparts(d(q).name); SD(nm) = strtrim(fileread(fullfile(d(q).folder, d(q).name))); end
    ch = sfroot().find('-isa', 'Simulink.BlockDiagram', 'Name', mdl).find('-isa', 'Stateflow.EMChart'); nIn = 0;
    for c = ch'
        s = c.Script;
        if contains(s, 'lane_perception')
            c.Script = sprintf(['function prob = fcn(rgb) %%#ok<INUSD>\n%%#codegen\n' ...
                '%% [공유본] 추론 자리 표시: 0 을 낸다.\n' ...
                '%% 실제 차량: OAK 칩(A-YOLOM(n) 672x384)이 추론 → 차선 확률맵 384x672 (0~1).\n' ...
                '%% MATLAB 참조 구현: lane_perception(''prob'', rgb) (camera_ai/camera_lane_selection/matlab/1_m파일, 가중치 내장 4 MB)\n' ...
                'prob = zeros(384, 672);\n']);
            continue
        end
        if contains(s, 'lane_cand(')
            s = regexprep(s, 'lane_cand\(''(\w+)'',\s*', '$1_(');                   % lane_cand('bev', x) → bev_(x)
            s = regexprep(s, 'points_\((\w+)\)', 'points_($1, cfg_().Thr)');           % 'points' 단계는 문턱을 lane_cand 가 채워 줌 → 공유본에서는 직접 넘김
            M = LC; src = 'lane_cand.m';
        elseif ~isempty(regexp(s, '\<std_\w+\(', 'once'))
            M = SD; src = 'std/std_*.m (= lane_std_core.m)';
        else
            continue
        end
        names = closure_(s, M);
        body = strjoin(cellfun(@(n) M(n), names, 'UniformOutput', false), sprintf('\n\n'));
        c.Script = sprintf('%s\nend\n\n%% ===== 아래는 %s 에서 가져온 함수 (공유본: 외부 파일 없이 동작) =====\n%s\n', strtrim(s), src, body);   % 로컬 함수가 end 로 끝나므로 본 함수도 end
        nIn = nIn + 1;
    end
    t = sprintf(['[공유본] 이 파일 하나로 열림 (MATLAB + Simulink). P2·P3 의 MATLAB Function 블록 안에 실제 코드가 들어 있음. P1 추론은 자리 표시(0)\n' ...
        '[입력]  rgb 원본 384x672x3 uint8 | frameIn 프레임 순번(+1 씩, 끊기면 state 초기화) | dtIn 프레임 간격(s) | speed 속도(m/s) | yaw 헤딩(도, 좌회전+)\n' ...
        '[출력]  valid | frame | srcL/srcR 1 실측 · 2 추정 · 0 가상/없음 | tl/tr 왼쪽/오른쪽 [a0 a1 a2 a3] (Y = a0 + a1 X + a2 X^2 + a3 X^3, X 전방·Y 왼쪽 m) | W 차로 폭(m)\n' ...
        '[출력 8~11, P2 후보 · lane_post 입력용]  nCand 후보 수(0~8) | candP 8x4 후보별 [a0 a1 a2 a3] | candXr 8x2 후보별 보인 구간 [시작 끝](m) | candConf 8x1 후보별 확신도 (nCand 행까지만 유효)\n' ...
        '[P1→P2] prob 384x672 (0~1)   [P2→P3] frame, nCand, candP 8x4, candXr 8x2, candConf 8x1\n' ...
        '[설정]  2026-12-08 판: 카메라 높이 1.1 m · 피치 0.6° (P2 cfg_), state 규칙 (P3 std_cfg: 추적 게이트 · 각도 12° · 차 밑 제외 · 가상선 하한 0.9 m)\n' ...
        '[원본]  github bongpodoal/camera_ai · camera_lane_selection/matlab (1_m파일, 2_시뮬링크/std) · 만든 스크립트 build_lane_system_share_sl.m']);
    a = Simulink.Annotation(sub, t); a.Position = [30 760]; a.FontSize = 13; a.ForegroundColor = 'black'; a.BackgroundColor = '[1.0, 0.98, 0.8]';
    a = Simulink.Annotation(mdl, '공유용 차선 시스템 (RGB → L1·R1). LaneSystem 을 더블클릭해 단계별 구조를 본다.'); a.Position = [260 360]; a.FontSize = 13;
    save_system(mdl, fullfile(here, [mdl '.slx']));
    fprintf('저장: %s (코드 넣은 블록 %d개)\n', fullfile(here, [mdl '.slx']), nIn);
end

function empty_(p)                                                                   % 새 서브시스템의 기본 In1→Out1 제거
    delete_line(p, 'In1/1', 'Out1/1'); delete_block([p '/In1']); delete_block([p '/Out1']);
end

function M = funcs_(txt)                                                             % 파일 텍스트 → 로컬 함수 이름별 코드
    M = containers.Map(); L = splitlines(txt); st = find(startsWith(L, 'function '));
    for i = 1:numel(st)
        e = numel(L); if i < numel(st), e = st(i + 1) - 1; end
        tk = regexp(L{st(i)}, '^function\s+(?:\[[^\]]*\]\s*=\s*|\w+\s*=\s*)?(\w+)', 'tokens', 'once');
        while e > st(i) && (isempty(strtrim(L{e})) || startsWith(strtrim(L{e}), '% ====')), e = e - 1; end
        M(tk{1}) = strjoin(L(st(i):e), newline);
    end
end

function names = closure_(s, M)                                                      % s 가 부르는 함수 + 그 함수가 부르는 함수 …
    names = {}; todo = s;
    while true
        tk = regexp(todo, '\<(\w+)\s*\(', 'tokens'); tk = unique(cellfun(@(c) c{1}, tk, 'UniformOutput', false));
        new = tk(cellfun(@(n) isKey(M, n), tk) & ~ismember(tk, names));
        if isempty(new), break; end
        names = [names new]; todo = strjoin(cellfun(@(n) M(n), new, 'UniformOutput', false), newline); %#ok<AGROW>
    end
    names = sort(names);
end
