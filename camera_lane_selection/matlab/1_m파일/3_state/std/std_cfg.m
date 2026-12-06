function cfg = std_cfg()
%#codegen
% 상수 설정 (선정 nearest + AxisSingle + 가상선 prev 로 고정)
    cfg = struct('FPS', 5, 'Speed', 1.0, 'Alpha', 0.7, 'Gate', 0.6, 'MaxCoast', 25, 'LinConf', 0.35, 'AxisX', 6, 'WidthMin', 2.5, 'WidthMax', 5.0, 'Wnom', 3.5, ...
        'HoldMax', 10, 'SlopeBlend', 0.8, 'GapTol', 0.3, 'MinRun', 1, ...
        'A0Gate', 0, 'A1Gate', 0, 'A0Abs', 0.5, 'A0HoldMax', 10, ...  실측 선 변화 제한(11-25): a0 가 직전 선과 0.5 m 이상(11-25 에 1 → 0.5) 다르면 직전 선 유지, 0.5 m 이상 차이가 10프레임(2 s, 11-25 에 1 → 2 s) 넘게 계속되면 새 선 인정 (A0Gate·A1Gate = 0 끔)
        'VGate', 0.1, 'GateWarm', 50, 'RangeMax', 3, 'RangeHold', 5);   % RangeMax·RangeHold(11-25): 실측 선 a0 가 왼쪽 0~3 m · 오른쪽 −3~0 m(11-25 에 4 → 3) 밖이면 5프레임(1 s) 대기, 그 뒤에도 밖이면 인정   % 가상선 조건(11-25): 가상선 a0 가 마지막 실측 선보다 10% 넘게 다르면 그 실측 선 유지(횟수 제한 없음), 시작·초기화 후 처음 50프레임은 검사 안 함   % 실측 선 변화 제한(11-25 변경): 직전 선과 a0 가 A0Abs 1 m 이상 다르면 직전 선 유지, 1 m 이상 차이가 A0HoldMax 5프레임(1 s) 넘게 계속되면 새 선 인정 (A0Gate·A1Gate = 0 끔)
end
