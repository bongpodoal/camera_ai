function Wk = sm_lane_conditions(S, Wk, P)
%#codegen
% [전이 조건: 차선] 이번 프레임 값(Wk.ty·Wk.xnew)과 이전 기억(S.st·S.sig)으로 차선별 다음 상태를 정하는 조건 플래그를 만든다 (정확히 하나만 true).
%   isLost: 값이 없거나(xnew=NaN) 안 보인 시간의 합이 MaxHold 를 넘음 · isH: 실제 검출 · isVH: 반대쪽 H 로 만든 가상(높음) · isL: 약한 검출(coast) · isVL: 가상(낮음)/값 없음 -> 직전 값 유지
    Wk.newSt = zeros(1, 2);  Wk.newSig = S.sig;  Wk.u = zeros(1, 2);
    for s = 1:2
        hasX = ~isnan(Wk.xnew(s));  ty = Wk.ty(s);
        lost = ~hasX;
        if hasX && sm_newsig(S.sig(s), S.st(s), ty, Wk.dt, P) > P.MaxHold, lost = true; end
        Wk.isLost(s) = lost;  Wk.isH(s) = ~lost && ty == 1;  Wk.isVH(s) = ~lost && ty == 3;  Wk.isL(s) = ~lost && ty == 2;  Wk.isVL(s) = ~lost && ty ~= 1 && ty ~= 2 && ty ~= 3;
    end
end
