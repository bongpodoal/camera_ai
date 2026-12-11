function [A, code] = node_replay(x0, predFirst, opt)
%NODE_REPLAY  lane_node_codegen_3p5.slx 안의 코드를 꺼내 표준영상(out/inputs.csv)을 한 프레임씩 계산. 모델은 고치지 않음
%   x0        : 몇 m 앞 좌표에서 후처리하는가. 0 이면 좌우 선을 옮기지 않음 (= 현재 판)
%   predFirst : true 면 시험 규칙 — T7 추정선(출처 2)이 있고 직전에 선이 있었으면 가상선(V_H)보다 추정선을 먼저 씀
%   A         : 모델 출력 15개 (left right center path path_state state confidence score_raw transition cond_row geo lc rej_l rej_r road_mode)
%   code      : 계산에 쓴 코드 전체 (캐시 확인용)
%   opt       : 판정 기준 시험용. opt.score = 점수 코드에서 바꿀 {옛 줄, 새 줄} 목록 · opt.geoOff = 방향 어긋남(바로 Bad)에서 뺄 점수표 행
%               opt.past = 보일 때(H · V_H) 과거 비중 시험: .c0 = [직선 곡선] · .shape = [직선 C1 C2 C3; 곡선 C1 C2 C3] (직선·곡선은 노드의 road_mode)
if nargin < 2, predFirst = false; end
if nargin < 3, opt = struct('score', {cell(0, 2)}, 'geoOff', []); end
HERE = fileparts(mfilename('fullpath')); H = fileparts(HERE);
addpath(H);
% ---- 모델 안의 코드를 임시 폴더에 꺼냄
gen = tempname; mkdir(gen);                                  % 호출마다 새 폴더 (규칙이 섞이지 않게)
ps_ = regexp(path, pathsep, 'split');
for k = 1:numel(ps_), if startsWith(ps_{k}, tempdir) && isfile(fullfile(ps_{k}, 'ln_x0.m')), rmpath(ps_{k}); end, end
m = 'lane_node_codegen_3p5';
load_system(fullfile(H, [m '.slx']));
n1 = [m '/lane_node/1_후처리/']; n2 = [m '/lane_node/2_신뢰도점수/'];
blocks = {[m '/lane_node/input_adapter'], [n1 'road_mode_judge'], [n1 'to_3p5m'], [n1 'C0_jump_reject'], ...
    [n1 'lane_post'], [n1 'back_to_0m'], [n2 'signals_and_score'], [n2 'confidence_update'], [m '/lane_node/no_lane_gate']};
nShift = 0; code = '';
for i = 1:numel(blocks)
    c = sfroot().find('-isa', 'Stateflow.EMChart', 'Path', blocks{i});
    assert(numel(c) == 1, '블록을 찾지 못함: %s', blocks{i});
    s = c.Script;
    nShift = nShift + numel(regexp(s, 'ln_shift\([\w.]+, -?3\.5\)'));
    s = regexprep(s, 'ln_shift\(([\w.]+), (-?)3\.5\)', 'ln_shift($1, $2ln_x0())');
    if predFirst && endsWith(blocks{i}, 'lane_post'), s = pred_first(s); end
    if isfield(opt, 'past') && endsWith(blocks{i}, 'lane_post')
        s = strrep(s, char(13), '');
        assert(numel(strfind(s, 'a = 1 - w;')) == 1 && numel(strfind(s, 'ak = P.ShapePastVisible(k);')) == 1, '바꿀 줄을 찾지 못함');
        s = strrep(strrep(s, 'a = 1 - w;', 'a = ln_past(0);'), 'ak = P.ShapePastVisible(k);', 'ak = ln_past(k);');
    end
    if endsWith(blocks{i}, 'signals_and_score')
        for k = 1:size(opt.score, 1)
            assert(numel(strfind(s, opt.score{k, 1})) == 1, '바꿀 줄을 찾지 못함: %s', opt.score{k, 1});
            s = strrep(s, opt.score{k, 1}, opt.score{k, 2});
        end
    end
    tok = regexp(s, 'function\s+(?:\[[^\]]*\]|\w+)\s*=\s*(?:\.\.\.\s*)?(\w+)\s*\(', 'tokens', 'once');
    s = strrep(s, 'q = p;', 'q = p; if x0 == 0, return, end');
    write_text(fullfile(gen, [tok{1} '.m']), s);
    code = [code s]; %#ok<AGROW>
