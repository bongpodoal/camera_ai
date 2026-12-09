function Wk = sm_work_init()
%#codegen
% SM_WORK_INIT  한 프레임 동안 상태·전이 조건이 공유하는 변수 Wk (lp_work_init 의 변수 + 전이 조건 플래그).
    Wk = lp_work_init();
    Wk.isLost = false(1, 2);  Wk.isH = false(1, 2);  Wk.isL = false(1, 2);  Wk.isVH = false(1, 2);  Wk.isVL = false(1, 2);    % 차선별 전이 조건 (정확히 하나만 true)
    Wk.active = false;                                                                                                       % 이번 프레임 입력 처리가 시작됐는가 (차트 초기화 때 상태 진입 동작이 기억을 바꾸지 않게 막음)
    Wk.vL = false;  Wk.vR = false;                                                                                         % 중앙선 전이 조건: 왼쪽/오른쪽 최종 차선 있음
    Wk.toValid = false;  Wk.toHold = false;  Wk.toNone = false;  Wk.toStraight = false;  Wk.toHFixed = false;              % 경로 전이 조건 (정확히 하나만 true)
end
