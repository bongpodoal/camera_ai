function [valid, frame, srcL, srcR, tl, tr, W] = lane_std_core(frameIn, nCand, candP, candXr, candConf, dtIn, speed, yaw)
%#codegen
% 최신화: 2026-12-11 00:11 — 대칭 가상선 폭 상한 W+0.5 m (VMinCap) — 4714~ 폭 4.3~5.2 m 벌어짐 제거
% LANE_STD_CORE  차선 STD(상태 머신) — Simulink/C 코드 생성용 코어. lane_std_beta2 (선정 + LinConf + 실시간 MinRun) 를 고정 크기·문자열/Map/cell 없이 다시 쓴 것.
%
%   한 프레임이 들어올 때마다 한 번 호출(샘플 시간 = 프레임 간격). 상태는 persistent 로 유지.
%   INPUT : frameIn    프레임 순번 (1×1)
%           nCand      이 프레임의 후보 차선 개수 (0~8)
%           candP      8×4  후보 다항식 [a0 a1 a2 a3] (Y = a0 + a1 X + a2 X² + a3 X³, X 전방 · Y 좌측, m). nCand 행까지만 사용
%           candXr     8×2  후보 X 범위 [xmin xmax]
%           candConf   8×1  후보 신뢰도
%           dtIn       프레임 간격(초). NaN 또는 ≤0 이면 1/FPS(0.2 s)
%           speed      자차 속도(m/s). NaN 이면 1.0
%           yaw        헤딩(도, 좌회전 +). 직전 호출과의 차이를 프레임 사이 회전량으로 씀. NaN 이면 변화 0
%   OUTPUT: valid      출력이 유효한가 (MinRun 때문에 처음 2번 호출 동안은 false)
%           frame      출력 프레임 순번 (입력보다 2프레임 앞선 프레임: 확정이 늦음)
%           srcL/srcR  1 실제 검출(measured/fused) · 2 추정(predicted) · 0 그 외(virtual·없음)
%           tl/tr      왼쪽/오른쪽 차선 다항식 [a0 a1 a2 a3] (없으면 NaN)
%           W          차로 폭 (m)
%   a0 변화 제한(11-25 추가): 후보에서 잡은 선의 a0 가 기존 선보다 A0Gate(20%) 넘게 바뀌면 오감지로 보고 기존 선 유지(출력 src 2), 최대 A0HoldMax 프레임 연속
%   예측 유지(11-25 변경): 후보가 하나도 없으면 이전 차선을 그대로 최대 10프레임(2 s) 유지
%   가상선(11-25 단순화): 한쪽 소실 시 반대쪽 선 모양 그대로 + a0 만 이전 차로 폭만큼 이동
%   가상선 조건(11-25): 가상선 a0 가 그쪽 마지막 실측 선(mL·mR)보다 10% 넘게 다르면 그 실측 선 유지, 처음 50프레임 제외
%   실측 선 변화 제한(11-25 변경): a0 가 직전 선과 1 m 이상 다르면 직전 선 유지(최대 5프레임 = 1 s), 1 s 넘게 계속되면 새 선 인정
%   a0 범위 검사(11-25): 실측 선 a0 가 왼쪽 0~4 m · 오른쪽 −4~0 m 밖이면 1 s 대기(이전 선 → 가상선 → 없음), 1 s 넘게 계속되면 인정
%   12-06 수정(라인 셀렉션 오류, 원본 ../00_백업_원본/m파일/lane_std_core.m):
%     수정 2: 직전 선이 가상선에서 이어진 것(실측 근거 없음)이면 신뢰도 ≥ 0.25 · 길이 ≥ 3 m 실측 후보는 a0 변화 제한(0.5 m) 없이 받음 (2502~2535 오른쪽 가짜 −1.3 m 고착)
%     수정 3: 신뢰도 < 0.15 또는 길이 < 2 m 후보는 버림 (짧고 약한 조각을 실측 H 로 받아 C0 가 튀던 것)
%   12-06 v2 (피드백 2, 수정1 위에 추가, 수정1 파일 ../00_백업/m파일_수정1):
%     두 선 모두 실측 아님(예측·가상) 상태는 최대 5프레임(1 s), 넘으면 차선 없음
%     방안 4: 실측 뒤 5프레임 안에 놓친 쪽은 가상선 대신 자기 선 예측 유지 · a0 유지 횟수 초기화 안 함 · 가상선 a0 이동 프레임당 0.1 m
%     방안 5: 차로 폭 = 양쪽 믿을 만한 실측의 최근 20개 중앙값 · 방안 6: 짝 선 폭이 학습 폭과 0.6 m 넘게 다르면 짝으로 안 씀
%     평행: 한쪽이 옛 선·유지 선(내부 src 4)이고 반대쪽이 실측이면 a0 만 남기고 기울기·곡률은 반대쪽 실측 선을 따름 (12-06, 77.6~79 s 피드백)
%     옛 선 제한: 가상선 대신 마지막 실측 선을 쓰는 규칙(vgate_)은 그 쪽 실측 뒤 1 s(OldMax 5프레임) 안일 때만, 단 가상선이 차 중심 1.2 m 안쪽이고 옛 선이 바깥이면 옛 선 (12-06)
%     방안 7(곡선·10 m)은 넣었다가 되돌림 (12-06, 사용자 지시) → 00_백업/수정2_방안7포함
%   제한(문서): 선정 방식은 nearest + AxisSingle + 가상선 prev 로 고정. 프레임 번호가 끊기면 대기 중이던 프레임(최대 2개)은 출력 없이 버리고 초기화.
%   12-07 변경 (바탕화면 시험판 lane_std_trial.m 을 그대로 옮김, 실차·GitHub 미반영):
%     (1) 후보 우선: A0Abs·RangeMax = 1e6 (a0 변화 제한·a0 범위 검사 사실상 끔)
%     (2) 평행 규칙(src 4 가 반대쪽 모양 따름) 끔
%     (3) 차로 폭 W: 양쪽 실측 5프레임 이상 연속이면 최근 5프레임 평균
%     (4) 짝 조건: 간격 상한(WidthMax)·기억 폭 차이(WTol) 삭제, 하한 2.0 m 유지
%     (5) 가상선 = 반대편 선의 완전한 평행 이동 (a0 = 반대편 a0 ± W, a1~a3 = 반대편), VRate 끔
%     (6) 약한 후보: 신뢰도 < 0.25 (WeakConf) 또는 길이 < 2.5 m (WeakSpan) 버림
%     (7) 좌우 평행 검사: 둘 다 실측인데 X = 4.5 m 각도 차 > 15도 (ParAng) 면 더 달라진 쪽을 가상선으로
%     (8) 출력 제한: |a0| > 2.75 m (OutMax) 선은 출력 안 함
%     (9) 가상선에서 이어진 선은 추정 유지(src 4)여도 가상선(점선)으로 둠
%     (10) 폭 초기화: W 가 100프레임(WReset, 20 s) 넘게 갱신되지 않으면 초기값 Wnom 으로 되돌림. Wnom 3.5 → 3.0 m (12-07, 시작 폭도 같음)
%   12-08 변경 (분석_20261208 보강안 2~5, 교수님 지시로 1번 '후보 2차 제한' 은 제외):
%     (11) 카메라 피치 2.4 → 0.6도 (lane_cand) · (12) WeakConf 0.25 → 0.2
%     (13) 추적 게이트: 직전 실측 자기 선 예측과 평균 0.3 m(TGate) 안이면 약한 후보(신뢰도 ≥ 0.12, 길이 ≥ 1.5 m)도 받음
%     (14) X = 3 m 각도 12도(MaxAng) 넘는 후보 버림(추적 선 포함) · 차 밑 |Y(3 m)| < 0.9 m(MinOff) 후보 버림(추적 선 제외)
%   12-08 v2 (적용영상 검토 4-4 의 1~3, v1 백업 ../00_백업/20261208_v1_보강2-5):
%     (15) 가상선 하한: |a0| < 0.9 m(VMin) 또는 반대편이면 반대편 실측 선과 대칭 위치로
%     (16) [12-10 B안] 가상선 하한 이력: 직전 프레임에 대칭을 썼으면 기준 VMin + VMinHys(0.5 m) 까지 대칭 유지
%     (19) [12-11] 대칭 가상선 폭 상한: 대칭으로 그린 두 선 간격(X = 3 m)이 W + VMinCap(0.5 m) 넘으면 그 폭으로 제한 (차가 한쪽에 붙어 갈 때 폭 4.3~5.2 m 로 벌어지던 것, 4714~4809)
%     (18) [12-10] 추적 게이트 각도: 예측선과 X = 3 m 각도 차 ≤ TGAng(10도)
%     (17) [12-10 1안] 대칭 위치를 X = VMinX(3 m) 에서 맞춤 (a0 는 늘여 그린 값이라 곡률 잡음에 흔들림 → 대칭 가상선이 두 배로 흔들리던 것, 4064~4150)
%     (16) 각도 > 8도(AngSoft) 후보는 직전 자기 선과 각도 차 ≤ 8도(AngDiff) 일 때만 · (17) 유지 선도 각도 12도 검사(HoldAng) — 16·17 은 시험 후 끔 (설정값으로 켬)
%   위의 11-25 · 12-06 설명 중 (1)~(9) 와 다른 값은 옛 문구. 상세: ~/Desktop/state_node_셀렉션_로직_정리.txt 8절
    NMAX = 8; MAXQ = 3; MAXH = 8; cfg = cfg_();
    persistent lv yawPrev
    if isempty(lv), lv = lv0_(cfg); yawPrev = NaN; end
    valid = false; frame = NaN; srcL = 0; srcR = 0; tl = nan(1, 4); tr = nan(1, 4); W = NaN;

    % ---- 입력 정리 ----
    nC = 0; if isfinite(nCand), nC = min(max(floor(nCand), 0), NMAX); end
    cands = repmat(ln0_(), NMAX, 1);
    for q = 1:nC, cands(q) = mkln_(candP(q, :), candXr(q, :), candConf(q), q); end
    dt = 1 / cfg.FPS; if isfinite(dtIn) && dtIn > 0, dt = dtIn; end
    vEgo = cfg.Speed; if isfinite(speed), vEgo = speed; end
    dpsi = 0; if isfinite(yaw), if isfinite(yawPrev), dpsi = wrap180_(yaw - yawPrev) * pi / 180; end, yawPrev = yaw; end

    % ---- 프레임 번호가 끊기면 대기 프레임 버리고 초기화 ----
    last = -inf; if lv.qn > 0, last = lv.Q(lv.qn).frame; elseif isfinite(lv.prevFr), last = lv.prevFr; end
    if isfinite(last) && (isnan(frameIn) || frameIn - last ~= 1), lv.qn = 0; lv.hn = 0; Wk = lv.Sc.W; lv.Sc = S0_(cfg); lv.Sc.W = Wk; end

    % ---- 대기열에 넣기 ----
    lv.qn = lv.qn + 1; lv.Q(lv.qn).C = cands; lv.Q(lv.qn).nC = nC; lv.Q(lv.qn).frame = frameIn; lv.Q(lv.qn).dt = dt; lv.Q(lv.qn).v = vEgo; lv.Q(lv.qn).dpsi = dpsi;

    % ---- 앞으로 MinRun-1 프레임을 볼 수 있으면 맨 앞 프레임 확정 ----
    D = max(0, cfg.MinRun - 1);
    if lv.qn >= D + 1
        n = lv.qn; S = lv.Sc; pf = lv.prevFr; R = repmat(res0_(cfg), MAXQ, 1); realL = false(1, MAXQ); realR = false(1, MAXQ); frames = zeros(1, MAXQ); S1 = S;
        for i = 1:n                                                                  % 확정 상태에서 대기열 가(假)계산
            [R(i), S] = frame_(lv.Q(i).C, lv.Q(i).nC, lv.Q(i).frame, S, pf, lv.Q(i).dt, lv.Q(i).v, lv.Q(i).dpsi, 0, 0, cfg); pf = lv.Q(i).frame; frames(i) = pf;
            if i == 1, S1 = S; end
            realL(i) = R(i).srcL == 1 || R(i).srcL == 2; realR(i) = R(i).srcR == 1 || R(i).srcR == 2;
        end
        [dropL, dropR] = minrun_(frames, realL, realR, n, lv.hf, lv.hr, lv.hn, cfg.MinRun);
        res = R(1); f = frames(1);
        if dropL || dropR                                                            % 짧은 검출 버리고 그 프레임만 다시 계산
            exL = 0; exR = 0; if dropL, exL = R(1).lid; end, if dropR, exR = R(1).rid; end
            [res, S1] = frame_(lv.Q(1).C, lv.Q(1).nC, f, lv.Sc, lv.prevFr, lv.Q(1).dt, lv.Q(1).v, lv.Q(1).dpsi, exL, exR, cfg);
        end
        lv.Sc = S1; lv.prevFr = f;
        if lv.hn < MAXH, lv.hn = lv.hn + 1; else, lv.hf(1:MAXH - 1) = lv.hf(2:MAXH); lv.hr(1:MAXH - 1, :) = lv.hr(2:MAXH, :); end
        lv.hf(lv.hn) = f; lv.hr(lv.hn, :) = [realL(1) realR(1)];
        for i = 1:n - 1, lv.Q(i) = lv.Q(i + 1); end
        lv.qn = n - 1;
        % ---- 출력 ----
        valid = true; frame = f; srcL = srcnum_(res.srcL); srcR = srcnum_(res.srcR); W = res.W;
        if res.L.v, tl = res.L.p; end, if res.R.v, tr = res.R.p; end
        if abs(tl(1)) > cfg.OutMax, tl = nan(1, 4); srcL = 0; end   % [시험 12-07] 출력 제한: |a0| > OutMax(2.75 m) 선은 출력 안 함 (내부 추적 상태는 그대로)
        if abs(tr(1)) > cfg.OutMax, tr = nan(1, 4); srcR = 0; end
    end
