function S = lane_path_init_cg()
%#codegen
% LANE_PATH_INIT_CG  lane_path_step_cg 의 상태 초기값.  lastC: 직전 유효 중앙선 · age: 그 후 경과(초) · pose: 그 후 자차 운동 [dx dy psi] (보정 켰을 때만 쓰임) · have: 직전 유효 값이 있는가 · prevPath/prevOk: 직전 프레임에 낸 경로(속도 제한용) · noneAge: 경로 없이 지난 시간(초) · fb: 직진 보정 모드(5초 이상 경로 없음 이후 유효 경로가 나올 때까지 유지)
    S.lastC = nan(1, 4);  S.age = 0;  S.pose = zeros(1, 3);  S.have = false;  S.prevPath = nan(1, 4);  S.prevOk = false;  S.noneAge = 0;  S.fb = false;
end
