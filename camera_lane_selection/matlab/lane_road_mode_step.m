function [mode, st, c1] = lane_road_mode_step(st, srcL, srcR, c1L, c1R)
% LANE_ROAD_MODE_STEP  직선/곡선 판정 (실시간, 한 프레임씩). 스테이트머신 출력 L1·R1 의 C1(기울기)만 사용, 과거 프레임만 봄.
%   나중에 lane_std_core.m 의 후보정을 직선/곡선별로 나눌 때 그대로 옮겨 쓰도록 persistent·문자열 없이 작성 (MATLAB Coder 가능).
%
%   규칙 (2026-12-02 사용자 결정):
%     판정에 쓰는 선 = 측정(src 1)된 L1·R1 만. 둘 다 측정이면 C1 평균(두 C1 부호가 같을 때만), 하나만 측정이면 그 선의 C1.
%     |C1| >= Thr(0.07) 인 프레임이 N(5)프레임 연속 → 곡선 (mode 1)
%     |C1| <  Thr       인 프레임이 N(5)프레임 연속 → 직선 (mode 0)   (복귀도 5프레임)
%     측정된 선이 없거나, 둘 다 측정인데 C1 부호가 반대면 그 프레임은 판정 안 함 → 연속 횟수 둘 다 0 으로 (모드는 유지)
%     처음 모드 = 직선
%
%   입력: st   상태 구조체 (처음엔 [] → 초기화)  ·  srcL/srcR  스테이트머신 src (1 측정 · 2 예측 · 0 그 외)
%         c1L/c1R  L1·R1 의 C1 (없으면 NaN)
%   출력: mode 0 직선 · 1 곡선  ·  st 갱신된 상태 (st.nCurve, st.nStraight = 연속 횟수)  ·  c1 이번 프레임 판정에 쓴 C1 (판정 안 했으면 NaN)
%
%   예)  st = []; for k = 1:n, [m(k), st] = lane_road_mode_step(st, T.srcL(k), T.srcR(k), T.L1_c1(k), T.R1_c1(k)); end

    Thr = 0.07; N = 5;
    if isempty(st), st = struct('mode', 0, 'nCurve', 0, 'nStraight', 0); end
    useL = srcL == 1 && isfinite(c1L); useR = srcR == 1 && isfinite(c1R);
    c1 = NaN; judged = false;
    if useL && useR
        if c1L * c1R > 0, c1 = (c1L + c1R) / 2; judged = true; end
    elseif useL
        c1 = c1L; judged = true;
    elseif useR
        c1 = c1R; judged = true;
    end
    if ~judged
        st.nCurve = 0; st.nStraight = 0;
    elseif abs(c1) >= Thr
        st.nCurve = st.nCurve + 1; st.nStraight = 0;
    else
        st.nStraight = st.nStraight + 1; st.nCurve = 0;
    end
    if st.mode == 0 && st.nCurve >= N
        st.mode = 1;
    elseif st.mode == 1 && st.nStraight >= N
        st.mode = 0;
    end
    mode = st.mode;
end