end
assert(nShift == 6, '3.5 를 바꾼 곳이 6곳이 아님: %d', nShift);
if isfield(opt, 'past')
    global LN_PAST LN_ROAD %#ok<GVMIS,TLEV>
    LN_PAST = [opt.past.c0(:) opt.past.shape]; LN_ROAD = 0;      % 행: 직선 · 곡선, 열: C0 C1 C2 C3
    write_text(fullfile(gen, 'ln_past.m'), sprintf('function a = ln_past(k)\nglobal LN_PAST LN_ROAD\na = LN_PAST(1 + (LN_ROAD == 1), k + 1);\nend\n'));
end
write_text(fullfile(gen, 'ln_x0.m'), sprintf('function v = ln_x0()\nglobal LN_X0\nv = LN_X0;\nend\n'));
close_system(m, 0);
addpath(gen); rehash;


init_lane_node_ver02_6('out/inputs.csv');
LN_V = evalin('base', 'LN_V'); LN_GEO = evalin('base', 'LN_GEO');
LN_GEO(opt.geoOff) = 0;
I = read_inputs(fullfile(H, 'out', 'inputs.csv'));
A = run_one(x0, I, LN_V, LN_GEO);
end

function s = pred_first(s)
% 좌우 선 고르는 순서만 바꿈: (지금) 가상선 V_H > 추정선 L > V_L   →   (시험) 추정선 L(직전 선이 있을 때) > V_H > L > V_L
s = strrep(s, char(13), '');
old = 'if (isG1(q) || (~seen && r(q) == 1)) && ~isnan(xnew(q))';
assert(numel(strfind(s, old)) == 1, '바꿀 줄을 찾지 못함');
new = ['if r(s) == 2 && st(s) ~= 0' newline '                cur(s) = m(s);  ty(s) = 2;' newline '            elseif (isG1(q) || (~seen && r(q) == 1)) && ~isnan(xnew(q))'];
s = strrep(s, old, new);
end

function R = run_one(x0, I, LN_V, LN_GEO)
global LN_X0 LN_ROAD
clear road_mode_judge c0_jump_reject lane_post signals_and_score confidence_update no_lane_gate
clear lane_road_mode_step lane_post_entry
clear functions %#ok<CLFUNC>
LN_X0 = x0;
N = numel(I.frame);
R = cell(1, 15);
for i = 1:4, R{i} = NaN(N, 4); end
for i = 5:15, R{i} = NaN(N, 1); end
S = struct('state', 0, 'tr', 0, 'dn', 0, 'up', 0, 'inN', 0);
for n = 1:N
    [valid, tl, tr, cp, xr, cf] = input_adapter(I.valid(n), I.tl(n, :).', I.tr(n, :).', I.candP(:, :, n), I.candXr(:, :, n), I.candConf(:, n));
    frame = I.frame(n); srcL = I.srcL(n); srcR = I.srcR(n); W = I.W(n);
    road = road_mode_judge(valid, srcL, srcR, tl, tr);
    LN_ROAD = road;
    [tls, trs] = to_3p5m(tl, tr);
    [sl, sr, rejl, rejr] = c0_jump_reject(valid, srcL, srcR, tls(1), trs(1), road);
    [left, right, stl, str_, scl, scr, center, path, pstate, slewed, c0lim] = lane_post(valid, frame, sl, sr, tls, trs, W);
    [left, right] = back_to_0m(left, right);
    [noLane, lo, ro, co, po, pso] = no_lane_gate(valid, srcL, srcR, left, right, center, path, pstate);
    [raw, row, hh, oneh, geo, lc] = signals_and_score(frame, valid, srcL, srcR, W, I.nCand(n), cp, xr, cf, ...
        left, right, stl, str_, scl, scr, center, path, pstate, slewed, c0lim, LN_V, LN_GEO);
    [mode, conf, miss] = confidence_update(valid, raw, hh, oneh, geo, lc, noLane);
    S = chart_step(S, double(mode), double(conf), double(miss), n == 1);
    R{1}(n, :) = lo; R{2}(n, :) = ro; R{3}(n, :) = co; R{4}(n, :) = po;
    v = {pso, S.state, conf, raw, S.tr, row, geo, lc, rejl, rejr, road};
    for i = 1:11, R{4 + i}(n) = double(v{i}); end
