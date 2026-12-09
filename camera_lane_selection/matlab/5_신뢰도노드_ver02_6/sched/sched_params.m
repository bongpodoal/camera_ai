function P = sched_params()
%#codegen
% SCHED_PARAMS  조건별 필터 값. 지금 노드(lane_filter_params_cg)와 같은 값 + 상태기 구조가 따로 두는 칸 3개 (Coder 는 만든 뒤 필드 추가가 안 돼 전부 여기에 씀)
%   11-25 상태기 모델의 원래 값: Strength 0.9, C0PastVisReal/Virtual 0.9, ShapePastVisible [0.6 0.6 0.8], ShapePastUnseen [0.3 0.8 0.6], WModeT7 true
    P.FPS = 5;  P.MaxDt = 1.0;                          % 시간: 프레임 번호 차이/FPS, 간격이 MaxDt(초)를 넘으면 처음부터
    P.Strength = 0.6;                                    % C0 가중치 (보일 때 현재 비중 / 안 보일 때 과거 비중)
    P.MaxHold = 4.0;                                     % 유지 시간(초)
    P.Gate = 0.6;  P.VMax = 0.5;  P.VTau = 1;            % 속도 v: 게이트, 상한, 감쇠 시정수
    P.W0 = 3.5;  P.WModeT7 = false;                       % 차로 폭: 기본 3.5 m, true = 그 프레임의 T7 W 사용
    P.CoastL = true;                                     % T7 추정(predicted) 프레임을 약한 검출 L 로 받음
    P.RecA = 0.3;  P.RecN = 1;                           % 회복 직후 과거 비중, 적용 프레임 수
    P.OutGate = 1.0;  P.OutConf = 0.5;  P.OutMax = 2;  P.OutVisOnly = true;   % 이상값 방어 (OutGate = inf 면 끔)
    P.VHBudget = 0;                                      % V_H 예산(초), 0 = 안 씀
    P.ScoreMode = false;  P.VHUp = 1;  P.VHStart = 5;  P.VHRun = 2;           % 확장 점수 규칙(기본 꺼짐)
    P.ShapePastVisible = [0.4 0.7 0.8];                  % C1 C2 C3 보일 때 과거 비중
    P.ShapePastUnseen = [0.6 0.6 0.6];                   % 안 보일 때 과거 비중
    P.BorrowRaw = true;  P.HoldOwn = 0;                  % 가상 차선: 반대쪽 T7 원래 모양, 자기 직전 모양 유지(초, 0 = 끔)
    % 상태별로 따로 줄 수 있는 칸 (지금은 H 와 V_H 가 같은 값)
    P.C0PastVisReal = 1 - 0.6;                   % H 가 보일 때 C0 과거 비중
    P.C0PastVisVirtual = 1 - 0.6;                % V_H 가 보일 때 C0 과거 비중
    P.ShapePastVirtual = [0.4 0.7 0.8];          % V_H 의 C1~C3 과거 비중
end
