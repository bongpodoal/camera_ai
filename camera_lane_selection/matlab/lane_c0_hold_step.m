function [out, st, held, upd] = lane_c0_hold_step(st, cur, mode, dC0)
% LANE_C0_HOLD_STEP  직선 구간 C0 안정화 (시험 후보정, 2026-12-02) — 한쪽 차선(L1 또는 R1) 한 프레임씩. 시뮬레이터 lane_sim_v5.py C0Hold 와 같은 규칙.
%   목적 (사용자): 큰 변화가 없는 한 같은 차선을 계속 유지해서, 쓸데없이 자주 갱신되며 튀는 값을 줄임.
%   직선 모드(mode 0): 지금 쓰는 차선(st.held)을 계속 내보냄. 새 차선의 C0 가 st.held 와 dC0 이상 다른 프레임이 N(3)번 연속이면 그때만 새 차선으로 갱신.
%                      dC0 보다 작은 변화는 무시(유지). 큰 변화가 1~2프레임만 나오고 끝나면 무시.
%   곡선 모드(mode 1): 그대로 통과(st.held 도 따라감). 입력 차선이 없으면(NaN) 그대로 NaN, 연속 횟수 0, st.held 는 유지.
%   persistent·문자열 없음 (MATLAB Coder 가능). 확정되면 lane_std_core.m 후보정에 옮길 것.
%
%   입력: st  상태 ([] → 초기화) · cur 1x4 [C0 C1 C2 C3] 스테이트머신 원래 출력 · mode 0 직선 / 1 곡선 (lane_road_mode_step)
%         dC0 (선택) 큰 변화 기준 m, 기본 0.3 (12-02: 0.2 → 0.3 → 0.4 → 0.3)
%   출력: out 1x4 내보낼 차선 · st 갱신된 상태 · held true = 이전 차선을 내보냄 · upd true = 이번 프레임에 새 차선으로 갱신
%
%   (2026-12-02 이전 규칙: 작은 변화는 바로 반영, 큰 변화만 2프레임 늦게 반영 → 사용자 의도와 반대라 바꿈)

    if nargin < 4 || isempty(dC0), dC0 = 0.3; end
    N = 3;
    if isempty(st), st = struct('has', false, 'held', zeros(1, 4), 'n', 0); end
    cur = reshape(cur, 1, 4); held = false; upd = false; out = cur;
    if ~all(isfinite(cur))
        st.n = 0; return
    end
    if mode == 1 || ~st.has
        st.held = cur; st.has = true; st.n = 0; return
    end
    if abs(cur(1) - st.held(1)) >= dC0
        st.n = st.n + 1;
        if st.n >= N
            st.held = cur; st.n = 0; upd = true; return
        end
    else
        st.n = 0;
    end
    out = st.held; held = true;
end