end

% ================================================================ 설정 (상수)
function cfg = cfg_()
    cfg = struct('FPS', 5, 'Speed', 1.0, 'Alpha', 0.7, 'Gate', 0.6, 'MaxCoast', 25, 'LinConf', 0.35, 'AxisX', 6, 'WidthMin', 2.5, 'WidthMax', 5.0, 'Wnom', 3.0, ...
        'HoldMax', 10, 'SlopeBlend', 0.8, 'GapTol', 0.3, 'MinRun', 1, ...
        'A0Gate', 0, 'A1Gate', 0, 'A0Abs', 1e6, 'A0HoldMax', 10, ...  실측 선 변화 제한(11-25): a0 가 직전 선과 0.5 m 이상(11-25 에 1 → 0.5) 다르면 직전 선 유지, 0.5 m 이상 차이가 10프레임(2 s, 11-25 에 1 → 2 s) 넘게 계속되면 새 선 인정 (A0Gate·A1Gate = 0 끔)
        'VGate', 0.1, 'GateWarm', 50, 'RangeMax', 1e6, 'RangeHold', 5, ...
        'WeakConf', 0.2, 'WeakSpan', 2.5, 'TGate', 0.3, 'TGConf', 0.12, 'TGSpan', 1.5, 'TGAng', 10, 'MaxAng', 12, 'MinOff', 0.9, 'VMin', 0.9, 'VMinHys', 0.5, 'VMinX', 3, 'VMinCap', 0.5, 'AngDiff', inf, 'AngSoft', 8, 'HoldAng', 0, ...   (12-08 v2) VMin: 가상선 하한 · AngDiff·AngSoft: 각도 > AngSoft 후보는 직전 자기 선과 각도 차 ≤ AngDiff (inf = 끔, 시험값 8) · HoldAng: 유지 선도 MaxAng 검사 (0 = 끔, 시험값 1) — 2·3 은 시험 결과 효과 없어 끔 (분석_20261208/5_보강1-3_결과.md) · (12-08) WeakConf 0.25 → 0.2 · TGate·TGConf·TGSpan: 추적 게이트 · MaxAng: X = 3 m 각도 제한(도) · MinOff: 차 밑(|Y(3 m)| < 0.9 m) 제외
        'StrongConf', 0.25, 'StrongSpan', 3.0, ...
        'BothMax', 5, 'HoldOwnN', 5, 'VRate', 0.1, 'WConf', 0.2, 'WSpan', 2.5, 'WMinN', 5, 'WTol', 0.6, 'OldMax', 5, 'VMinOff', 1.2, 'ParAng', 15, 'OutMax', 2.75, 'WReset', 100);   % (12-06 v2) BothMax: 두 선 모두 실측 아님 최대 5프레임(1 s) · HoldOwnN: 실측 뒤 5프레임 안이면 가상선 대신 자기 선 예측 · VRate: 가상선 a0 프레임당 최대 이동(m) · WConf·WSpan·WMinN: 폭 학습 조건·최소 개수 · WTol: 짝 선 폭 허용차(m) · OldMax: 마지막 실측 선(옛 선)은 실측 뒤 이 프레임 수(5 = 1 s) 안일 때만 가상선 대신 씀 · VMinOff: 단, 가상선이 차 중심 1.2 m 안쪽이고 옛 선은 바깥이면 오래돼도 옛 선   % (12-06 수정 3) 신뢰도 < WeakConf 또는 길이 < WeakSpan 후보는 버림 · (12-06 수정 2) 가상선에서 이어진 선이면 신뢰도 ≥ StrongConf · 길이 ≥ StrongSpan 실측 후보는 a0 변화 제한 없이 받음   % RangeMax·RangeHold(11-25): 실측 선 a0 가 왼쪽 0~3 m · 오른쪽 −3~0 m(11-25 에 4 → 3) 밖이면 5프레임(1 s) 대기, 그 뒤에도 밖이면 인정   % 가상선 조건(11-25): 가상선 a0 가 마지막 실측 선보다 10% 넘게 다르면 그 실측 선 유지(횟수 제한 없음), 시작·초기화 후 처음 50프레임은 검사 안 함   % 실측 선 변화 제한(11-25 변경): 직전 선과 a0 가 A0Abs 1 m 이상 다르면 직전 선 유지, 1 m 이상 차이가 A0HoldMax 5프레임(1 s) 넘게 계속되면 새 선 인정 (A0Gate·A1Gate = 0 끔)
