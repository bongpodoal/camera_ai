function make_3p5_model()
%MAKE_3P5_MODEL  lane_node_codegen.slx 를 복사해 "3.5 m 앞 기준" 판 lane_node_codegen_3p5.slx 를 만듦 (원본은 수정하지 않음)
%   바뀌는 것: 1_후처리 에서 좌우 선을 3.5 m 앞 좌표로 옮겨 후처리하고 (to_3p5m), 결과를 원래 좌표로 되돌림 (back_to_0m)
%   중앙선·경로는 되돌린 좌우 선으로 원래 좌표에서 계산함. 경로 시작점 제한을 3.5 m 앞에 걸면 방향(C1)이 크게 튀기 때문 (2026-12-09)
%   직선/곡선 판정과 신뢰도 점수 규칙은 원래 좌표 값을 그대로 씀. 원본의 설정 세트(Embedded Coder)도 그대로 따라옴
HERE = fileparts(mfilename('fullpath'));
src = 'lane_node_codegen'; m = 'lane_node_codegen_3p5';
bdclose('all');
copyfile(fullfile(HERE, [src '.slx']), fullfile(HERE, [m '.slx']), 'f');
load_system(fullfile(HERE, [m '.slx']));
g = [m '/lane_node/1_후처리'];

shiftCode = sprintf(['\nfunction q = ln_shift(p, x0)\n%% q(s) = p(s + x0) 인 3차식 계수. 되돌릴 때는 -x0\n' ...
    'q = p;\nq(1) = p(1) + p(2) * x0 + p(3) * x0 ^ 2 + p(4) * x0 ^ 3;\n' ...
    'q(2) = p(2) + 2 * p(3) * x0 + 3 * p(4) * x0 ^ 2;\nq(3) = p(3) + 3 * p(4) * x0;\nend\n']);
% ---- 경로 단계 앞에서 좌우 선을 원래 좌표로 되돌림 (lane_post 블록 안)
c = sfroot().find('-isa', 'Stateflow.EMChart', 'Path', [g '/lane_post']);
s = c.Script;
old = 'inP = struct(''left'', fo.left, ''right'', fo.right,';
new = 'inP = struct(''left'', ln_shift(fo.left, -3.5), ''right'', ln_shift(fo.right, -3.5),';
assert(numel(strfind(s, old)) == 1, '바꿀 줄을 찾지 못함: %s', old);
c.Script = [strrep(s, old, new) shiftCode];

mf_(g, 'to_3p5m', [sprintf(['function [tls, trs] = to_3p5m(tl, tr)\n%% T7 선을 3.5 m 앞 좌표로 옮김\n' ...
    'tls = ln_shift(tl, 3.5);\ntrs = ln_shift(tr, 3.5);\nend\n']) shiftCode]);
mf_(g, 'back_to_0m', [sprintf(['function [l, r] = back_to_0m(left, right)\n%% 후처리한 좌우 선을 원래 좌표로 되돌림\n' ...
    'l = ln_shift(left, -3.5);\nr = ln_shift(right, -3.5);\nend\n']) shiftCode]);

% ---- 배선: tl, tr → to_3p5m → (C0 선택기, lane_post)
delete_line(g, 'tl/1', 'tl_C0/1'); delete_line(g, 'tl/1', 'lane_post/5');
delete_line(g, 'tr/1', 'tr_C0/1'); delete_line(g, 'tr/1', 'lane_post/6');
L = @(a, b) add_line(g, a, b, 'autorouting', 'smart');
L('tl/1', 'to_3p5m/1'); L('tr/1', 'to_3p5m/2');
L('to_3p5m/1', 'tl_C0/1'); L('to_3p5m/1', 'lane_post/5');
L('to_3p5m/2', 'tr_C0/1'); L('to_3p5m/2', 'lane_post/6');
% ---- 배선: lane_post 의 좌우 선 → back_to_0m → 출력 (중앙선·경로는 이미 원래 좌표라 그대로)
names = {'left', 'right'};
for i = 1:2
    delete_line(g, sprintf('lane_post/%d', i), [names{i} '/1']);
    L(sprintf('lane_post/%d', i), sprintf('back_to_0m/%d', i));
    L(sprintf('back_to_0m/%d', i), [names{i} '/1']);
end
Simulink.BlockDiagram.arrangeSystem(g);
save_system(m);
fprintf('저장: %s\n', fullfile(HERE, [m '.slx']));
open_system(m);
end

function mf_(parent, name, code)
path = [parent '/' name];
add_block('simulink/User-Defined Functions/MATLAB Function', path);
c = sfroot().find('-isa', 'Stateflow.EMChart', 'Path', path);
c.Script = code;
end
