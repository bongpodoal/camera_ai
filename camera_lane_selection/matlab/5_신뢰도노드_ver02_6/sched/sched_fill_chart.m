function [ins, outs] = sched_fill_chart(ch, part)
% SCHED_FILL_CHART  차선 필터 Stateflow 차트를 채움. 11-25 모델의 fill_arch_chart.m 에서 'Intake', 'LaneFilter' 부분을 가져온 것
%   바꾼 것: 출력 Wuse(차로 폭) 추가 (경로 단계가 씀), 샘플 시간은 상속(-1)
    ch.ActionLanguage = 'MATLAB'; ch.ChartUpdate = 'DISCRETE'; ch.SampleTime = '-1'; ch.ExecuteAtInitialization = true; ch.Decomposition = 'PARALLEL_AND';
    delete(ch.find('-isa', 'Stateflow.State')); delete(ch.find('-isa', 'Stateflow.Transition')); delete(ch.find('-isa', 'Stateflow.Junction'));
    S1 = '1'; S2 = '2'; S4 = '4';
    sig = @(varargin) reshape(varargin, 2, [])';      % 이름, 크기 쌍 -> N x 2 셀
    switch part
        case 'Intake',       ins = sig('frame', S1, 'srcL', S1, 'srcR', S1, 'tl', S4, 'tr', S4);
                             outs = sig('f', S1, 'm', S2, 'r', S2);                                 loc = {'Wk', 'Bus: SM_Wk', 'SM_Wk0'; 'inb', 'Bus: LP_In', 'LP_In0'}; par = {'Pl'};
        case 'LaneFilter',   ins = sig('f', S1, 'm', S2, 'r', S2, 'dtIn', S1, 'tl', S4, 'tr', S4, 'W', S1, 'road', S1);
                             outs = sig('left', S4, 'right', S4, 'statusL', S1, 'statusR', S1, 'scoreL', S1, 'scoreR', S1, 'dt', S1, 'vL', S1, 'vR', S1, 'Wuse', S1);
                                                                                                      loc = {'Sl', 'Bus: LP_Sl', 'LP_Sl0'; 'Wk', 'Bus: SM_Wk', 'SM_Wk0'; 'inb', 'Bus: LP_In', 'LP_In0'}; par = {'Pl'};
    end
    for i = 1:size(ins, 1), d = Stateflow.Data(ch); d.Name = ins{i, 1}; d.Scope = 'Input'; d.DataType = 'double'; d.Props.Array.Size = ins{i, 2}; end
    for i = 1:size(outs, 1), d = Stateflow.Data(ch); d.Name = outs{i, 1}; d.Scope = 'Output'; d.DataType = 'double'; d.Props.Array.Size = outs{i, 2}; end
    for i = 1:size(loc, 1), d = Stateflow.Data(ch); d.Name = loc{i, 1}; d.Scope = 'Local'; d.DataType = loc{i, 2}; d.Props.Array.Size = '1'; d.Props.Complexity = 'Off'; d.InitializeMethod = 'Parameter'; d.Props.InitialValue = loc{i, 3}; end
    for i = 1:numel(par), d = Stateflow.Data(ch); d.Name = par{i}; d.Scope = 'Parameter'; d.DataType = ['Bus: LP_' par{i}]; end
    switch part
    case 'Intake'
        leaf_(ch, 'Intake', [20 20 700 420], 'T7 입력 해석: 프레임 번호 · 차선별 측정 C0(m) · 원 상태(1 H · 2 L · 3 없음)', ...
            ['Wk = sm_work_init();\ninb = lp_in_init();\ninb.frame = frame; inb.srcL = srcL; inb.srcR = srcR;\ninb.tl = tl(:)''; inb.tr = tr(:)'';\nWk = lp_intake(Wk, inb, Pl);\nf = Wk.f;\nm = Wk.m(:);\nr = Wk.r(:);'], false);
    case 'LaneFilter'
        leaf_(ch, 'Estimation', [20 20 560 400], '차선 값 추정(시간 간격 · 이상값 방어 · C0) · 전이 조건 계산', ...
            ['Wk = sm_work_init(); Wk.active = true;\nWk.f = f; Wk.m = m(:)''; Wk.r = r(:)'';\ninb = lp_in_init();\ninb.frame = f; inb.dtIn = dtIn; inb.tl = tl(:)''; inb.tr = tr(:)''; inb.W = W; inb.road = road;\n' ...
             '[Sl, Wk] = lp_timebase(Sl, Wk, inb, Pl);\n[Sl, Wk] = lp_outlier(Sl, Wk, Pl);\nWk = lp_estimate(Sl, Wk, inb, Pl);\nWk = sm_lane_conditions(Sl, Wk, Pl);'], false);
        lt = box_(ch, 'LaneTracking', [620 20 2440 840], '차선 추적 상태 머신 (왼쪽 / 오른쪽)');
        lane_machine_(lt, 'LeftLane', [650 80 1170 740], 1, 'Wk.isLost(1)', 'Wk.isH(1)', 'Wk.isL(1)', 'Wk.isVH(1)', 'Wk.isVL(1)');
        lane_machine_(lt, 'RightLane', [1860 80 1170 740], 2, 'Wk.isLost(2)', 'Wk.isH(2)', 'Wk.isL(2)', 'Wk.isVH(2)', 'Wk.isVL(2)');
        leaf_(ch, 'LaneOutput', [20 900 560 360], '기억 갱신(W · v · 회복) · C1~C3 모양 필터 · 좌/우 출력', '[Sl, Wk] = sm_lane_memory(Sl, Wk, inb, Pl);', false);
        leaf_(ch, 'Pack', [20 1300 560 480], '출력 정리', 'left = Wk.left(:);\nright = Wk.right(:);\nstatusL = Wk.newSt(1);\nstatusR = Wk.newSt(2);\nscoreL = Wk.scoreL;\nscoreR = Wk.scoreR;\ndt = Wk.dt;\nvL = double(Wk.vL);\nvR = double(Wk.vR);\nWuse = Wk.Wuse;', false);
    end