end
function n = srcnum_(s), if s == 1 || s == 2, n = 1; elseif s == 4, n = 2; else, n = 0; end, end   % 내부 src: 0 없음 1 measured 2 fused 3 virtual 4 predicted
function a = wrap180_(a), a = mod(a + 180, 360) - 180; end

% ================================================================ 자료형 (선 = v 유효, p 계수, xr 범위, conf, id 후보 번호)
function l = ln0_(), l = struct('v', false, 'p', zeros(1, 4), 'xr', zeros(1, 2), 'conf', 0, 'id', 0); end
function l = mkln_(p, xr, conf, id), l = struct('v', true, 'p', [p(1) p(2) p(3) p(4)], 'xr', [xr(1) xr(2)], 'conf', conf, 'id', id); end
function S = S0_(cfg), S = struct('v', false, 'L', ln0_(), 'R', ln0_(), 'W', cfg.Wnom, 'coast', 0, 'conf', 0, 'vL', false, 'vR', false, 'hL', 0, 'hR', 0, 'gL', 0, 'gR', 0, 'mL', ln0_(), 'mR', ln0_(), 'nF', 0, 'cL', 0, 'cR', 0, 'fL', false, 'fR', false, 'kL', 99, 'kR', 99, 'Wh', zeros(1, 20), 'nW', 0, 'bN', 0, 'mvL', false, 'mvR', false); end   % (12-06 v2) kL·kR 마지막 실측 뒤 프레임 수, Wh·nW 폭 기록(최근 20개), bN 두 선 모두 실측 아닌 연속 프레임 수   % fL·fR(12-06 수정 2): 지금 선이 가상선에서 이어진 것(실측 근거 없음)
function r = res0_(cfg), r = struct('state', 5, 'srcL', 0, 'srcR', 0, 'L', ln0_(), 'R', ln0_(), 'W', cfg.Wnom, 'conf', 0, 'lid', 0, 'rid', 0); end
function lv = lv0_(cfg)
    q = struct('C', repmat(ln0_(), 8, 1), 'nC', 0, 'frame', 0, 'dt', 0.2, 'v', 1, 'dpsi', 0);
    lv = struct('Sc', S0_(cfg), 'prevFr', -inf, 'qn', 0, 'Q', repmat(q, 3, 1), 'hn', 0, 'hf', zeros(8, 1), 'hr', false(8, 2));
