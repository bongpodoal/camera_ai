function [no_lane, left_o, right_o, center_o, path_o, path_state_o] = ...
    no_lane_gate(valid, srcL, srcR, left, right, center, path, path_state)
% 차선 없음 판정: T7 이 좌우 모두 실측(1)·추정(2) 선을 주지 않은 상태가 3프레임 연속이면
%   좌·우·중앙선과 경로를 내지 않음 (NaN, path_state 0). 상태는 confidence_update 가 Bad 로 보냄 (2026-12-11)
%   srcL·srcR 은 C0 튐 거절 전 T7 값. valid 가 1 이 아닌 프레임도 선이 없는 것으로 셈
%   후처리 필터와 점수 계산의 내부 상태는 그대로 진행하고 노드 출력만 비움
persistent cnt
if isempty(cnt), cnt = 0; end
N = 3;
has = valid == 1 && (srcL == 1 || srcL == 2 || srcR == 1 || srcR == 2);
if has, cnt = 0; else, cnt = min(cnt + 1, N); end
no_lane = cnt >= N;
left_o = left; right_o = right; center_o = center; path_o = path; path_state_o = path_state;
if no_lane
    left_o = NaN(4, 1); right_o = NaN(4, 1); center_o = NaN(4, 1); path_o = NaN(4, 1);
    path_state_o = 0;
end
end