end
end

function S = chart_step(S, mode, c, miss, first)
% build_lane_node_ver02_6.m 의 make_chart 와 같은 규칙. state 1 Good · 2 Normal · 3 Bad
if first
    if mode == 2, S.tr = 8; S = enter(S, 3, mode, c);
    elseif mode == 3, S.tr = 7; S = enter(S, 3, mode, c);
    elseif mode == 5, S.tr = 9; S = enter(S, 3, mode, c);
    else, S.tr = 0; S = enter(S, 1, mode, c);
    end
    return
end
if S.state ~= 3   % Camera (Good·Normal) 밖으로 나가는 전이가 먼저
    if mode == 5, S.tr = 9; S = enter(S, 3, mode, c); return, end
    if mode == 0 && miss >= 2, S.tr = 6; S = enter(S, 3, mode, c); return, end
    if mode == 2, S.tr = 8; S = enter(S, 3, mode, c); return, end
    if mode == 3, S.tr = 7; S = enter(S, 3, mode, c); return, end
end
switch S.state
    case 1
        if mode == 4 && c < 85 && S.dn >= 1, S.tr = 1; S = enter(S, 2, mode, c); return, end
        S.tr = 0; S.dn = (S.dn + 1) * double(mode == 4 && c < 85);
    case 2
        if mode == 1, S.tr = 5; S = enter(S, 1, mode, c); return, end
        if mode == 4 && c < 60 && S.dn >= 2 && S.inN >= 2, S.tr = 2; S = enter(S, 3, mode, c); return, end
        if mode == 4 && c >= 95 && S.up >= 4, S.tr = 4; S = enter(S, 1, mode, c); return, end
        S.tr = 0; S.inN = S.inN + double(mode == 4);
        S.dn = (S.dn + 1) * double(mode == 4 && c < 60);
        S.up = (S.up + 1) * double(mode == 4 && c >= 95);
    case 3
        if mode == 1, S.tr = 5; S = enter(S, 1, mode, c); return, end
        if mode == 4 && c >= 75 && S.up >= 4, S.tr = 3; S = enter(S, 2, mode, c); return, end
        S.tr = 0; S.up = (S.up + 1) * double(mode == 4 && c >= 75);
end
end

function S = enter(S, to, mode, c)
S.state = to;
if to == 1, S.dn = double(mode == 4 && c < 85);
elseif to == 2, S.dn = 0; S.up = 0; S.inN = 0;
else, S.up = 0;
end
end

function I = read_inputs(fn)
T = sortrows(readtable(fn, 'Encoding', 'UTF-8'), 'frame');
N = height(T); col = @(p) T{:, cellstr(p)};
P = zeros(8, 4, N); X = zeros(8, 2, N); C = zeros(8, N);
for k = 0:7
    P(k+1, :, :) = col("p" + k + "_" + (0:3)).'; X(k+1, :, :) = col("xr" + k + ["_min" "_max"]).'; C(k+1, :) = T.("conf" + k).';
end
I = struct('valid', double(T.valid == 1), 'frame', T.frame, 'srcL', T.srcL, 'srcR', T.srcR, ...
    'tl', col("tl" + (0:3)), 'tr', col("tr" + (0:3)), 'W', T.W, 'nCand', T.n_cand, 'candP', P, 'candXr', X, 'candConf', C);
end

function write_text(f, s)
fid = fopen(f, 'w', 'n', 'UTF-8'); fwrite(fid, s, 'char'); fclose(fid);
end