end

% ================================================================ 실시간 MinRun (live_MinRun_ 와 같음)
function [dropL, dropR] = minrun_(frames, realL, realR, n, hf, hr, hn, MinRun)
    dropL = false; dropR = false; if MinRun <= 1, return; end
    for side = 1:2
        if side == 1, rs = realL; ot = realR; else, rs = realR; ot = realL; end
        if ~(rs(1) && ot(1)), continue; end
        k = hn; b = 0; pv = frames(1);
        while k >= 1 && hf(k) == pv - 1 && hr(k, side), b = b + 1; pv = hf(k); k = k - 1; end
        bb = k >= 1 && hf(k) == pv - 1;
        j = 2; while j <= n && frames(j) == frames(j - 1) + 1 && rs(j), j = j + 1; end
        bf = j <= n && frames(j) == frames(j - 1) + 1;
        if bb && bf && (b + 1 + (j - 2)) < MinRun, if side == 1, dropL = true; else, dropR = true; end, end
    end
end

% ================================================================ 한 프레임: 후보 → LinConf → (제외) → 선정
function [res, S] = frame_(cands, nC, f, S, prevFr, dt, vEgo, dpsi, exL, exR, cfg)
    Cl = repmat(ln0_(), 8, 1); m0 = 0;                                               % (12-06 수정 3) 짧거나(WeakSpan 미만) 신뢰도 낮은(WeakConf 미만) 후보는 실측(H)으로 받지 않도록 버림
    pL = ln0_(); pR = ln0_();                                                        % (12-08) 추적 게이트: 직전 프레임 자기 선(HoldOwnN 프레임 안에 실측된 것)을 자차 운동만큼 옮긴 예측
    if S.v && isfinite(prevFr) && f - prevFr == 1
        dx = vEgo * dt * cos(dpsi / 2); dy = vEgo * dt * sin(dpsi / 2);
        if S.L.v && ~S.vL && S.kL < cfg.HoldOwnN, pL = move_(S.L, dx, dy, dpsi); end
        if S.R.v && ~S.vR && S.kR < cfg.HoldOwnN, pR = move_(S.R, dx, dy, dpsi); end
    end
    for q = 1:nC
        sp = cands(q).xr(2) - cands(q).xr(1); strong = cands(q).conf >= cfg.WeakConf && sp >= cfg.WeakSpan;
        trk = false;                                                                 % (12-08) 약한 후보라도 신뢰도 ≥ TGConf · 길이 ≥ TGSpan 이고 예측 선과 평균 TGate m 안이면 받음
        if cfg.TGate > 0 && cands(q).conf >= cfg.TGConf && sp >= cfg.TGSpan
            dL = dev_(cands(q), pL); dR = dev_(cands(q), pR); trk = (pL.v && ~isnan(dL) && dL < cfg.TGate && abs(a3_(cands(q)) - a3_(pL)) <= cfg.TGAng) || (pR.v && ~isnan(dR) && dR < cfg.TGate && abs(a3_(cands(q)) - a3_(pR)) <= cfg.TGAng);   % (12-10) TGAng: 예측선과 X = 3 m 각도 차 10도 이하일 때만 (기울어진 약한 후보가 연달아 들어와 기울기가 커지던 것, 4254·4256)
        end
        y3 = ev_(cands(q), 3); a3 = atand(cands(q).p(2) + 6 * cands(q).p(3) + 27 * cands(q).p(4));
        if abs(a3) > cfg.MaxAng, strong = false; trk = false; end                     % (12-08) X = 3 m 에서 진행 방향과 MaxAng 도 넘게 꺾인 후보는 버림 (추적 선 포함: 마름모·가로선·회전 중 오검출)
        if isfinite(cfg.AngDiff)                                                      % (12-08 v2 보강 2) 각도가 AngSoft 도 넘는 후보는 같은 쪽 직전 자기 선 예측과 각도 차가 AngDiff 도 이하일 때만 (마름모·화살표 대책)
            pp = pR; if y3 > 0, pp = pL; end
            if pp.v && abs(a3) > cfg.AngSoft && abs(a3 - a3_(pp)) > cfg.AngDiff, strong = false; trk = false; end
        end
        if ~trk && abs(y3) < cfg.MinOff, strong = false; end                          % (12-08) 차 밑(X = 3 m 에서 |Y| < MinOff) 후보는 버림 (추적 선은 예외)
        if strong || trk, m0 = m0 + 1; Cl(m0) = cands(q); end
    end
    nC = m0;
    for q = 1:nC                                                                     % LinConf: 신뢰도 낮은 후보는 곡률을 버리고 직선으로 다시 피팅
        if Cl(q).conf < cfg.LinConf && (abs(Cl(q).p(3)) > 0 || abs(Cl(q).p(4)) > 0)
            X = linspace(Cl(q).xr(1), Cl(q).xr(2), 20); c = polyfit(X(:), ev_(Cl(q), X(:)), 1); Cl(q).p = [c(2) c(1) 0 0];
        end
    end
    if exL > 0 || exR > 0                                                            % MinRun 이 버리기로 한 후보 제외
        C2 = repmat(ln0_(), 8, 1); m = 0;
        for q = 1:nC, if Cl(q).id ~= exL && Cl(q).id ~= exR, m = m + 1; C2(m) = Cl(q); end, end
        Cl = C2; nC = m;
    end
    [res, S] = select_(Cl, nC, f, S, prevFr, dt, vEgo, dpsi, cfg);
end

