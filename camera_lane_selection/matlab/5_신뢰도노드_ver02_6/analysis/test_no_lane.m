% fcn_no_lane (차선 없음 3프레임) 과 confidence_update 의 차선 없음 분기 시험: 규칙 확인 → MEX 생성 → m 과 비교
here = fileparts(mfilename('fullpath')); node = fileparts(here);
src = tempname; mkdir(src); old = cd(src); back = onCleanup(@() cd(old));
copyfile(fullfile(node, 'fcn_no_lane.m'), fullfile(src, 'no_lane_gate.m'));          % 블록 코드를 함수 이름으로
copyfile(fullfile(node, 'fcn_confidence.m'), fullfile(src, 'confidence_update.m'));
addpath(src); clear no_lane_gate confidence_update

% 표준영상의 T7 출력 순서 그대로
T = readtable(fullfile(node, 'out', 'inputs.csv'));
n = height(T); x = (1:4).';
a = zeros(n, 18); flag = false(n, 1);
for k = 1:n
    [f, l, r, c, p, ps] = no_lane_gate(T.valid(k), T.srcL(k), T.srcR(k), x, x, x, x, 1);
    flag(k) = f; a(k, :) = [f l.' r.' c.' p.' ps];
end
% 따로 계산한 기대값: 좌우 모두 1·2 가 아닌 상태가 3프레임 이상 이어지면 3번째부터
none = ~(T.valid == 1 & (ismember(T.srcL, [1 2]) | ismember(T.srcR, [1 2])));
run_ = 0; want = false(n, 1);
for k = 1:n, run_ = (run_ + 1) * none(k); want(k) = run_ >= 3; end
assert(isequal(flag, want), '판정이 기대와 다름');
assert(all(all(isnan(a(want, 2:17)))) && all(a(want, 18) == 0), '차선 없음인데 선이 남음');
assert(all(all(a(~want, 2:17) == repmat(x.', sum(~want), 4))) && all(a(~want, 18) == 1), '차선이 있는데 출력이 바뀜');
fprintf('규칙: %d프레임 중 차선 없음 %d프레임, 기대와 같음\n', n, sum(want));

% confidence_update: 차선 없음이면 mode 5, 신뢰도 59 이하
[m, cc] = confidence_update(1, 100, true, false, false, false, false); assert(m == 1 && cc == 100);
[m, cc] = confidence_update(1, 100, true, false, false, false, true);  assert(m == 5 && cc == 59);
[m, cc] = confidence_update(0, 100, false, false, false, false, true); assert(m == 5 && cc == 59);
[m, cc] = confidence_update(1, 100, true, false, false, false, false); assert(m == 1 && cc == 100);
disp('신뢰도 분기: 통과');

% MEX 생성 후 m 과 같은 입력으로 비교
codegen no_lane_gate -args {0, 0, 0, zeros(4,1), zeros(4,1), zeros(4,1), zeros(4,1), 0}
codegen confidence_update -args {0, 0, false, false, false, false, false}
clear no_lane_gate_mex
b = zeros(n, 18);
for k = 1:n
    [f, l, r, c, p, ps] = no_lane_gate_mex(T.valid(k), T.srcL(k), T.srcR(k), x, x, x, x, 1);
    b(k, :) = [f l.' r.' c.' p.' ps];
end
assert(isequaln(a, b), 'MEX 결과가 다름');
clear confidence_update confidence_update_mex
rng(1); K = 5000; d = 0;
for k = 1:K
    in = {double(rand > 0.05), randi(101) - 1, rand > 0.7, rand > 0.6, rand > 0.9, rand > 0.95, rand > 0.9};
    [m1, c1, s1] = confidence_update(in{:}); [m2, c2, s2] = confidence_update_mex(in{:});
    d = d + ~isequaln([m1 c1 s1], [m2 c2 s2]);
end
assert(d == 0, 'MEX 결과가 다름 (%d)', d);
fprintf('MEX: 차선 없음 %d프레임 · 신뢰도 %d회 모두 m 과 같음\n', n, K);
rmpath(src);
