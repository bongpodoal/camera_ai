function make_sched_model()
%MAKE_SCHED_MODEL  lane_node_codegen_3p5.slx 를 복사해, 차선 필터를 조건별 상태기(Stateflow)로 보여 주는 lane_node_codegen_3p5_sched.slx 를 만듦
%   원본 모델은 수정하지 않음. 1_후처리 의 lane_post 블록 하나를 아래로 바꿈 (값과 규칙은 같음)
%     sched_post (valid == 1 일 때만 실행)
%       Intake(차트) → LaneFilter(차트: Estimation → 좌우 상태기 Lost / H / V_H / L / V_L → LaneOutput) → back_to_0m → path_stage(중앙선·경로)
%     valid_gate: valid 가 아니면 NaN (원래 블록과 같게)
%   차트가 부르는 함수는 sched 폴더, 설정값은 sched/sched_params.m. 차트는 11-25 모델(Impl5_LaneFilter)의 것
HERE = fileparts(mfilename('fullpath'));
addpath(fullfile(HERE, 'sched'));
src = 'lane_node_codegen_3p5'; m = 'lane_node_codegen_3p5_sched';
bdclose('all');
sched_sl_setup();
copyfile(fullfile(HERE, [src '.slx']), fullfile(HERE, [m '.slx']), 'f');
load_system(fullfile(HERE, [m '.slx']));
g = [m '/lane_node/1_후처리'];
rt = sfroot();

old = rt.find('-isa', 'Stateflow.EMChart', 'Path', [g '/lane_post']);
pathCode = pathStage_(old.Script);                    % 지금 블록의 중앙선·경로 코드를 그대로 옮김

% ---- 기존 lane_post, back_to_0m 제거
for b = {'lane_post', 'back_to_0m'}
    h = get_param([g '/' b{1}], 'LineHandles');
    for l = [h.Inport(:); h.Outport(:)].'
        if l > 0 && ishandle(l), delete_line(l); end
    end
end
delete_block([g '/lane_post']); delete_block([g '/back_to_0m']);

% ---- 실행 조건이 있는 하위 시스템
e = [g '/sched_post'];
add_block('simulink/Ports & Subsystems/Enabled Subsystem', e);
delete_line(e, 'In1/1', 'Out1/1'); delete_block([e '/In1']); delete_block([e '/Out1']);
set_param([e '/Enable'], 'StatesWhenEnabling', 'held');
ins = {'frame', 'srcL', 'srcR', 'tl', 'tr', 'W', 'road'};
outs = {'left', 'right', 'status_l', 'status_r', 'score_l', 'score_r', 'center', 'path', 'path_state', 'slewed', 'c0lim'};
for i = 1:numel(ins), add_block('simulink/Sources/In1', [e '/' ins{i}]); end
for i = 1:numel(outs), add_block('simulink/Sinks/Out1', [e '/' outs{i}]); end

add_block('sflib/Chart', [e '/Intake']);
sched_fill_chart(rt.find('-isa', 'Stateflow.Chart', 'Path', [e '/Intake']), 'Intake');
add_block('sflib/Chart', [e '/LaneFilter']);
sched_fill_chart(rt.find('-isa', 'Stateflow.Chart', 'Path', [e '/LaneFilter']), 'LaneFilter');
add_block([g '/to_3p5m'], [e '/back_to_0m']);         % 같은 모양의 블록을 만든 뒤 코드만 교체
c = rt.find('-isa', 'Stateflow.EMChart', 'Path', [e '/back_to_0m']);
c.Script = sprintf(['function [l, r] = back_to_0m(left, right)\n%% 후처리한 좌우 선을 원래 좌표로 되돌림\n' ...
    'l = ln_shift(left, -3.5);\nr = ln_shift(right, -3.5);\nend\n\n' ...
    'function q = ln_shift(p, x0)\nq = p;\nq(1) = p(1) + p(2) * x0 + p(3) * x0 ^ 2 + p(4) * x0 ^ 3;\n' ...
    'q(2) = p(2) + 2 * p(3) * x0 + 3 * p(4) * x0 ^ 2;\nq(3) = p(3) + 3 * p(4) * x0;\nend\n']);
add_block('simulink/Sources/Constant', [e '/dtIn'], 'Value', 'NaN');
add_block('simulink/User-Defined Functions/MATLAB Function', [e '/path_stage']);
c = rt.find('-isa', 'Stateflow.EMChart', 'Path', [e '/path_stage']); c.Script = pathCode;
add_block('simulink/Sinks/Terminator', [e '/vL']); add_block('simulink/Sinks/Terminator', [e '/vR']);

L = @(a, b) add_line(e, a, b, 'autorouting', 'smart');
% Intake(frame, srcL, srcR, tl, tr) -> f, m, r
for i = 1:5, L([ins{i} '/1'], sprintf('Intake/%d', i)); end
% LaneFilter(f, m, r, dtIn, tl, tr, W) -> left right statusL statusR scoreL scoreR dt vL vR Wuse
for i = 1:3, L(sprintf('Intake/%d', i), sprintf('LaneFilter/%d', i)); end
L('dtIn/1', 'LaneFilter/4'); L('road/1', 'LaneFilter/8'); L('tl/1', 'LaneFilter/5'); L('tr/1', 'LaneFilter/6'); L('W/1', 'LaneFilter/7');
L('LaneFilter/1', 'back_to_0m/1'); L('LaneFilter/2', 'back_to_0m/2');
L('back_to_0m/1', 'left/1'); L('back_to_0m/2', 'right/1');
for i = 3:6, L(sprintf('LaneFilter/%d', i), [outs{i} '/1']); end
L('LaneFilter/8', 'vL/1'); L('LaneFilter/9', 'vR/1');
% path_stage(left, right, statusL, statusR, scoreL, scoreR, W, dt) -> center path path_state slewed c0lim
L('back_to_0m/1', 'path_stage/1'); L('back_to_0m/2', 'path_stage/2');
for i = 3:6, L(sprintf('LaneFilter/%d', i), sprintf('path_stage/%d', i)); end
L('LaneFilter/10', 'path_stage/7'); L('LaneFilter/7', 'path_stage/8');
for i = 1:5, L(sprintf('path_stage/%d', i), [outs{6 + i} '/1']); end