% ================================================================ 한 프레임 선정 (select_ 와 같음: nearest · AxisSingle · virtual 'prev')
function [res, S] = select_(Cl, nC, f, S, prevFr, dt, vEgo, dpsi, cfg)
    if isnan(f) || f - prevFr ~= 1, Wk = S.W; Whk = S.Wh; nWk = S.nW; S = S0_(cfg); S.W = Wk; S.Wh = Whk; S.nW = nWk; end   % 번호가 끊겨도 마지막 차로 폭은 기억 (11-26)
    dx = vEgo * dt * cos(dpsi / 2); dy = vEgo * dt * sin(dpsi / 2);
    pL = ln0_(); pR = ln0_(); pC = ln0_(); havePred = false;
    if S.v
        pL = move_(S.L, dx, dy, dpsi); pR = move_(S.R, dx, dy, dpsi);
        if pL.v && pR.v, pC = center_(pL, pR); havePred = pC.v; end
    end
    if ~havePred, pL = ln0_(); pR = ln0_(); end
    path = ln0_(); path.v = true; path.xr = [0 20]; path.conf = 1; if havePred, path = pC; end
    gL = pL; gR = pR; if havePred && S.vL, gL = ln0_(); end, if havePred && S.vR, gR = ln0_(); end
    Wprev = S.W;   % 차로 폭 기억(11-26): 초기화돼도 3.5 m 로 돌아가지 않고 마지막 폭 유지 (S0_ 의 W 는 처음 시작할 때만 Wnom)
    FL = ln0_(); FR = ln0_(); state = 5; srcL = 0; srcR = 0; W = Wprev; lid = 0; rid = 0; conf = 0; coast = 0; hL = 0; hR = 0;
    g0L = 0; g0R = 0; if S.v, g0L = S.gL; g0R = S.gR; end, gL0 = g0L; gR0 = g0R;   % (12-06 v2 방안 4) a0 유지 횟수를 후보 없는 프레임에서 0 으로 되돌리지 않음
    Wh = S.Wh; nW = S.nW; useW = nW >= cfg.WMinN;                                      % (12-06 v2 방안 5·6) 폭 기록
    fL0 = S.v && S.fL; fR0 = S.v && S.fR;                                            % (12-06 수정 2) 직전 선이 가상선에서 이어진 것인가           % a0 변화 제한으로 기존 선을 유지한 연속 프레임 수
    nF = S.nF + 1; vOn = nF > cfg.GateWarm;                                          % 가상선 조건: 처음 GateWarm 프레임은 검사 안 함
    [iL, iR] = pick_nearest_(Cl, nC, path, havePred, Wprev, useW, cfg);
    if iL > 0
        [FL, fl] = fuse_(Cl(iL), gL, cfg); [FR, fr] = fuse_(Cl(iR), gR, cfg); state = 1; srcL = 1 + fl; srcR = 1 + fr;
        [FL, srcL, gL0] = a0gate_(FL, srcL, pL, g0L, fL0, cfg); [FR, srcR, gR0] = a0gate_(FR, srcR, pR, g0R, fR0, cfg);
        [ok, X] = common_(FL, FR); if ok && (srcL == 1 || srcL == 2) && (srcR == 1 || srcR == 2), Wm = mean(ev_(FL, X) - ev_(FR, X)); [W, Wh, nW] = wupd_(W, Wm, Wh, nW, Cl(iL), Cl(iR), S.v, Wprev, cfg); end
        lid = Cl(iL).id; rid = Cl(iR).id; conf = (Cl(iL).conf + Cl(iR).conf) / 2;
    else
        [k, j, side] = pick_axis_(Cl, nC, Wprev, useW, cfg);
        if j > 0
            if side > 0, iL = k; iR = j; else, iL = j; iR = k; end
            [FL, fl] = fuse_(Cl(iL), gL, cfg); [FR, fr] = fuse_(Cl(iR), gR, cfg); state = 1; srcL = 1 + fl; srcR = 1 + fr;
        [FL, srcL, gL0] = a0gate_(FL, srcL, pL, g0L, fL0, cfg); [FR, srcR, gR0] = a0gate_(FR, srcR, pR, g0R, fR0, cfg);
            [ok, X] = common_(FL, FR);
            if ok && (srcL == 1 || srcL == 2) && (srcR == 1 || srcR == 2), Wm = mean(ev_(FL, X) - ev_(FR, X)); [W, Wh, nW] = wupd_(W, Wm, Wh, nW, Cl(iL), Cl(iR), S.v, Wprev, cfg); end
            lid = Cl(iL).id; rid = Cl(iR).id; conf = (Cl(iL).conf + Cl(iR).conf) / 2;
        elseif k > 0
            h0L = 0; h0R = 0; if S.v, h0L = S.hL; h0R = S.hR; end
            if side > 0
                [FL, fl] = fuse_(Cl(k), gL, cfg); srcL = 1 + fl; [FL, srcL, gL0] = a0gate_(FL, srcL, pL, g0L, fL0, cfg); [FR, hR] = virt_(pR, h0R, -1, FL, Wprev, cfg); state = 2; srcR = 3; [FR, srcR] = vgate_(FR, srcR, S.mR, vOn && (S.kR < cfg.OldMax || (abs(FR.p(1)) < cfg.VMinOff && abs(S.mR.p(1)) >= cfg.VMinOff)), cfg); lid = Cl(k).id;
                if srcR == 3 && S.mR.v && FR.v, FR.p(2:4) = S.mR.p(2:4); end   % [시험 방안 2] 가상선 모양 = 마지막 실측 자기 선
                if pR.v && S.kR < cfg.HoldOwnN, FR = pR; srcR = 4; end   % (12-06 v2 방안 4) 오른쪽을 최근 HoldOwnN 프레임 안에 실측했으면 가상선 대신 자기 선 예측 유지
            else
                [FR, fr] = fuse_(Cl(k), gR, cfg); srcR = 1 + fr; [FR, srcR, gR0] = a0gate_(FR, srcR, pR, g0R, fR0, cfg); [FL, hL] = virt_(pL, h0L, 1, FR, Wprev, cfg); state = 3; srcL = 3; [FL, srcL] = vgate_(FL, srcL, S.mL, vOn && (S.kL < cfg.OldMax || (abs(FL.p(1)) < cfg.VMinOff && abs(S.mL.p(1)) >= cfg.VMinOff)), cfg); rid = Cl(k).id;
                if srcL == 3 && S.mL.v && FL.v, FL.p(2:4) = S.mL.p(2:4); end   % [시험 방안 2]
                if pL.v && S.kL < cfg.HoldOwnN, FL = pL; srcL = 4; end   % (12-06 v2 방안 4) 왼쪽도 같음
            end
            conf = Cl(k).conf;
        elseif havePred && S.coast < cfg.MaxCoast
            FL = S.L; FR = S.R; state = 4;   % 차선이 하나도 안 잡히면 이전 차선을 옮기지 않고 그대로 (MaxCoast 10프레임 = 2 s 까지, 11-25)
            srcL = 4; srcR = 4; coast = S.coast + 1; conf = S.conf * 0.7;
        end
    end
    c0L = S.cL; c0R = S.cR;   % 출력이 없어 상태가 비워져도 범위 밖 연속 수는 이어감
    [FL, FR, srcL, srcR, cL1, cR1] = range_(FL, FR, srcL, srcR, pL, pR, c0L, c0R, Wprev, cfg);
    if srcL == 4 && fL0, srcL = 3; end   % [시험 12-07] 가상선에서 이어진 선은 추정(실선)으로 유지하지 않고 계속 가상선(점선)으로
    if srcR == 4 && fR0, srcR = 3; end   % a0 범위 검사(11-25)
    if (srcL == 1 || srcL == 2) && (srcR == 1 || srcR == 2) && FL.v && FR.v && abs(ang_(FL) - ang_(FR)) > cfg.ParAng   % [시험 12-07] 좌우 평행 검사: X=4.5 m 각도 차 > 15도면 직전 자기 선과 더 달라진 쪽을 버리고 반대편 평행 가상선으로
        dL = abs(ang_(FL)); if pL.v, dL = abs(ang_(FL) - ang_(pL)); end
        dR = abs(ang_(FR)); if pR.v, dR = abs(ang_(FR) - ang_(pR)); end
        if dR >= dL, [FR, ~] = virt_(pR, 0, -1, FL, Wprev, cfg); srcR = 3; else, [FL, ~] = virt_(pL, 0, 1, FR, Wprev, cfg); srcL = 3; end
        W = Wprev; Wh = S.Wh; nW = S.nW;   % 이 프레임의 폭 측정은 무효
    end
    % [시험 방안 2] 평행 규칙 끔: 추정 선도 자기 모양 유지   % (12-06 v2 평행) 옛 선·유지 선을 써도 위치(a0)만 그 선, 기울기·곡률은 반대쪽 실측 선 → 평행
    % [시험 방안 2] 평행 규칙 끔
    % [시험 12-07] 가상선 a0 이동 제한(VRate) 끔: 가상선은 반대편 선의 완전한 평행 이동
    if srcL == 3 && FL.v && FR.v && srcR ~= 3 && srcR ~= 0, FL.p = [FR.p(1) + Wprev, FR.p(2:4)]; end   % [시험 12-07] 가상선 = 반대편 실선(실측·추정)의 완전한 평행 이동: a0 = 반대편 a0 ± 기억 폭 W, a1~a3 = 반대편, 무조건 (a1 만 맞추면 a1·a2 보상 때문에 흔들림)
    if srcR == 3 && FL.v && FR.v && srcL ~= 3 && srcL ~= 0, FR.p = [FL.p(1) - Wprev, FL.p(2:4)]; end
    if cfg.HoldAng                                                                   % (12-08 v2 보강 3) 유지 선(내부 4)이 X = 3 m 에서 MaxAng 도 넘게 꺾였으면 반대편 실측 선의 평행 가상선으로
        if srcL == 4 && FL.v && abs(a3_(FL)) > cfg.MaxAng && FR.v && (srcR == 1 || srcR == 2), FL.p = [FR.p(1) + Wprev, FR.p(2:4)]; srcL = 3; end
        if srcR == 4 && FR.v && abs(a3_(FR)) > cfg.MaxAng && FL.v && (srcL == 1 || srcL == 2), FR.p = [FL.p(1) - Wprev, FL.p(2:4)]; srcR = 3; end
    end
    qL = cfg.VMin + cfg.VMinHys * double(S.v && S.mvL); qR = cfg.VMin + cfg.VMinHys * double(S.v && S.mvR); mvL1 = false; mvR1 = false;   % (12-10 B안) 이력: 직전 프레임에 대칭을 썼으면 기준을 VMinHys(0.5 m) 넓혀 계속 대칭 (L = W − 0.9 부근에서 평행 이동 ↔ 대칭이 프레임마다 바뀌며 1.2 m 튀는 것 방지, 4149~4197)
    if srcL == 3 && FL.v && FR.v && srcR ~= 3 && srcR ~= 0 && FL.p(1) < qL, FL.p(1) = max(min(-ev_(FR, cfg.VMinX), ev_(FR, cfg.VMinX) + Wprev + cfg.VMinCap) - (ev_(FL, cfg.VMinX) - FL.p(1)), cfg.VMin); mvL1 = true; end    % (12-08 v2 보강 1) 가상선 하한: 가상선이 차 반폭(VMin 0.9 m) 안쪽이나 반대편이면
    if srcR == 3 && FL.v && FR.v && srcL ~= 3 && srcL ~= 0 && FR.p(1) > -qR, FR.p(1) = min(max(-ev_(FL, cfg.VMinX), ev_(FL, cfg.VMinX) - Wprev - cfg.VMinCap) - (ev_(FR, cfg.VMinX) - FR.p(1)), -cfg.VMin); mvR1 = true; end   % (12-10 1안) 대칭 기준을 X = 0(점 없는 곳까지 늘인 a0) 대신 X = VMinX(3 m, 점이 있는 곳)에서: 가상선 Y(3) = −반대편 Y(3)  %   반대편 실측 선과 차 중심 대칭 위치로 (차가 차로 가운데 있다고 봄)
    mL1 = srcL == 1 || srcL == 2; mR1 = srcR == 1 || srcR == 2;
    if ~(mL1 && mR1), Wh(20) = 0; end   % [시험 폭 갱신] 양쪽 실측이 끊기면 연속 프레임 수 0
    if Wh(18) > 0, Wh(19) = 0; else, Wh(19) = Wh(19) + 1; end, Wh(18) = 0;          % [12-07 폭 초기화] Wh(19) = 마지막 W 갱신 뒤 프레임 수 (Wh(18) = 이번 프레임 갱신 표시)
    if Wh(19) >= cfg.WReset, W = cfg.Wnom; Wh(19) = 0; end                            %   WReset(100) 프레임 넘게 갱신 없으면 W = Wnom(3.5 m)
    kL1 = min(S.kL + 1, 99); kR1 = min(S.kR + 1, 99); if mL1, kL1 = 0; end, if mR1, kR1 = 0; end   % (12-06 v2) 마지막 실측 뒤 프레임 수
    bN1 = 0; if FL.v && ~mL1 && ~mR1, bN1 = S.bN + 1; end                                % (12-06 v2) 두 선 모두 실측 아님(예측·가상) 연속 프레임 수
    if bN1 > cfg.BothMax, FL = ln0_(); FR = ln0_(); srcL = 0; srcR = 0; bN1 = 0; end    %   BothMax(5프레임 = 1 s) 넘으면 차선 없음
    nmL = S.mL; nmR = S.mR; if srcL == 1 || srcL == 2, nmL = FL; end, if srcR == 1 || srcR == 2, nmR = FR; end   % 마지막 실측 선 기억 (가상선·예측·유지 선은 제외, 차선이 끊겨도 남음)
    fL1 = srcL == 3 || (srcL == 4 && fL0); fR1 = srcR == 3 || (srcR == 4 && fR0);        % (12-06 수정 2) 가상선(3)이면 표시, 실측(1·2)이 들어오면 지움, 예측·유지(4)는 이어감
    if ~FL.v, S = S0_(cfg); S.W = W; S.mL = nmL; S.mR = nmR; S.nF = nF; S.cL = cL1; S.cR = cR1; S.kL = kL1; S.kR = kR1; S.Wh = Wh; S.nW = nW; else, S = struct('v', true, 'L', FL, 'R', FR, 'W', W, 'coast', coast, 'conf', conf, 'vL', srcL == 3, 'vR', srcR == 3, 'hL', hL, 'hR', hR, 'gL', gL0, 'gR', gR0, 'mL', nmL, 'mR', nmR, 'nF', nF, 'cL', cL1, 'cR', cR1, 'fL', fL1, 'fR', fR1, 'kL', kL1, 'kR', kR1, 'Wh', Wh, 'nW', nW, 'bN', bN1, 'mvL', mvL1, 'mvR', mvR1); end
    res = struct('state', state, 'srcL', srcL, 'srcR', srcR, 'L', FL, 'R', FR, 'W', W, 'conf', conf, 'lid', lid, 'rid', rid);
