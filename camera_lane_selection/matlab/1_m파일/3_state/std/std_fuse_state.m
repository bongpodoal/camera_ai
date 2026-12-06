function [res, Sout] = std_fuse_state(Cl, nC, S1, pred, pick)
%#codegen
% ④-e 융합 · 상태 판정 · 가상 차선 · 예측 유지: 고른 선을 이전 예측과 융합(both) / 한쪽만이면 반대쪽을 가상 차선(left_only·right_only) / 둘 다 없으면 예측 유지(coast, 최대 20프레임) / 그 외 lost
    cfg = std_cfg(); have = pred(28) > 0; pL = std_ln(pred(1:9)); pR = std_ln(pred(10:18)); S = struct('v', S1(1) > 0, 'W', S1(20), 'coast', S1(21), 'conf', S1(22), 'vL', S1(23) > 0, 'vR', S1(24) > 0, 'hL', S1(25), 'hR', S1(26), 'gL', S1(27), 'gR', S1(28));
    gL = pL; gR = pR; if have && S.vL, gL = std_ln0(); end, if have && S.vR, gR = std_ln0(); end
    Wprev = S.W;   % 차로 폭 기억(11-26): 초기화돼도 마지막 폭 유지
    FL = std_ln0(); FR = std_ln0(); state = 5; srcL = 0; srcR = 0; W = Wprev; lid = 0; rid = 0; conf = 0; coast = 0; hL = 0; hR = 0;
    g0L = 0; g0R = 0; if S.v, g0L = S.gL; g0R = S.gR; end, gL0 = 0; gR0 = 0;           % a0 변화 제한 연속 유지 수
    mL = std_ln(S1(29:37)); mR = std_ln(S1(38:46)); nF = S1(47) + 1; vOn = nF > cfg.GateWarm;   % 가상선 조건: 마지막 실측 선, 처음 GateWarm 프레임은 검사 안 함
    iL = pick(1); iR = pick(2); k = pick(3); j = pick(4); side = pick(5);
    if iL > 0
        [FL, fl] = std_fuse(std_ln(Cl(iL, :)), gL, cfg); [FR, fr] = std_fuse(std_ln(Cl(iR, :)), gR, cfg); state = 1; srcL = 1 + fl; srcR = 1 + fr;
        [FL, srcL, gL0] = std_a0gate(FL, srcL, pL, g0L, cfg); [FR, srcR, gR0] = std_a0gate(FR, srcR, pR, g0R, cfg);
        [ok, X] = std_common(FL, FR); if ok && (srcL == 1 || srcL == 2) && (srcR == 1 || srcR == 2), Wm = mean(std_ev(FL, X) - std_ev(FR, X)); if ~S.v, W = Wm; else, W = 0.8 * Wprev + 0.2 * Wm; end, end
        lid = Cl(iL, 9); rid = Cl(iR, 9); conf = (Cl(iL, 8) + Cl(iR, 8)) / 2;
    elseif j > 0
        if side > 0, iL = k; iR = j; else, iL = j; iR = k; end
        [FL, fl] = std_fuse(std_ln(Cl(iL, :)), gL, cfg); [FR, fr] = std_fuse(std_ln(Cl(iR, :)), gR, cfg); state = 1; srcL = 1 + fl; srcR = 1 + fr;
        [FL, srcL, gL0] = std_a0gate(FL, srcL, pL, g0L, cfg); [FR, srcR, gR0] = std_a0gate(FR, srcR, pR, g0R, cfg);
        [ok, X] = std_common(FL, FR);
        if ok && (srcL == 1 || srcL == 2) && (srcR == 1 || srcR == 2), Wm = mean(std_ev(FL, X) - std_ev(FR, X)); if Wm >= cfg.WidthMin && Wm <= cfg.WidthMax, if ~S.v, W = Wm; else, W = 0.8 * Wprev + 0.2 * Wm; end, end, end
        lid = Cl(iL, 9); rid = Cl(iR, 9); conf = (Cl(iL, 8) + Cl(iR, 8)) / 2;
    elseif k > 0
        h0L = 0; h0R = 0; if S.v, h0L = S.hL; h0R = S.hR; end
        if side > 0
            [FL, fl] = std_fuse(std_ln(Cl(k, :)), gL, cfg); srcL = 1 + fl; [FL, srcL, gL0] = std_a0gate(FL, srcL, pL, g0L, cfg); [FR, hR] = std_virt(pR, h0R, -1, FL, Wprev, cfg); state = 2; srcR = 3; [FR, srcR] = std_vgate(FR, srcR, mR, vOn, cfg); lid = Cl(k, 9);
        else
            [FR, fr] = std_fuse(std_ln(Cl(k, :)), gR, cfg); srcR = 1 + fr; [FR, srcR, gR0] = std_a0gate(FR, srcR, pR, g0R, cfg); [FL, hL] = std_virt(pL, h0L, 1, FR, Wprev, cfg); state = 3; srcL = 3; [FL, srcL] = std_vgate(FL, srcL, mL, vOn, cfg); rid = Cl(k, 9);
        end
        conf = Cl(k, 8);
    elseif have && S.coast < cfg.MaxCoast
        FL = std_ln(S1(2:10)); FR = std_ln(S1(11:19)); state = 4;   % 차선이 하나도 안 잡히면 이전 차선을 옮기지 않고 그대로 (MaxCoast 10프레임 = 2 s 까지, 11-25)
        srcL = 4; srcR = 4; coast = S.coast + 1; conf = S.conf * 0.7;
    end
    c0L = S1(48); c0R = S1(49);   % 출력이 없어 상태가 비워져도 범위 밖 연속 수는 이어감
    [FL, FR, srcL, srcR, cL1, cR1] = std_range(FL, FR, srcL, srcR, pL, pR, c0L, c0R, Wprev, cfg);   % a0 범위 검사(11-25)
    nmL = mL; nmR = mR; if srcL == 1 || srcL == 2, nmL = FL; end, if srcR == 1 || srcR == 2, nmR = FR; end   % 마지막 실측 선 기억 (가상선·예측·유지 선은 제외, 차선이 끊겨도 남음)
    if ~FL.v, Sout = std_S0(); Sout(20) = W; Sout(29:49) = [std_lnv(nmL) std_lnv(nmR) nF cL1 cR1];
    else, Sout = [1 std_lnv(FL) std_lnv(FR) W coast conf double(srcL == 3) double(srcR == 3) hL hR gL0 gR0 std_lnv(nmL) std_lnv(nmR) nF cL1 cR1]; end
    res = [state srcL srcR std_lnv(FL) std_lnv(FR) W conf lid rid];
end