end

% ===================================================================== 도우미
function s = box_(par, name, pos, comment, action)                           % 묶음 상태 (action 이 있으면 매 프레임 처음 실행하는 du 동작)
    s = Stateflow.State(par); s.Name = name; s.Position = pos; s.Decomposition = 'PARALLEL_AND'; s.LabelString = sprintf('%s\n%% %s', name, comment);
    if nargin > 4, s.LabelString = sprintf('%s\ndu:\n%s', s.LabelString, strrep(action, '\n', newline)); end
end
function s = leaf_(par, name, pos, comment, action, both)                    % 동작 상태 (both = true 면 진입(en)과 매 프레임(du) 모두 같은 동작)
    s = Stateflow.State(par); s.Name = name; s.Position = pos; s.Decomposition = 'EXCLUSIVE_OR'; a = strrep(action, '\n', newline);
    en = '';                                                                  % 차트 시작 때 한 번 실행하는 상태 초기화 (NaN 이 든 구조체를 초기값 매개변수로 두지 않기 위해)
    if strcmp(name, 'Estimation'), en = 'Sl = lane_filter_init_cg();'; end
    if both, s.LabelString = sprintf('%s\n%% %s\nen:\n%s\ndu:\n%s', name, comment, a, a);
    elseif ~isempty(en), s.LabelString = sprintf('%s\n%% %s\nen:\n%s\ndu:\n%s', name, comment, en, a);
    else, s.LabelString = sprintf('%s\n%% %s\ndu:\n%s', name, comment, a); end
end
function t = tr_(par, src, dst, label, c1, c2)                                % 전이: [조건]
    t = Stateflow.Transition(par); t.Source = src; t.Destination = dst; t.LabelString = label; t.SourceOClock = c1; t.DestinationOClock = c2;