end

% ================================================================ (12-06 v2 방안 5) 차로 폭: 양쪽 모두 믿을 만한 실측(신뢰도 ≥ WConf · 길이 ≥ WSpan)일 때만 기록, 최근 20개 중앙값
function a = a3_(l), a = atand(l.p(2) + 6 * l.p(3) + 27 * l.p(4)); end   % (12-08 v2) X = 3 m 각도(도)
function a = ang_(l), x = 4.5; a = atand(l.p(2) + 2 * l.p(3) * x + 3 * l.p(4) * x ^ 2); end   % [시험 12-07] X = 4.5 m 에서 선 각도(도)

function [W, Wh, nW] = wupd_(W, Wm, Wh, nW, CL, CR, Sv, Wprev, cfg) %#ok<INUSD>   % [시험 폭 갱신 단순화] 양쪽 선이 모두 실측인 프레임이 5프레임 이상 연속이면 최근 5프레임 폭 평균으로 W 갱신 (신뢰도·길이·폭 범위 조건 없음). Wh(1:5) = 최근 폭, Wh(20) = 연속 프레임 수
    run = Wh(20) + 1; Wh(20) = run; Wh(1:4) = Wh(2:5); Wh(5) = Wm;
    if run >= 5, W = mean(Wh(1:5)); nW = max(nW, cfg.WMinN); Wh(18) = 1; end   % Wh(18) = 1: 이번 프레임에 W 갱신 (폭 초기화 카운터용)
