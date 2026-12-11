function P = lane_filter_params_cg()
%#codegen
% LANE_FILTER_PARAMS_CG  최종 확정 후처리 설정 (lane_filter 기본값과 같음). 값은 모두 숫자/논리 스칼라 또는 고정 크기 배열.
    P.FPS = 5;  P.MaxDt = 1.0;                          % 시간: 프레임 번호 차이/FPS, 간격이 MaxDt(초)를 넘으면 처음부터
    P.Strength = 0.6;                                    % C0 안 보일 때 과거 비중 (보일 때는 아래 PastVis 표)
    P.MaxHold = 4.0;                                     % 유지 시간(초)
    P.Gate = 0.6;  P.VMax = 0.5;  P.VTau = 1;            % 속도 v: 게이트, 상한, 감쇠 시정수
    P.W0 = 3.5;  P.WModeT7 = false;                       % 차로 폭: 기본 3.5 m, true = 그 프레임의 T7 W 사용
    P.CoastL = true;                                     % T7 추정(predicted) 프레임을 약한 검출 L 로 받음
    P.RecA = 0.3;  P.RecN = 1;                           % 회복 직후 과거 비중, 적용 프레임 수
    P.OutGate = 1.0;  P.OutConf = 0.5;  P.OutMax = 2;  P.OutVisOnly = true;   % 이상값 방어 (OutGate = inf 면 끔)
    P.VHBudget = 0;                                      % V_H 예산(초), 0 = 안 씀
    P.ScoreMode = false;  P.VHUp = 1;  P.VHStart = 5;  P.VHRun = 2;           % 확장 점수 규칙(기본 꺼짐)
    P.PastVisible = [0.4 0.4 0.4 0.4                     % 보일 때 과거 비중. 행: 직선 · 곡선, 열: C0 C1 C2 C3 (2026-12-11 확정)
                     0.3 0.3 0.3 0.3];
    P.ShapePastUnseen = [0.6 0.6 0.6];                   % 안 보일 때 과거 비중
    P.BorrowRaw = true;  P.HoldOwn = 0;                  % 가상 차선: 반대쪽 T7 원래 모양, 자기 직전 모양 유지(초, 0 = 끔)
end
