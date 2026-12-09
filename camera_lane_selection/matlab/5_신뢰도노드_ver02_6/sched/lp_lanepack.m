function Wk = lp_lanepack(Wk)
%#codegen
% [노드 LanePack] 좌/우 차선 후처리 출력 정리: left/right = [C0 (C1 C2 C3)], 점수 = 올림(u), lost 차선은 NaN.
    sl = Wk.sh(1, :);  sr = Wk.sh(2, :);
    if isnan(Wk.xnew(1)), sl(:) = NaN; end
    if isnan(Wk.xnew(2)), sr(:) = NaN; end
    Wk.left = [Wk.xnew(1), sl];
    Wk.right = [Wk.xnew(2), sr];
    Wk.scoreL = ceil(Wk.u(1) - 1e-9);  Wk.scoreR = ceil(Wk.u(2) - 1e-9);
end