end

% ================================================================ 선택
function [k, j, side] = pick_axis_(C, n, Wref, useW, cfg)      % 차량 축(Y=0) 기준: 가장 가까운 선 k, 반대쪽 가장 가까운 선 j
    k = 0; j = 0; side = 0; if n == 0, return; end; rel = nan(1, 8);
    for i = 1:n, xq = min(max(cfg.AxisX, C(i).xr(1)), C(i).xr(2)); rel(i) = ev_(C(i), xq); end
    a = 0; best = inf;
    for i = 1:n, if abs(rel(i)) <= cfg.WidthMax && abs(rel(i)) < best, best = abs(rel(i)); a = i; end, end
    if a == 0, return; end
    sa = sign(rel(a)); if sa == 0, sa = 1; end
    b = 0; bd = inf;
    for i = 1:n
        if sign(rel(i)) == -sa && abs(rel(i)) <= cfg.WidthMax
            d = abs(rel(i) - rel(a)); if d >= 0.8 * cfg.WidthMin && d < bd, bd = d; b = i; end   % [시험] 간격 상한(WidthMax)·기억 폭 차이(WTol) 조건 제거
        end
    end
    if b == 0, k = a; side = sa; return; end
    side = 1; if sa > 0, k = a; j = b; else, k = b; j = a; end
end
function [iL, iR] = pick_nearest_(C, n, path, havePred, Wref, useW, cfg)   % 진행 경로에서 가장 가까운 선을 기준선으로, 반대쪽에서 기준선에 가장 가까운 선을 짝으로
    iL = 0; iR = 0; if n < 2, return; end; rel = nan(1, 8);
    for i = 1:n, X = linspace(C(i).xr(1), C(i).xr(2), 10); rel(i) = mean(ev_(C(i), X) - ev_(path, X)); end
    for i = 1:n, if havePred && ~(abs(rel(i)) <= cfg.WidthMax), rel(i) = NaN; end, end
    a = 0; best = inf;
    for i = 1:n, if ~isnan(rel(i)) && abs(rel(i)) <= cfg.WidthMax && abs(rel(i)) < best, best = abs(rel(i)); a = i; end, end
    if a == 0, return; end
    b = 0; bd = inf;
    for i = 1:n
        if ~isnan(rel(i)) && sign(rel(i)) == -sign(rel(a))
            d = abs(rel(i) - rel(a)); if d >= 0.8 * cfg.WidthMin && d < bd, bd = d; b = i; end   % [시험] 간격 상한(WidthMax)·기억 폭 차이(WTol) 조건 제거
        end
    end
    if b == 0, return; end
    if rel(a) > 0, iL = a; iR = b; else, iL = b; iR = a; end
end

