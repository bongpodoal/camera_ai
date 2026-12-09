function ns = sm_newsig(sig, st, ty, dt, P)
%#codegen
% 안 보인 시간의 합 ΣΔt 의 다음 값: 처음/lost 뒤(st=0)면 0 · 실제 검출(H)이면 0 · V_H 는 쌓지 않음(VHBudget 까지) · 그 외(L, V_L)는 + dt
    if st == 0
        ns = 0;
    elseif ty == 1
        ns = 0;
    elseif ty == 3
        ns = max(sig, min(sig + dt, P.VHBudget));
    else
        ns = sig + dt;
    end
end
