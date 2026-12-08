function [res, Sout] = std_fuse_state(Cl, nC, S1, pred, pick)
%#codegen
% ④-e 융합 · 상태 판정 · 가상 차선 · 예측 유지: 고른 선을 이전 예측과 융합(both) / 한쪽만이면 반대쪽을 가상 차선(left_only·right_only) / 둘 다 없으면 예측 유지(coast, 최대 20프레임) / 그 외 lost
    cfg = std_cfg(); have = pred(28) > 0; pL = std_ln(pred(1:9)); pR = std_ln(pred(10:18)); S = struct('v', S1(1) > 0, 'W', S1(20), 'coast', S1(21), 'conf', S1(22), 'vL', S1(23) > 0, 'vR', S1(24) > 0, 'hL', S1(25), 'hR', S1(26), 'gL', S1(27), 'gR', S1(28));
    gL = pL; gR = pR; if have && S.vL, gL = std_ln0(); end, if have && S.vR, gR = std_ln0(); end
    Wprev = S.W;   % 차로 폭 기억(11-26): 초기화돼도 마지막 폭 유지
    FL = std_ln0(); FR = std_ln0(); state = 5; srcL = 0; srcR = 0; W = Wprev; lid = 0; rid = 0; conf = 0; coast = 0; hL = 0; hR = 0;
    g0L = 0; g0R = 0; if S.v, g0L = S.gL; g0R = S.gR; end, gL0 = g0L; gR0 = g0R;       % a0 변화 제한 연속 유지 수 ((12-06) 후보 없는 프레임에서 0 으로 되돌리지 않음)
    fL0 = S.v && S1(50) > 0; fR0 = S.v && S1(51) > 0; kL = S1(52); kR = S1(53); bN = S1(54); nW = S1(55); Wh = S1(56:75);   % (12-06) 가상선에서 이어진 선 · 마지막 실측 뒤 프레임 수 · 두 선 비실측 연속 수 · 폭 기록
    mL = std_ln(S1(29:37)); mR = std_ln(S1(38:46)); nF = S1(47) + 1; vOn = nF > cfg.GateWarm;   % 가상선 조건: 마지막 실측 선, 처음 GateWarm 프레임은 검사 안 함
    iL = pick(1); iR = pick(2); k = pick(3); j = pick(4); side = pick(5);
    if iL > 0
        [FL, fl] = std_fuse(std_ln(Cl(iL, :)), gL, cfg); [FR, fr] = std_fuse(std_ln(Cl(iR, :)), gR, cfg); state = 1; srcL = 1 + fl; srcR = 1 + fr;
        [FL, srcL, gL0] = std_a0gate(FL, srcL, pL, g0L, fL0, cfg); [FR, srcR, gR0] = std_a0gate(FR, srcR, pR, g0R, fR0, cfg);
        [ok, X] = std_common(FL, FR); if ok && (srcL == 1 || srcL == 2) && (srcR == 1 || srcR == 2), Wm = mean(std_ev(FL, X) - std_ev(FR, X)); [W, Wh, nW] = std_wupd(W, Wm, Wh, nW, std_ln(Cl(iL, :)), std_ln(Cl(iR, :)), S.v, Wprev, cfg); end
        lid = Cl(iL, 9); rid = Cl(iR, 9); conf = (Cl(iL, 8) + Cl(iR, 8)) / 2;
    elseif j > 0
        if side > 0, iL = k; iR = j; else, iL = j; iR = k; end
        [FL, fl] = std_fuse(std_ln(Cl(iL, :)), gL, cfg); [FR, fr] = std_fuse(std_ln(Cl(iR, :)), gR, cfg); state = 1; srcL = 1 + fl; srcR = 1 + fr;
        [FL, srcL, gL0] = std_a0gate(FL, srcL, pL, g0L, fL0, cfg); [FR, srcR, gR0] = std_a0gate(FR, srcR, pR, g0R, fR0, cfg);
        [ok, X] = std_common(FL, FR);
        if ok && (srcL == 1 || srcL == 2) && (srcR == 1 || srcR == 2), Wm = mean(std_ev(FL, X) - std_ev(FR, X)); [W, Wh, nW] = std_wupd(W, Wm, Wh, nW, std_ln(Cl(iL, :)), std_ln(Cl(iR, :)), S.v, Wprev, cfg); end   % [12-07] 폭 범위(2.5~5.0 m) 검사 제거
        lid = Cl(iL, 9); rid = Cl(iR, 9); conf = (Cl(iL, 8) + Cl(iR, 8)) / 2;
    elseif k > 0
        h0L = 0; h0R = 0; if S.v, h0L = S.hL; h0R = S.hR; end
        if side > 0
            [FL, fl] = std_fuse(std_ln(Cl(k, :)), gL, cfg); srcL = 1 + fl; [FL, srcL, gL0] = std_a0gate(FL, srcL, pL, g0L, fL0, cfg); [FR, hR] = std_virt(pR, h0R, -1, FL, Wprev, cfg); state = 2; srcR = 3; [FR, srcR] = std_vgate(FR, srcR, mR, vOn && (kR < cfg.OldMax || (abs(FR.p(1)) < cfg.VMinOff && abs(mR.p(1)) >= cfg.VMinOff)), cfg); lid = Cl(k, 9);   % (12-06) 옛 선은 실측 뒤 1 s 안만 (가상선이 1.2 m 안쪽이면 예외)
            if srcR == 3 && mR.v && FR.v, FR.p(2:4) = mR.p(2:4); end   % [12-07 방안 2] 가상선 모양 = 마지막 실측 자기 선
            if pR.v && kR < cfg.HoldOwnN, FR = pR; srcR = 4; end   % (12-06) 최근 실측한 쪽은 가상선 대신 자기 선 예측 유지
        else
            [FR, fr] = std_fuse(std_ln(Cl(k, :)), gR, cfg); srcR = 1 + fr; [FR, srcR, gR0] = std_a0gate(FR, srcR, pR, g0R, fR0, cfg); [FL, hL] = std_virt(pL, h0L, 1, FR, Wprev, cfg); state = 3; srcL = 3; [FL, srcL] = std_vgate(FL, srcL, mL, vOn && (kL < cfg.OldMax || (abs(FL.p(1)) < cfg.VMinOff && abs(mL.p(1)) >= cfg.VMinOff)), cfg); rid = Cl(k, 9);
            if srcL == 3 && mL.v && FL.v, FL.p(2:4) = mL.p(2:4); end   % [12-07 방안 2]
            if pL.v && kL < cfg.HoldOwnN, FL = pL; srcL = 4; end
        end
        conf = Cl(k, 8);
    elseif have && S.coast < cfg.MaxCoast
        FL = std_ln(S1(2:10)); FR = std_ln(S1(11:19)); state = 4;   % 차선이 하나도 안 잡히면 이전 차선을 옮기지 않고 그대로 (MaxCoast 10프레임 = 2 s 까지, 11-25)
        srcL = 4; srcR = 4; coast = S.coast + 1; conf = S.conf * 0.7;
    end
    c0L = S1(48); c0R = S1(49);   % 출력이 없어 상태가 비워져도 범위 밖 연속 수는 이어감
    [FL, FR, srcL, srcR, cL1, cR1] = std_range(FL, FR, srcL, srcR, pL, pR, c0L, c0R, Wprev, cfg);   % a0 범위 검사(11-25)
    if srcL == 4 && fL0, srcL = 3; end   % [12-07] 가상선에서 이어진 선은 추정(실선)으로 유지하지 않고 계속 가상선(점선)으로
    if srcR == 4 && fR0, srcR = 3; end
    if (srcL == 1 || srcL == 2) && (srcR == 1 || srcR == 2) && FL.v && FR.v && abs(std_ang(FL) - std_ang(FR)) > cfg.ParAng   % [12-07] 좌우 평행 검사: X=4.5 m 각도 차 > 15도면 직전 자기 선과 더 달라진 쪽을 버리고 반대편 평행 가상선으로
        dL = abs(std_ang(FL)); if pL.v, dL = abs(std_ang(FL) - std_ang(pL)); end
        dR = abs(std_ang(FR)); if pR.v, dR = abs(std_ang(FR) - std_ang(pR)); end
        if dR >= dL, [FR, ~] = std_virt(pR, 0, -1, FL, Wprev, cfg); srcR = 3; else, [FL, ~] = std_virt(pL, 0, 1, FR, Wprev, cfg); srcL = 3; end
        W = Wprev; Wh = S1(56:75); nW = S1(55);   % 이 프레임의 폭 측정은 무효
    end
    % [12-07] 평행 규칙(src 4 가 반대쪽 모양 따름) 끔 · 가상선 a0 이동 제한(VRate) 끔
    if srcL == 3 && FL.v && FR.v && srcR ~= 3 && srcR ~= 0, FL.p = [FR.p(1) + Wprev, FR.p(2:4)]; end   % [12-07] 가상선 = 반대편 선의 완전한 평행 이동: a0 = 반대편 a0 ± 기억 폭 W, a1~a3 = 반대편
    if srcR == 3 && FL.v && FR.v && srcL ~= 3 && srcL ~= 0, FR.p = [FL.p(1) - Wprev, FL.p(2:4)]; end
    if cfg.HoldAng > 0                                                               % (12-08 v2 보강 3, 끔) 유지 선(내부 4)이 X = 3 m 에서 MaxAng 도 넘게 꺾였으면 반대편 실측 선의 평행 가상선으로
        if srcL == 4 && FL.v && abs(std_a3(FL)) > cfg.MaxAng && FR.v && (srcR == 1 || srcR == 2), FL.p = [FR.p(1) + Wprev, FR.p(2:4)]; srcL = 3; end
        if srcR == 4 && FR.v && abs(std_a3(FR)) > cfg.MaxAng && FL.v && (srcL == 1 || srcL == 2), FR.p = [FL.p(1) - Wprev, FL.p(2:4)]; srcR = 3; end
    end
    if srcL == 3 && FL.v && FR.v && srcR ~= 3 && srcR ~= 0 && FL.p(1) < cfg.VMin, FL.p(1) = max(-FR.p(1), cfg.VMin); end    % (12-08 v2 보강 1) 가상선 하한: 가상선이 차 반폭(VMin 0.9 m) 안쪽이나 반대편이면
    if srcR == 3 && FL.v && FR.v && srcL ~= 3 && srcL ~= 0 && FR.p(1) > -cfg.VMin, FR.p(1) = min(-FL.p(1), -cfg.VMin); end  %   반대편 실측 선과 차 중심 대칭 위치로
    mL1 = srcL == 1 || srcL == 2; mR1 = srcR == 1 || srcR == 2;
    if ~(mL1 && mR1), Wh(20) = 0; end   % [12-07 폭 갱신] 양쪽 실측이 끊기면 연속 프레임 수 0
    if Wh(18) > 0, Wh(19) = 0; else, Wh(19) = Wh(19) + 1; end, Wh(18) = 0;          % [12-07 폭 초기화] Wh(19) = 마지막 W 갱신 뒤 프레임 수 (Wh(18) = 이번 프레임 갱신 표시)
    if Wh(19) >= cfg.WReset, W = cfg.Wnom; Wh(19) = 0; end                            %   WReset(100) 프레임 넘게 갱신 없으면 W = Wnom(3.5 m)
    kL1 = min(kL + 1, 99); kR1 = min(kR + 1, 99); if mL1, kL1 = 0; end, if mR1, kR1 = 0; end   % (12-06) 마지막 실측 뒤 프레임 수
    bN1 = 0; if FL.v && ~mL1 && ~mR1, bN1 = bN + 1; end                                   % (12-06) 두 선 모두 비실측 연속 수, BothMax(1 s) 넘으면 차선 없음
    if bN1 > cfg.BothMax, FL = std_ln0(); FR = std_ln0(); srcL = 0; srcR = 0; bN1 = 0; end
    nmL = mL; nmR = mR; if srcL == 1 || srcL == 2, nmL = FL; end, if srcR == 1 || srcR == 2, nmR = FR; end   % 마지막 실측 선 기억 (가상선·예측·유지 선은 제외, 차선이 끊겨도 남음)
    fL1 = srcL == 3 || (srcL == 4 && fL0); fR1 = srcR == 3 || (srcR == 4 && fR0);         % (12-06) 가상선에서 이어진 선 표시
    if ~FL.v, Sout = std_S0(); Sout(20) = W; Sout(29:49) = [std_lnv(nmL) std_lnv(nmR) nF cL1 cR1]; Sout(52:53) = [kL1 kR1]; Sout(55:75) = [nW Wh];
    else, Sout = [1 std_lnv(FL) std_lnv(FR) W coast conf double(srcL == 3) double(srcR == 3) hL hR gL0 gR0 std_lnv(nmL) std_lnv(nmR) nF cL1 cR1 double(fL1) double(fR1) kL1 kR1 bN1 nW Wh]; end
    res = [state srcL srcR std_lnv(FL) std_lnv(FR) W conf lid rid];
end
