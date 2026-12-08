function P = lane_path_params_cg()
%#codegen
% LANE_PATH_PARAMS_CG  진행 경로(중앙선 + 유지) 설정. 확정(11-15): 속도 제한 1.0 m/s(프레임당 0.2 m), 유효 규칙 R2 = 좌우 상태가 모두 {H, V_H, V_L}, 유지 2초, 자차 운동 보정은 쓰지 않음(입력만 열어 둠)
    P.FPS = 5;  P.MaxDt = 1.0;          % 프레임 간격 정보(dt)가 없을 때 1/FPS, dt 가 MaxDt 초를 넘으면 유지 상태를 지움
    P.HoldSec = 2.0;                     % 유효하지 않을 때 직전 유효 중앙선을 유지하는 시간(초)
    P.XMin = 3.5;  P.XMax = 7;           % 경로를 쓰는 유효 X 범위(m)
    P.AllowH = true;  P.AllowVH = true;  P.AllowVL = true;  P.AllowL = false;   % 유효로 인정하는 차선 상태 (좌우 모두 이 집합에 있어야 유효). R0 = H 만 · R1 = H,V_H · R2 = H,V_H,V_L(확정) · R3 = 전부
    P.SlewRate = 1.0;  P.SlewX = [3.5 5 7];     % 경로 속도 제한(11-15 확정): 연속 프레임 사이 경로 위치(X=3.5, 5, 7 m)의 변화 최댓값을 SlewRate*dt (m) 로 제한, 기본 1.0 m/s -> 5 fps 에서 프레임당 0.2 m. inf 면 끔
    P.C0Rate = 0.25;  P.C0Max = 1.75;             % 경로 시작점(X=0 의 C0) 제한(11-15 확정): 연속 프레임 사이 C0 변화를 C0Rate*dt (m, 0.25 m/s = 5 fps 에서 프레임당 0.05 m) 로, |C0| 를 C0Max(1.75 m = 차선 폭 절반) 이하로 제한하고 X = 3.5, 5, 7 m 에서는 원래 경로를 지나도록 나머지 계수를 다시 맞춤. inf 면 끔
    P.StraightOn = true;  P.StraightAfter = 5.0;   % 경로가 StraightAfter 초(5초) 이상 없으면 직진 경로(Y = 0, 차량 중앙)를 내고, 한쪽 차선이 H 로 나오면 그 차선으로 만든 경로(H 차선 ± W/2)로 확정
    P.EgoComp = false;                   % true 면 in.speed·in.yaw(둘 다 값이 있을 때) 로 유지한 경로를 자차 운동만큼 옮김. 기본 꺼짐(실제 속도·요 레이트 기록이 생기면 켬)
end
