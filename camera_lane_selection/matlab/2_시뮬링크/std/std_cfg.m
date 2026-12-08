function cfg = std_cfg()
%#codegen
% 상수 설정 (선정 nearest + AxisSingle + 가상선 prev 로 고정)
% [12-08] WeakConf 0.2 · 추적 게이트(TGate 0.3 m, TGConf 0.12, TGSpan 1.5 m) · MaxAng 12도 · MinOff 0.9 m · 가상선 하한 VMin 0.9 m · AngDiff inf(끔) · HoldAng 0(끔) — lane_std_core.m 12-08 v2 와 같음
% [12-07] A0Abs·RangeMax 1e6 (사실상 끔) · WeakConf 0.25 · WeakSpan 2.5 m · ParAng 15도(좌우 평행 검사) · OutMax 2.75 m(출력 a0 제한) · WReset 100(W 가 100프레임 갱신 없으면 Wnom 으로) · Wnom 3.0 m (이전 3.5)
    cfg = struct('FPS', 5, 'Speed', 1.0, 'Alpha', 0.7, 'Gate', 0.6, 'MaxCoast', 25, 'LinConf', 0.35, 'AxisX', 6, 'WidthMin', 2.5, 'WidthMax', 5.0, 'Wnom', 3.0, ...
        'HoldMax', 10, 'SlopeBlend', 0.8, 'GapTol', 0.3, 'MinRun', 1, ...
        'A0Gate', 0, 'A1Gate', 0, 'A0Abs', 1e6, 'A0HoldMax', 10, ...  실측 선 변화 제한(11-25): a0 가 직전 선과 0.5 m 이상(11-25 에 1 → 0.5) 다르면 직전 선 유지, 0.5 m 이상 차이가 10프레임(2 s, 11-25 에 1 → 2 s) 넘게 계속되면 새 선 인정 (A0Gate·A1Gate = 0 끔)
        'VGate', 0.1, 'GateWarm', 50, 'RangeMax', 1e6, 'RangeHold', 5, ...
        'WeakConf', 0.2, 'WeakSpan', 2.5, 'StrongConf', 0.25, 'StrongSpan', 3.0, ...   % (12-06) 약한 후보 버림 · 가상선에서 이어진 선은 강한 후보 바로 받음 · (12-08) WeakConf 0.25 → 0.2
        'TGate', 0.3, 'TGConf', 0.12, 'TGSpan', 1.5, 'MaxAng', 12, 'MinOff', 0.9, 'VMin', 0.9, 'AngDiff', inf, 'AngSoft', 8, 'HoldAng', 0, ...   % (12-08) 추적 게이트 · X = 3 m 각도 제한(도) · 차 밑 제외 · 가상선 하한 · (끔) 각도 변화 제한 · (끔) 유지 선 각도 검사
        'BothMax', 5, 'HoldOwnN', 5, 'VRate', 0.1, 'WConf', 0.2, 'WSpan', 2.5, 'WMinN', 5, 'WTol', 0.6, 'OldMax', 5, 'VMinOff', 1.2, 'ParAng', 15, 'OutMax', 2.75, 'WReset', 100);   % (12-06) 두 선 모두 비실측 최대 5프레임 · 실측 뒤 5프레임 안 놓친 쪽 자기 선 유지 · 가상선 a0 프레임당 0.1 m · 폭 학습 조건·최소 개수 · 짝 폭 허용차 · 옛 선 1 s · 가상선 1.2 m 안쪽 가드   % RangeMax·RangeHold(11-25): 실측 선 a0 가 왼쪽 0~3 m · 오른쪽 −3~0 m(11-25 에 4 → 3) 밖이면 5프레임(1 s) 대기, 그 뒤에도 밖이면 인정   % 가상선 조건(11-25): 가상선 a0 가 마지막 실측 선보다 10% 넘게 다르면 그 실측 선 유지(횟수 제한 없음), 시작·초기화 후 처음 50프레임은 검사 안 함   % 실측 선 변화 제한(11-25 변경): 직전 선과 a0 가 A0Abs 1 m 이상 다르면 직전 선 유지, 1 m 이상 차이가 A0HoldMax 5프레임(1 s) 넘게 계속되면 새 선 인정 (A0Gate·A1Gate = 0 끔)
end
