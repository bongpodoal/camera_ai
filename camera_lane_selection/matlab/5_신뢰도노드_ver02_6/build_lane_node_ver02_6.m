function build_lane_node_ver02_6()
%BUILD_LANE_NODE_VER02_6  Simulink 모델 lane_node_ver02_6.slx 를 만듦 (노드 1개, 안에 1_후처리 → 2_신뢰도점수 → 3_상태판정) 와 코드 생성용 lane_node_codegen.slx
%   노드 입력 11개: valid frame srcL srcR tl tr W (T7) · nCand candP candXr candConf (후보 검출)
%   블록 코드는 같은 폴더의 fcn_*.m 과 post/*.m (후처리·직선/곡선 판정 원본) 에서 읽어 모델 안에 넣음. 고치면 이 함수를 다시 실행
HERE = fileparts(mfilename('fullpath')); addpath(HERE);
mdl = 'lane_node_ver02_6'; node = [mdl '/lane_node'];
if bdIsLoaded(mdl), close_system(mdl, 0); end
init_lane_node_ver02_6();
% 다시 만들 때는 이전에 저장한 같은 이름의 .slx 가 있어 가려짐 경고가 남 → 이 경고만 끔
ws = warning('off', 'Simulink:Engine:MdlFileShadowing');
new_system(mdl);
warning(ws);
load_system('simulink');
set_param(mdl, 'SolverType', 'Fixed-step', 'Solver', 'FixedStepDiscrete', 'FixedStep', '0.2', 'StopTime', 'LN_STOP', ...
    'ReturnWorkspaceOutputs', 'on', ...
    'PreLoadFcn', 'addpath(fileparts(get_param(bdroot,''FileName''))); ', ...
    'InitFcn', 'init_lane_node_ver02_6();');

embedded(mdl);

ins = {'valid', 'frame', 'srcL', 'srcR', 'tl', 'tr', 'W', 'nCand', 'candP', 'candXr', 'candConf'};
% 앞의 7개 = 하위단에 넘기는 값, 뒤의 8개 = 확인용
outs = {'left', 'right', 'center', 'path', 'path_state', 'state', 'confidence', ...
        'score_raw', 'transition', 'cond_row', 'geo', 'lc', 'rej_l', 'rej_r', 'road_mode'};

add_block('built-in/Subsystem', node, 'Position', [260 40 460 560], 'BackgroundColor', 'lightBlue', ...
    'TreatAsAtomicUnit', 'on');
for i = 1:numel(ins)
    y = 40 + (i - 1) * 40;
    add_block('simulink/Sources/From Workspace', [mdl '/' ins{i} '_data'], 'Position', [40 y 140 y + 24], ...
        'VariableName', ['in_' ins{i}], 'SampleTime', '0.2', 'Interpolate', 'off', 'OutputAfterFinalValue', 'Holding final value');
end
ports(node, ins, outs);

% ---- 노드 안: 입력 정리 → ① 후처리 → ② 신뢰도 점수 → ③ 상태 판정
mf(node, 'input_adapter', 'fcn_input_adapter.m', [150 60 290 300]);
S1 = '1_후처리'; S2 = '2_신뢰도점수'; S3 = '3_상태판정';
in1 = {'valid', 'frame', 'srcL', 'srcR', 'tl', 'tr', 'W'};
out1 = {'left', 'right', 'status_l', 'status_r', 'score_l', 'score_r', 'center', 'path', 'path_state', 'slewed', 'c0lim', ...
        'road_mode', 'rej_l', 'rej_r'};
in2 = [{'frame', 'valid', 'srcL', 'srcR', 'W', 'nCand', 'candP', 'candXr', 'candConf'}, out1(1:11)];
out2 = {'score_raw', 'cond_row', 'geo', 'lc', 'mode', 'confidence', 'miss'};
in3 = {'mode', 'confidence', 'miss'};
out3 = {'state', 'transition'};
stage(node, S1, in1, out1, [380 40 540 360], 'orange');
stage(node, S2, [in2, {'no_lane'}], out2, [700 40 880 620], 'yellow');
stage(node, S3, in3, out3, [1040 240 1180 340], 'green');

% ① 후처리: 직선/곡선 판정 → C0 튐 거절 → 차선 필터·가상 차선·중앙선·경로
g = [node '/' S1];
postDir = fullfile(HERE, 'post');
postFiles = dir(fullfile(postDir, 'lane_*_cg.m'));
postFiles = [fullfile(postDir, {postFiles.name}), {fullfile(postDir, 'lane_post_entry.m'), fullfile(postDir, 'ln_median.m')}];
mf(g, 'road_mode_judge', 'fcn_road_mode.m', [340 40 480 160], {fullfile(postDir, 'lane_road_mode_step.m')});
mf(g, 'C0_jump_reject', 'fcn_c0_reject.m', [530 60 700 200]);
mf(g, 'lane_post', 'fcn_post.m', [750 80 900 420], postFiles);
for nm = ["tl_C0", "tr_C0"]
    add_block('simulink/Signal Routing/Selector', [g '/' char(nm)], 'IndexOptions', 'Index vector (dialog)', 'Indices', '1', 'InputPortWidth', '4');
end
p = @(name) [name '/1'];
feed(g, 'tl_C0', {p('tl')}); feed(g, 'tr_C0', {p('tr')});
feed(g, 'road_mode_judge', {p('valid'), p('srcL'), p('srcR'), p('tl'), p('tr')});
feed(g, 'C0_jump_reject', {p('valid'), p('srcL'), p('srcR'), 'tl_C0/1', 'tr_C0/1', 'road_mode_judge/1'});
feed(g, 'lane_post', {p('valid'), p('frame'), 'C0_jump_reject/1', 'C0_jump_reject/2', p('tl'), p('tr'), p('W'), 'road_mode_judge/1'});
src1 = [arrayfun(@(k) sprintf('lane_post/%d', k), 1:11, 'UniformOutput', false), ...
        {'road_mode_judge/1', 'C0_jump_reject/3', 'C0_jump_reject/4'}];
for i = 1:numel(out1), feed(g, out1{i}, src1(i)); end

% ② 신뢰도 점수: 신호 → 걸린 조건 → 최저 점수 → 신뢰도 갱신
g = [node '/' S2];
mf(g, 'signals_and_score', 'fcn_score.m', [300 40 500 700], {fullfile(postDir, 'ln_median.m')});
mf(g, 'confidence_update', 'fcn_confidence.m', [650 200 820 380]);
% 점수표는 블록 파라미터
rt = sfroot; sc = rt.find('-isa', 'Stateflow.EMChart', 'Path', [g '/signals_and_score']);
for nm = ["LN_V", "LN_GEO"]
    d = sc.find('-isa', 'Stateflow.Data', 'Name', char(nm)); d.Scope = 'Parameter';
end
% signals_and_score 입력 (함수 인자 순서 = in2). srcL·srcR 은 튐 거절 전 T7 값
feed(g, 'signals_and_score', cellfun(p, in2, 'UniformOutput', false));
feed(g, 'confidence_update', {p('valid'), 'signals_and_score/1', 'signals_and_score/3', 'signals_and_score/4', 'signals_and_score/5', 'signals_and_score/6', p('no_lane')});
src2 = {'signals_and_score/1', 'signals_and_score/2', 'signals_and_score/5', 'signals_and_score/6', ...
        'confidence_update/1', 'confidence_update/2', 'confidence_update/3'};
for i = 1:numel(out2), feed(g, out2{i}, src2(i)); end

% ③ 상태 판정: Good / Normal / Bad
g = [node '/' S3];
chart = make_chart(g, [200 40 400 180]);
feed(g, chart, cellfun(p, in3, 'UniformOutput', false));
feed(g, 'state', {[chart '/1']}); feed(g, 'transition', {[chart '/2']});

% 차선 없음: T7 이 선을 하나도 안 주면 상태 판정에 알리고 선·경로 출력을 비움
mf(node, 'no_lane_gate', 'fcn_no_lane.m', [920 380 1060 560]);

% ---- 노드 안 연결
A = @(k) sprintf('input_adapter/%d', k);      % 1 valid · 2 tl · 3 tr · 4 cp · 5 xr · 6 cf
o1 = @(nm) sprintf('%s/%d', S1, find(strcmp(out1, nm)));
o2 = @(nm) sprintf('%s/%d', S2, find(strcmp(out2, nm)));
feed(node, 'input_adapter', {p('valid'), p('tl'), p('tr'), p('candP'), p('candXr'), p('candConf')});
feed(node, S1, {A(1), p('frame'), p('srcL'), p('srcR'), A(2), A(3), p('W')});
feed(node, S2, [{p('frame'), A(1), p('srcL'), p('srcR'), p('W'), p('nCand'), A(4), A(5), A(6)}, ...
    cellfun(o1, out1(1:11), 'UniformOutput', false), {'no_lane_gate/1'}]);
feed(node, 'no_lane_gate', {A(1), p('srcL'), p('srcR'), o1('left'), o1('right'), o1('center'), o1('path'), o1('path_state')});
feed(node, S3, {o2('mode'), o2('confidence'), o2('miss')});
from = struct('left', 'no_lane_gate/2', 'right', 'no_lane_gate/3', 'center', 'no_lane_gate/4', 'path', 'no_lane_gate/5', ...
    'path_state', 'no_lane_gate/6', 'state', [S3 '/1'], 'confidence', o2('confidence'), 'score_raw', o2('score_raw'), ...
    'transition', [S3 '/2'], 'cond_row', o2('cond_row'), 'geo', o2('geo'), 'lc', o2('lc'), ...
    'rej_l', o1('rej_l'), 'rej_r', o1('rej_r'), 'road_mode', o1('road_mode'));
for i = 1:numel(outs), feed(node, outs{i}, {from.(outs{i})}); end

% ---- 최상위: 입력 · 출력 저장
for i = 1:numel(ins), add_line(mdl, [ins{i} '_data/1'], sprintf('lane_node/%d', i), 'autorouting', 'smart'); end
for i = 1:numel(outs)
    y = 60 + (i - 1) * 55;
    add_block('simulink/Sinks/To Workspace', [mdl '/out_' outs{i}], 'VariableName', ['out_' outs{i}], 'SaveFormat', 'Array', ...
        'Position', [620 y 720 y + 24]);
    add_line(mdl, sprintf('lane_node/%d', i), ['out_' outs{i} '/1'], 'autorouting', 'smart');
end
for g = {S1, S2, S3}, Simulink.BlockDiagram.arrangeSystem([node '/' g{1}]); end
Simulink.BlockDiagram.arrangeSystem(node);
save_system(mdl, fullfile(HERE, [mdl '.slx']));
fprintf('저장: %s\n', fullfile(HERE, [mdl '.slx']));
make_share(HERE, node, ins, outs);
open_system(fullfile(HERE, 'lane_node_codegen.slx'));   % Embedded Coder 로 작업할 모델을 띄움
end

function make_share(HERE, node, ins, outs)
% 코드 생성용(Embedded Coder): 데이터 블록 없이 노드 1개 + 입력 11 + 출력. 점수표는 모델 안(모델 워크스페이스)에 저장
mdl = 'lane_node_codegen';
if bdIsLoaded(mdl), close_system(mdl, 0); end
ws = warning('off', 'Simulink:Engine:MdlFileShadowing'); new_system(mdl); warning(ws);
set_param(mdl, 'SolverType', 'Fixed-step', 'Solver', 'FixedStepDiscrete', 'FixedStep', '0.2');
embedded(mdl);
mw = get_param(mdl, 'ModelWorkspace');
for nm = ["LN_V", "LN_GEO"], assignin(mw, char(nm), evalin('base', char(nm))); end
add_block(node, [mdl '/lane_node'], 'Position', [260 40 460 640]);
dims = struct('tl', '4', 'tr', '4', 'candP', '[8 4]', 'candXr', '[8 2]', 'candConf', '8');
for i = 1:numel(ins)
    d = '1'; if isfield(dims, ins{i}), d = dims.(ins{i}); end
    y = 50 + (i - 1) * 54;
    add_block('simulink/Sources/In1', [mdl '/' ins{i}], 'Position', [60 y 90 y + 14], 'PortDimensions', d, 'SampleTime', '0.2', ...
        'OutDataTypeStr', 'double');
    add_line(mdl, [ins{i} '/1'], sprintf('lane_node/%d', i), 'autorouting', 'smart');
end
for i = 1:numel(outs)
    y = 50 + (i - 1) * 40;
    add_block('simulink/Sinks/Out1', [mdl '/' outs{i}], 'Position', [640 y 670 y + 14]);
    add_line(mdl, sprintf('lane_node/%d', i), [outs{i} '/1'], 'autorouting', 'smart');
end
set_param(mdl, 'SimulationCommand', 'update');           % 입력 크기·형식이 맞는지 컴파일 확인
save_system(mdl, fullfile(HERE, [mdl '.slx']));
fprintf('저장: %s\n', fullfile(HERE, [mdl '.slx']));
close_system(mdl, 0);
end

function embedded(mdl)
% Embedded Coder(ERT) 설정. 블록 코드는 모두 고정 크기라 가변 크기 지원이 필요 없음
set_param(mdl, 'SystemTargetFile', 'ert.tlc', 'TargetLang', 'C++');
set_param(mdl, 'SupportVariableSizeSignals', 'off');
set_param(mdl, 'GenerateReport', 'on', 'LaunchReport', 'on');
% C++ 컴파일러가 있으면 컴파일까지, 없으면 코드 생성만
if isempty(mex.getCompilerConfigurations('C++', 'Selected')), only = 'on'; else, only = 'off'; end
set_param(mdl, 'GenCodeOnly', only);
end

function ports(sys, ins, outs)
for i = 1:numel(ins), add_block('simulink/Sources/In1', [sys '/' ins{i}], 'Position', [40 40 * i 70 40 * i + 14]); end
for i = 1:numel(outs), add_block('simulink/Sinks/Out1', [sys '/' outs{i}], 'Position', [1400 40 * i 1430 40 * i + 14]); end
end

function stage(parent, name, ins, outs, pos, color)
path = [parent '/' name];
add_block('built-in/Subsystem', path, 'Position', pos, 'BackgroundColor', color);
ports(path, ins, outs);
end

function feed(sys, blk, src)
% src 의 신호들을 blk 의 1, 2, ... 번 입력에 연결
for k = 1:numel(src), add_line(sys, src{k}, sprintf('%s/%d', blk, k), 'autorouting', 'smart'); end
end

function mf(parent, name, file, pos, extra)
% extra: 블록 코드 뒤에 이어 붙일 원본 .m 파일들 (모델이 바깥 파일 없이 동작)
if nargin < 5, extra = {}; end
path = [parent '/' name];
add_block('simulink/User-Defined Functions/MATLAB Function', path, 'Position', pos);
rt = sfroot; c = rt.find('-isa', 'Stateflow.EMChart', 'Path', path);
code = fileread(fullfile(fileparts(mfilename('fullpath')), file));
for i = 1:numel(extra)
    [~, nm] = fileparts(extra{i});
    code = sprintf('%s\n%% ===== 원본 %s.m =====\n%s', code, nm, fileread(extra{i}));
end
c.Script = code;
end

function name = make_chart(parent, pos)
name = 'state_machine_ver02_6';
path = [parent '/' name];
load_system('sflib');
add_block('sflib/Chart', path, 'Position', pos);
rt = sfroot; ch = rt.find('-isa', 'Stateflow.Chart', 'Path', path);
ch.ActionLanguage = 'MATLAB';
data(ch, 'mode', 'Input'); data(ch, 'c', 'Input'); data(ch, 'miss', 'Input');
data(ch, 'state', 'Output'); data(ch, 'tr', 'Output');
data(ch, 'dn', 'Local'); data(ch, 'up', 'Local'); data(ch, 'inN', 'Local');

% 카메라 주행(Good·Normal)을 한 상위 상태로 묶음: T0·G1·G0 는 여기서 바로 Bad
cam = st(ch, [60 40 1000 270], 'Camera');
good = st(ch, [90 110 330 150], sprintf(['Good\nentry:\n  state = 1;\n  dn = double(mode == 4 && c < 85);\n' ...
    'during:\n  tr = 0;\n  dn = (dn + 1) * double(mode == 4 && c < 85);']));
norm = st(ch, [680 80 350 200], sprintf(['Normal\nentry:\n  state = 2;\n  dn = 0; up = 0; inN = 0;\n' ...
    'during:\n  tr = 0;\n  inN = inN + double(mode == 4);\n  dn = (dn + 1) * double(mode == 4 && c < 60);\n' ...
    '  up = (up + 1) * double(mode == 4 && c >= 95);']));
bad = st(ch, [390 580 340 130], sprintf(['Bad\nentry:\n  state = 3;\n  up = 0;\n' ...
    'during:\n  tr = 0;\n  up = (up + 1) * double(mode == 4 && c >= 75);']));

% 시작: 첫 프레임이 G0/G1 이면 바로 Bad, 아니면 Good
j = Stateflow.Junction(ch); j.Position.Center = [20 400]; j.Position.Radius = 7;
t = Stateflow.Transition(ch); t.Destination = j; t.DestinationOClock = 9; t.SourceEndpoint = [-30 400]; t.MidPoint = [-8 400];
trans(ch, j, bad,  '[mode == 2]{tr = 8;}', 5, 9,   [150 470], [20 475]);
trans(ch, j, bad,  '[mode == 3]{tr = 7;}', 6, 8,   [90 560],  [20 590]);
trans(ch, j, bad,  '[mode == 5]{tr = 9;}', 4, 10,  [200 440], [90 440]);
trans(ch, j, good, '{tr = 0;}',            0, 7,   [40 300],  [-30 300]);

% tr: 1 D1 · 2 D2 · 3 U1 · 4 U2 · 5 HH · 6 T0 · 7 G0 · 8 G1 · 9 L0   (만든 순서 = 우선순위)
trans(ch, cam, bad,  sprintf('%% L0 차선 없음\n[mode == 5]{tr = 9;}'), 7.6, 10.5, [180 450], [20 300]);
trans(ch, cam, bad,  sprintf('%% T0 후처리 끊김\n[mode == 0 && miss >= 2]{tr = 6;}'), 7.2, 11,   [250 450], [100 335]);
trans(ch, cam, bad,  sprintf('%% G1 차선 변경\n[mode == 2]{tr = 8;}'),     6.7, 11.5, [330 450], [145 385]);
trans(ch, cam, bad,  sprintf('%% G0 방향 어긋남\n[mode == 3]{tr = 7;}'),        6.2, 0,    [450 450], [255 435]);

trans(ch, good, norm, '[mode == 4 && c < 85 && dn >= 1]{tr = 1;} % D1', 2, 10, [550 100], [425 75]);
trans(ch, norm, good, '[mode == 1]{tr = 5;} % HH',                      9, 3,  [550 182], [470 160]);
trans(ch, norm, bad,  sprintf('%% D2\n[mode == 4 && c < 60 && dn >= 2 && inN >= 2]{tr = 2;}'), 6.5, 1, [700 440], [450 505]);
trans(ch, norm, good, '[mode == 4 && c >= 95 && up >= 4]{tr = 4;} % U2', 8, 4, [550 255], [430 275]);

trans(ch, bad, good,  sprintf('%% HH\n[mode == 1]{tr = 5;}'), 9.5, 6.5, [60 520],  [-110 520]);
trans(ch, bad, norm,  sprintf('%% U1\n[mode == 4 && c >= 75 && up >= 4]{tr = 3;}'), 3, 5, [980 520], [975 450]);
end

function data(ch, name, scope)
d = Stateflow.Data(ch); d.Name = name; d.Scope = scope;
end

function s = st(ch, pos, label)
s = Stateflow.State(ch); s.Position = pos; s.LabelString = label;
end

function trans(ch, a, b, label, so, do_, mid, labelAt)
t = Stateflow.Transition(ch); t.Source = a; t.Destination = b; t.SourceOClock = so; t.DestinationOClock = do_;
t.MidPoint = mid; t.LabelString = label; t.LabelPosition(1:2) = labelAt;
end