end
function default_(par, dst)                                                   % 기본 전이: 끝점 3개를 모두 지정해야 중첩 머신 안에 제대로 붙음
    d = Stateflow.Transition(par); d.Destination = dst; x = dst.Position; top = x(2) - 45; d.DestinationOClock = 0;
    d.DestinationEndpoint = [x(1) + x(3) / 2, x(2)]; d.SourceEndpoint = [x(1) + x(3) / 2, top]; d.MidPoint = [x(1) + x(3) / 2, (x(2) + top) / 2];
end

function lane_machine_(par, name, pos, s, cLost, cH, cL, cVH, cVL)
    p = Stateflow.State(par); p.Name = name; p.Position = pos; p.Decomposition = 'EXCLUSIVE_OR';
    side = {'왼쪽', '오른쪽'}; p.LabelString = sprintf('%s\n%% %s 차선: 지금 이 차선을 어떻게 쓰고 있는가 (statusL/R)', name, side{s}); pos = p.Position;
    act = @(c) sprintf('Wk = sm_lane_apply(Sl, Wk, Pl, %d, %d);', s, c);
    x0 = pos(1); y0 = pos(2);
    Lost = leaf_(p, 'Lost', [x0 + 40 y0 + 300 230 150], 'X · 차선 없음 (C0 = NaN, 점수 0)', act(0), true);
    Tr = Stateflow.State(p); Tr.Name = 'Tracking'; Tr.Position = [x0 + 380 y0 + 90 740 600]; Tr.Decomposition = 'EXCLUSIVE_OR'; Tr.LabelString = 'Tracking\n% 차선 값이 있음 (보이는 정도에 따라 4가지)'; Tr.LabelString = sprintf('Tracking\n%% 차선 값이 있음 (보이는 정도에 따라 4가지)');
    tp = Tr.Position; sw = 270; sh = 170;
    Det = leaf_(Tr, 'Detected', [tp(1) + 40 tp(2) + 100 sw sh], 'H · 실제 검출 차선을 따라감', act(1), true);
    VH = leaf_(Tr, 'VirtualHigh', [tp(1) + tp(3) - 40 - sw tp(2) + 100 sw sh], 'V_H · 반대쪽 H 로 만든 가상 차선(높은 신뢰)', act(3), true);
    Coa = leaf_(Tr, 'Coasting', [tp(1) + 40 tp(2) + tp(4) - 40 - sh sw sh], 'L · 약한 검출/예측(coast)을 따라감', act(2), true);
    VL = leaf_(Tr, 'VirtualLow', [tp(1) + tp(3) - 40 - sw tp(2) + tp(4) - 40 - sh sw sh], 'V_L · 가상(낮은 신뢰)/값 없음, 직전 값 유지', act(4), true);
    default_(p, Lost);
    tr_(p, Lost, Det, ['[' cH ']'], 3, 9); tr_(p, Lost, VH, ['[' cVH ']'], 2, 10);        % 차선이 생김
    tr_(p, Tr, Lost, ['[' cLost ']'], 9, 3);                                              % 값이 없거나 안 보인 시간 > MaxHold
    tr_(p, Det, VH, ['[' cVH ']'], 2, 10); tr_(p, VH, Det, ['[' cH ']'], 8, 4);          % Tracking 안: 조건이 맞는 상태로 이동
    tr_(p, Coa, VL, ['[' cVL ']'], 2, 10); tr_(p, VL, Coa, ['[' cL ']'], 8, 4);
    tr_(p, Det, Coa, ['[' cL ']'], 5, 1); tr_(p, Coa, Det, ['[' cH ']'], 11, 7);
    tr_(p, VH, VL, ['[' cVL ']'], 5, 1); tr_(p, VL, VH, ['[' cVH ']'], 11, 7);
    tr_(p, Det, VL, ['[' cVL ']'], 4, 11); tr_(p, VL, Det, ['[' cH ']'], 10, 5);
    tr_(p, VH, Coa, ['[' cL ']'], 7, 2); tr_(p, Coa, VH, ['[' cVH ']'], 1, 8);
end
