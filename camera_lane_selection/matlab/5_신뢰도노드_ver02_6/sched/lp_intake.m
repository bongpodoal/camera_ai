function Wk = lp_intake(Wk, in, P)
%#codegen
% [노드 Intake] T7 입력 해석: 프레임 번호, 차선별 측정 C0(m)와 원 상태 r (1 H 실제 검출 · 2 L 약한 검출(coast) · 3 없음)
    m0 = [in.tl(1), in.tr(1)];
    isReal = [in.srcL == 1, in.srcR == 1];
    isCo = [in.srcL == 2, in.srcR == 2] & ~isnan(m0);
    m = m0;  r = 3 * ones(1, 2);
    for s = 1:2
        if isReal(s)
            r(s) = 1;
        elseif P.CoastL && isCo(s)
            r(s) = 2;
        else
            m(s) = NaN;
        end
    end
    Wk.f = in.frame;  Wk.m = m;  Wk.r = r;
end
