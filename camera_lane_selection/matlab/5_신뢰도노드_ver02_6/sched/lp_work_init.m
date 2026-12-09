function Wk = lp_work_init()
%#codegen
% LP_WORK_INIT  한 프레임을 처리하는 동안 노드(역할) 사이에서 주고받는 중간 변수(Wk). 매 프레임 마지막에 값이 모두 채워지며, 프레임 사이에는 유지되지 않는다(프레임 사이 기억은 S).
    Wk.f = 0;  Wk.m = nan(1, 2);  Wk.r = 3 * ones(1, 2);  Wk.dt = 0.2;  Wk.isG1 = false(1, 2);  Wk.Wuse = 3.5;
    Wk.cur = nan(1, 2);  Wk.ty = zeros(1, 2);  Wk.xnew = nan(1, 2);  Wk.a = nan(1, 2);  Wk.newSt = zeros(1, 2);  Wk.newSig = zeros(1, 2);  Wk.u = zeros(1, 2);
    Wk.sh = nan(2, 3);  Wk.ns = zeros(1, 2);  Wk.sa = nan(1, 2);
    Wk.left = nan(1, 4);  Wk.right = nan(1, 4);  Wk.scoreL = 0;  Wk.scoreR = 0;
    Wk.cenC = nan(1, 4);  Wk.cenState = 0;  Wk.cenScore = 0;  Wk.cenValid = 0;
    Wk.dtp = 0.2;  Wk.pv = 0;  Wk.pcat = 0;  Wk.hl = false;  Wk.hr = false;  Wk.path = nan(1, 4);  Wk.pst = 0;  Wk.xmax = NaN;  Wk.age = 0;
    Wk.pathRaw = nan(1, 4);  Wk.slewed = 0;  Wk.c0lim = 0;
end