% ---- valid 처리
add_block('simulink/Logic and Bit Operations/Compare To Constant', [g '/is_valid'], 'relop', '==', 'const', '1', 'OutDataTypeStr', 'boolean');
add_block('simulink/User-Defined Functions/MATLAB Function', [g '/valid_gate']);
c = rt.find('-isa', 'Stateflow.EMChart', 'Path', [g '/valid_gate']); c.Script = gate_(outs);

G = @(a, b) add_line(g, a, b, 'autorouting', 'smart');
G('valid/1', 'is_valid/1'); G('is_valid/1', 'sched_post/Enable');
G('frame/1', 'sched_post/1'); G('C0_jump_reject/1', 'sched_post/2'); G('C0_jump_reject/2', 'sched_post/3');
G('to_3p5m/1', 'sched_post/4'); G('to_3p5m/2', 'sched_post/5'); G('W/1', 'sched_post/6'); G('road_mode_judge/1', 'sched_post/7');
G('valid/1', 'valid_gate/1');
for i = 1:numel(outs)
    G(sprintf('sched_post/%d', i), sprintf('valid_gate/%d', i + 1));
    G(sprintf('valid_gate/%d', i), [outs{i} '/1']);
end
Simulink.BlockDiagram.arrangeSystem(e);
Simulink.BlockDiagram.arrangeSystem(g);
tidy_gate(g);                                         % valid_gate 를 읽기 좋게 키움

cb = sprintf('addpath(fullfile(fileparts(which(''%s'')), ''sched'')); sched_sl_setup();', m);
set_param(m, 'PreLoadFcn', cb, 'InitFcn', cb);
save_system(m);
fprintf('저장: %s\n', fullfile(HERE, [m '.slx']));
end

function code = pathStage_(script)
% lane_post 블록 코드에서 중앙선·경로 계산에 필요한 함수만 골라 path_stage 블록 코드를 만듦
head = sprintf([ ...
    'function [center, path, path_state, slewed, c0lim] = path_stage(left, right, statusL, statusR, scoreL, scoreR, W, dt)\n' ...
    '%% 중앙선 · 진행 경로 (지금 노드의 lane_path_step_cg 그대로). 좌우 선은 원래 좌표\n' ...
    'persistent S P\nif isempty(S)\n    S = lane_path_init_cg();\n    P = lane_path_params_cg();\nend\n' ...
    'in = struct(''left'', left(:).'', ''right'', right(:).'', ''scoreL'', scoreL, ''scoreR'', scoreR, ''W'', W, ...\n' ...
    '    ''statusL'', statusL, ''statusR'', statusR, ''dt'', dt, ''speed'', NaN, ''yaw'', NaN);\n' ...
    '[S, o] = lane_path_step_cg(S, in, P);\n' ...
    'center = o.center(:);\npath = o.path(:);\npath_state = o.pathState;\nslewed = o.slewed;\nc0lim = o.c0lim;\nend\n']);
starts = regexp(script, '(?m)^function\s', 'start');
parts = cell(1, numel(starts)); names = cell(1, numel(starts));
for i = 1:numel(starts)
    last = numel(script); if i < numel(starts), last = starts(i + 1) - 1; end
    parts{i} = script(starts(i):last);
    first = strtok(parts{i}, newline);
    if contains(first, '...'), first = regexprep(parts{i}(1:min(end, 400)), '\.\.\.[^\n]*\n', ' '); first = strtok(first, newline); end
    t = regexp(first, '(?:=\s*|^function\s+)([A-Za-z]\w*)\s*(?:\(|$|\r)', 'tokens', 'once');
    names{i} = t{1};
end
use = false(1, numel(parts)); text = head;
while true
    added = false;
    for i = 1:numel(parts)
        if ~use(i) && ~isempty(regexp(regexprep(text, '%[^\n]*', ''), ['\<' names{i} '\s*\('], 'once'))
            use(i) = true; added = true; text = [text newline parts{i}]; %#ok<AGROW>
        end
    end
    if ~added, break; end
end
fprintf('path_stage 에 옮긴 함수: %s\n', strjoin(names(use), ', '));
code = text;
end

function code = gate_(outs)
in = strcat(outs, '_in');
code = sprintf('function [%s] = valid_gate(valid, %s)\n%% valid 가 아닌 프레임은 NaN (필터·경로 상태도 진행하지 않음)\n', strjoin(outs, ', '), strjoin(in, ', '));
for i = 1:numel(outs), code = [code sprintf('%s = %s;\n', outs{i}, in{i})]; end %#ok<AGROW>
code = [code sprintf('if valid ~= 1\n')];
for i = 1:numel(outs), code = [code sprintf('    %s = NaN(size(%s));\n', outs{i}, in{i})]; end %#ok<AGROW>
code = [code sprintf('end\nend\n')];
end