% ================================================================ Ego Motion 예측 / 융합 / 가상 차선
function l = move_(l0, dx, dy, dpsi)                                                % p' = R(-dpsi) (p - [dx; dy]) 후 재적합 (X >= 0.3 인 점만; 고정 크기로 마스크 처리)
    l = ln0_(); X = linspace(l0.xr(1), l0.xr(2), 30); P = [X; ev_(l0, X)] - [dx; dy]; c = cos(-dpsi); s = sin(-dpsi); Q = [c -s; s c] * P; k = Q(1, :) >= 0.3;
    if nnz(k) < 6, return; end
    xs = Q(1, :); ys = Q(2, :); m = double(k); lo = inf; hi = -inf;
    for j = 1:30, if k(j), lo = min(lo, xs(j)); hi = max(hi, xs(j)); end, end
    V = [xs' .^ 3 xs' .^ 2 xs' ones(30, 1)] .* m'; cc = V \ (ys' .* m');                % 마스크된 행은 0 → 선택된 점만의 3차 최소제곱 (polyfit 과 같은 해)
    l = struct('v', true, 'p', [cc(4) cc(3) cc(2) cc(1)], 'xr', [lo hi], 'conf', l0.conf, 'id', 0);
end
function [F, fused] = fuse_(M, P, cfg)                                              % Y_F = a Y_M + (1-a) Y_P  (Gate 통과 시)
    F = M; fused = 0; if ~P.v, return; end
    d = dev_(M, P); if isnan(d) || d > cfg.Gate, return; end
    a = min(0.95, max(0.3, cfg.Alpha * (0.5 + M.conf))); X = linspace(M.xr(1), M.xr(2), 30); F.p = fit_(X, a * ev_(M, X) + (1 - a) * ev_(P, X)); fused = 1;
end
function [F, src, n] = a0gate_(F, src, P, n0, fake, cfg)                               % a0 변화 제한: |a0 새 − a0 기존| > A0Gate × |a0 기존| 이면 기존 선(ego 이동한 직전 선)을 그대로 씀 → src 4(예측)
    n = 0; if ~P.v || (cfg.A0Gate <= 0 && cfg.A1Gate <= 0 && cfg.A0Abs <= 0), return; end
    if fake && F.conf >= cfg.StrongConf && (F.xr(2) - F.xr(1)) >= cfg.StrongSpan, return; end   % (12-06 수정 2) 기존 선이 가상선에서 이어진 것이면 강한 실측 후보는 제한 없이 받음
    jump = (cfg.A0Gate > 0 && abs(F.p(1) - P.p(1)) > cfg.A0Gate * abs(P.p(1))) || (cfg.A1Gate > 0 && abs(F.p(2) - P.p(2)) > cfg.A1Gate) || (cfg.A0Abs > 0 && abs(F.p(1) - P.p(1)) >= cfg.A0Abs);
    if jump && n0 < cfg.A0HoldMax, F = P; src = 4; n = n0 + 1; end
end
function [FL, FR, sL, sR, cL, cR] = range_(FL, FR, sL, sR, pL, pR, c0L, c0R, Wprev, cfg)   % a0 범위 검사(11-25): 실측 선 a0 가 왼쪽 0~RangeMax · 오른쪽 −RangeMax~0 밖이면
    oL = (sL == 1 || sL == 2) && ~(FL.p(1) > 0 && FL.p(1) < cfg.RangeMax);                  %   RangeHold 프레임 동안 대기: 이전 선 유지 → 없으면 반대쪽 정상 실측에서 가상선 → 그것도 없으면 출력 없음.
    oR = (sR == 1 || sR == 2) && ~(FR.p(1) < 0 && FR.p(1) > -cfg.RangeMax);                %   RangeHold 프레임 넘게 계속 밖이면 그 선을 인정
    cL = 0; cR = 0; if oL, cL = c0L + 1; end, if oR, cR = c0R + 1; end
    wL = oL && cL <= cfg.RangeHold; wR = oR && cR <= cfg.RangeHold;
    if wL && pL.v, FL = pL; sL = 4; wL = false; end
    if wR && pR.v, FR = pR; sR = 4; wR = false; end
    if wL && ~wR && (sR == 1 || sR == 2), [FL, ~] = virt_(pL, 0, 1, FR, Wprev, cfg); sL = 3; wL = false; end
    if wR && ~wL && (sL == 1 || sL == 2), [FR, ~] = virt_(pR, 0, -1, FL, Wprev, cfg); sR = 3; wR = false; end
    if wL || wR, FL = ln0_(); FR = ln0_(); sL = 0; sR = 0; end
end
function [V, src] = vgate_(V, src, R, on, cfg)                                    % 가상선 조건: 가상선 a0 가 마지막 실측 선 R 보다 VGate(10%) 넘게 다르면 R 을 그대로 씀 → src 4(유지, 출력 2)
    if on && R.v && cfg.VGate > 0 && abs(V.p(1) - R.p(1)) > cfg.VGate * abs(R.p(1)), V = R; src = 4; end
end
function [V, h] = virt_(pr, h0, sg, F, Wprev, cfg) %#ok<INUSL>                    % 가상 차선 (11-25 단순화): 반대쪽 실측 선 F 의 모양을 그대로, a0 만 이전 차로 폭만큼 옮김. sg = +1 왼쪽, -1 오른쪽
    V = F; V.p(1) = F.p(1) + sg * Wprev; V.id = 0; h = 0;
end

% ================================================================ 곡선 도우미
function y = ev_(l, X), y = l.p(1) + X .* (l.p(2) + X .* (l.p(3) + X .* l.p(4))); end
function p = fit_(X, Y), c = polyfit(X(:), Y(:), 3); p = [c(4) c(3) c(2) c(1)]; end
function [ok, X] = common_(a, b)
    xr = [max(a.xr(1), b.xr(1)) min(a.xr(2), b.xr(2))]; ok = (xr(2) - xr(1)) >= 1.5; X = zeros(1, 12); if ok, X = linspace(xr(1), xr(2), 12); end
end
function d = dev_(a, b), [ok, X] = common_(a, b); if ok, d = mean(abs(ev_(a, X) - ev_(b, X))); else, d = NaN; end, end
function c = center_(L, R)
    c = ln0_(); [ok, X] = common_(L, R); x1 = X(1); x2 = X(12);
    if ~ok                                                                           % 겹치는 구간이 짧으면 더 긴 선의 범위를 씀
        if (L.xr(2) - L.xr(1)) >= (R.xr(2) - R.xr(1)), xr = L.xr; else, xr = R.xr; end
        if (xr(2) - xr(1)) < 1.5, return; end
        x1 = xr(1); x2 = xr(2);
    end
    X = linspace(x1, x2, 30); c = struct('v', true, 'p', fit_(X, (ev_(L, X) + ev_(R, X)) / 2), 'xr', [X(1) X(30)], 'conf', min(L.conf, R.conf), 'id', 0);
end
