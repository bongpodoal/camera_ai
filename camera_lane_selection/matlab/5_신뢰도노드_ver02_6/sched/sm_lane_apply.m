function Wk = sm_lane_apply(S, Wk, P, s, code)
%#codegen
% [상태 동작: 차선 s] 차선 s 가 상태 code(0 X · 1 H · 2 L · 3 V_H · 4 V_L)에 있을 때 하는 일: 상태 코드, 안 보인 시간의 합, 점수(10 - 10·ΣΔt/MaxHold, 올림), lost 이면 C0 = NaN.
    if code == 0
        Wk.newSt(s) = 0;
        if ~isnan(Wk.xnew(s)), Wk.newSig(s) = sm_newsig(S.sig(s), S.st(s), Wk.ty(s), Wk.dt, P); end     % 시간 초과로 lost
        Wk.xnew(s) = NaN;  Wk.u(s) = 0;
    else
        Wk.newSt(s) = code;  Wk.newSig(s) = sm_newsig(S.sig(s), S.st(s), Wk.ty(s), Wk.dt, P);
        Wk.u(s) = max(10 * (1 - Wk.newSig(s) / P.MaxHold), 1e-3);
    end
end
