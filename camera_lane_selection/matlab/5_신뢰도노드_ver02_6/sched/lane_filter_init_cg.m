function S = lane_filter_init_cg()
%#codegen
% LANE_FILTER_INIT_CG  프레임 단위 후처리 상태 초기값 (모든 필드 고정 크기). 차선 순서: [왼쪽 오른쪽].
%   C0 필터 상태 + C1~C3 모양 필터 상태. 상태 코드: 0 X(lost) · 1 H · 2 L · 3 V_H · 4 V_L
    S.xo = nan(1, 2);  S.st = zeros(1, 2);  S.sig = zeros(1, 2);  S.rawPrev = 3 * ones(1, 2);  S.measPrev = nan(1, 2);
    S.v = 0;  S.Wh = zeros(1, 20);  S.nW = 0;  S.seen = false;  S.fPrev = NaN;
    S.rc = zeros(1, 2);  S.cand = nan(1, 2);  S.rej = zeros(1, 2);  S.u = zeros(1, 2);  S.vr = zeros(1, 2);
    S.sS = nan(2, 3);  S.sSt = zeros(1, 2);  S.sF = NaN;  S.sHold = 0;  S.sUn = inf(1, 2);  S.sRc = zeros(1, 2);       % 모양 필터 상태
end
