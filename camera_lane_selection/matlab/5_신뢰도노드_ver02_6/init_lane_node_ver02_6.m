function S = init_lane_node_ver02_6(SRC)
%INIT_LANE_NODE_VER02_6  lane_node_ver02_6.slx 가 쓰는 입력·점수표를 base 작업공간에 올림 (모델을 열거나 실행하면 자동 호출)
HERE = fileparts(mfilename('fullpath'));
if nargin < 1, SRC = 'data/recs_C0튐거절_N3.csv'; end
fn = fullfile(HERE, SRC);
opts = detectImportOptions(fn, 'Encoding', 'UTF-8', 'VariableNamingRule', 'preserve', 'Delimiter', ',');
opts = setvartype(opts, opts.VariableNames, 'double');
T = sortrows(readtable(fn, opts), 'frame');
n = height(T); t = (0:n-1)' * 0.2;
col = @(names) T{:, cellstr(names)};
poly = @(p) col(p + string(0:3));

% 노드 입력 11개: T7 출력 7개 + 후보 검출 출력 4개 (앞단과 같은 배열 모양)
names = strings(1, 32); xr = strings(1, 16);
for k = 0:7
    names(4*k + (1:4)) = "p" + k + "_" + string(0:3);
    xr(2*k + (1:2)) = "xr" + k + ["_min", "_max"];
end
vec = @(x) struct('values', x, 'dimensions', size(x, 2));
mat = @(x, r, c) struct('values', x, 'dimensions', [r c]);
in.valid = vec(T.valid == 1); in.frame = vec(T.frame); in.srcL = vec(T.srcL); in.srcR = vec(T.srcR);
in.tl = mat(reshape(poly("tl").', 1, 4, n), 1, 4); in.tr = mat(reshape(poly("tr").', 1, 4, n), 1, 4);
in.W = vec(T.W); in.nCand = vec(T.n_cand);
in.candP = mat(permute(reshape(col(names).', 4, 8, n), [2 1 3]), 8, 4);
in.candXr = mat(permute(reshape(col(xr).', 2, 8, n), [2 1 3]), 8, 2);
in.candConf = mat(reshape(col("conf" + string(0:7)).', 8, 1, n), 8, 1);
for f = string(fieldnames(in))'
    assignin('base', char("in_" + f), struct('time', t, 'signals', in.(f)));
end

% 점수표 162행 · 방향 어긋남 조건 표시
opts = delimitedTextImportOptions('NumVariables', 2, 'Encoding', 'UTF-8', 'Delimiter', ',', 'DataLines', 2, ...
    'VariableNames', {'cond', 'score'}, 'VariableTypes', {'string', 'double'});
C = readtable(fullfile(HERE, 'data', 'cond_score.csv'), opts);
V = C.score(1:158); easy = C.cond(1:158);
V([10 11 12 13]) = 80; V([14 15 16 17 30 45]) = 75;        % ver02 에서 바꾼 점수
assert(contains(easy(10), "V_H") && contains(easy(30), "(L), 1~2") && contains(easy(45), "경로 상태 2"), '점수표 행 순서가 다름');
V(startsWith(easy, "차로 폭이")) = 101;                     % ver01 폭 조건은 끔
V = [V; 95; 75; 75; 30];
easy = [easy
    "차로 폭이 3.0~3.3 m 또는 4.3~5.0 m 인 상태가 처음 생긴 1프레임째 (ver02)"
    "차로 폭이 3.0~3.3 m 또는 4.3~5.0 m 인 상태가 2프레임째부터 계속 (ver02, 시간 제한 없음)"
    "차로 폭이 3.0 m 미만 또는 5.0 m 이상인 상태가 1~2프레임째 (ver02)"
    "차로 폭이 3.0 m 미만 또는 5.0 m 이상인 상태가 3프레임째부터 계속 (ver02)"];
GEO = contains(easy, ["경로 옆 거리", "좌우 방향 차이", "경로 방향", "경로 휘어짐"]) & V < 60 ...
      & ~contains(easy, "경로 방향이 0.15 이상 0.3 미만인 상태가 11프레임째부터");
% 경로 옆 거리(125·126행)는 점수만 낮추고, 바로 Bad(방향 어긋남)로는 보내지 않음 (2026-12-11)
assert(all(startsWith(easy(125:126), "경로 옆 거리")), '점수표 행 순서가 다름');
GEO(125:126) = false;
assignin('base', 'LN_V', V);
assignin('base', 'LN_GEO', double(GEO));
assignin('base', 'LN_COND_TEXT', easy);
assignin('base', 'LN_STOP', t(end));
if nargout > 0, S.n = n; S.table = T; end
end
