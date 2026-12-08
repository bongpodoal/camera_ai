function [S, out] = lane_path_step_cg(S, in, P)
%#codegen
% LANE_PATH_STEP_CG  MATLAB Coder 진입점. 좌우 최종 차선(C0~C3, 점수, 상태)에서 진행 경로를 만든다 = 유효한 중앙선, 유효하지 않으면 직전 유효 중앙선을 P.HoldSec(2초) 동안 유지.
%   중앙선 규칙(lane_center_step_cg): 단순 평균, 점수 min.  유효(11-15 확정 R2) = 좌우 모두 상태가 {H, V_H, V_L} (P.AllowH/VH/VL/L 로 바꿈; 점수 조건은 쓰지 않음).   자차 운동 보정은 기본 꺼짐 (입력 in.speed, in.yaw 만 열어 둠).
% 입력 in (모두 double): left, right (1x4 최종 [C0 C1 C2 C3], lost 면 NaN) · scoreL, scoreR · W(T7 차로 폭) · statusL, statusR (0 X,1 H,2 L,3 V_H,4 V_L)
%                        dt (이전 프레임과의 간격 초, 모르면 NaN -> 1/FPS) · speed (m/s, 없으면 NaN) · yaw (rad/s, 없으면 NaN)
% 출력 out: path 1x4 (진행 경로 [C0 C1 C2 C3], 없으면 NaN) · pathState (0 없음, 1 유효, 2 유지, 3 직진 보정, 4 H 차선 확정) · pathAge (마지막 유효 후 경과 초) · pathXMax (경로가 유효한 X 최댓값 m)
%           pathRaw 1x4 (시작점·속도 제한 전 경로) · c0lim (1 = 시작점(C0) 제한이 걸림) · slewed (1 = 속도 제한이 걸림)
%           center 1x4 · centerState (0 lost,1 both,2 left_only,3 right_only) · centerScore · centerValid(H/H, 점수 10 기준) · pathValid(이 함수의 유효 규칙) · pathCat (유효 범주: 1 H/H, 2 V_H 포함, 3 V_L 포함, 4 L 포함, 5 H 차선 확정(직진 보정 후), 0 유효 아님)
    dt = in.dt;
    if isnan(dt), dt = 1 / P.FPS; end
    if dt <= 0 || dt > P.MaxDt                                  % 프레임이 건너뛰었거나 역행 -> 유지 상태 지움
        S.have = false;  S.age = 0;  S.pose = zeros(1, 3);  S.lastC = nan(1, 4);  S.prevOk = false;  S.noneAge = 0;  S.fb = false;
    end
    cen = lane_center_step_cg(in.left, in.right, in.scoreL, in.scoreR, in.W, in.statusL, in.statusR);
    path = nan(1, 4);  pst = 0;  xmax = NaN;  age = 0;
    pv = 0;  pcat = 0;
    if cen.state == 1 && allow_cg(in.statusL, P) && allow_cg(in.statusR, P)
        pv = 1;  pcat = 1;
        if in.statusL == 3 || in.statusR == 3, pcat = 2; end
        if in.statusL == 4 || in.statusR == 4, pcat = 3; end
        if in.statusL == 2 || in.statusR == 2, pcat = 4; end
    end
    hl = in.statusL == 1 && ~any(isnan(in.left));                   % 직진 보정용: 왼쪽/오른쪽 차선이 실제 검출(H)인가
    hr = in.statusR == 1 && ~any(isnan(in.right));
    if pv == 1
        path = cen.center;  pst = 1;  xmax = P.XMax;
        S.lastC = cen.center;  S.have = true;  S.age = 0;  S.pose = zeros(1, 3);
        S.noneAge = 0;  S.fb = false;
    else
        if S.have
            S.age = S.age + dt;
            age = S.age;
            if P.EgoComp && ~isnan(in.speed) && ~isnan(in.yaw)  % 자차 운동 누적 (정해진 호 적분): pose = [dx dy psi]
                pm = S.pose(3) + in.yaw * dt / 2;
                S.pose = [S.pose(1) + in.speed * dt * cos(pm), S.pose(2) + in.speed * dt * sin(pm), S.pose(3) + in.yaw * dt];
            end
            if S.age <= P.HoldSec + 1e-9
                if P.EgoComp && any(S.pose ~= 0)
                    [path, xmax] = move_cg(S.lastC, S.pose, P.XMin, P.XMax);
                else
                    path = S.lastC;  xmax = P.XMax;
                end
                if ~any(isnan(path)), pst = 2; else, pst = 0; end
            end
        end
        if pst == 0                                                 % 유효 경로도 유지 경로도 없음
            S.noneAge = S.noneAge + dt;
            if P.StraightOn && (S.fb || S.noneAge >= P.StraightAfter - 1e-9)
                S.fb = true;                                        % 직진 보정 모드: 유효 경로(R2)가 다시 나올 때까지
                age = 0;  xmax = P.XMax;
                if hl || hr                                         % 한쪽 이상이 H -> 그 차선으로 경로 확정 (양쪽 H 면 평균, 한쪽만이면 그 차선 ± W/2)
                    if hl && hr
                        path = (in.left + in.right) / 2;
                    elseif hl
                        path = in.left;  path(1) = in.left(1) - in.W / 2;
                    else
                        path = in.right;  path(1) = in.right(1) + in.W / 2;
                    end
                    pst = 4;  pcat = 5;
                    S.lastC = path;  S.have = true;  S.age = 0;  S.pose = zeros(1, 3);
                else                                                % 그 외에는 직진: Y = 0 (차량 중앙)
                    path = zeros(1, 4);  pst = 3;
                end
            end
        else
            S.noneAge = 0;
        end
    end
    pathRaw = path;  slewed = 0;  c0lim = 0;
    if pst > 0 && (isfinite(P.C0Rate) || isfinite(P.C0Max))     % 시작점(C0) 제한: C0 변화 속도와 크기를 제한하고, X = SlewX(3.5, 5, 7 m)에서는 원래 경로를 지나도록 C1~C3 를 다시 맞춤
        y0 = path(1);
        if S.prevOk && isfinite(P.C0Rate)
            y0 = min(max(y0, S.prevPath(1) - P.C0Rate * dt), S.prevPath(1) + P.C0Rate * dt);
        end
        y0 = min(max(y0, -P.C0Max), P.C0Max);
        if abs(y0 - path(1)) > 1e-12
            xs = P.SlewX(:);
            yt = path(1) + path(2) * xs + path(3) * xs .^ 2 + path(4) * xs .^ 3;
            A3 = [xs, xs .^ 2, xs .^ 3];
            c123 = A3 \ (yt - y0);
            path = [y0, c123(1), c123(2), c123(3)];
            c0lim = 1;
        end
    end
    % 속도 제한: 직전 프레임에 경로가 있었으면 연속 프레임 사이 변화를 SlewRate*dt 로 제한
    if pst > 0 && S.prevOk && isfinite(P.SlewRate)
        d = path - S.prevPath;
        m = 0;
        for q = 1:3
            xq = P.SlewX(q);
            m = max(m, abs(d(1) + d(2) * xq + d(3) * xq ^ 2 + d(4) * xq ^ 3));
        end
        lim = P.SlewRate * dt;
        if m > lim
            path = S.prevPath + d * (lim / m);  slewed = 1;
        end
    end
    if pst > 0, S.prevPath = path;  S.prevOk = true; else, S.prevOk = false; end
    out.path = path;
    out.pathRaw = pathRaw;
    out.slewed = slewed;
    out.c0lim = c0lim;
    out.pathState = pst;
    out.pathAge = age;
    out.pathXMax = xmax;
    out.center = cen.center;
    out.centerState = cen.state;
    out.centerScore = cen.score;
    out.centerValid = cen.valid;
    out.pathValid = pv;
    out.pathCat = pcat;
end

function ok = allow_cg(st, P)
%#codegen
% 상태 코드(0 X,1 H,2 L,3 V_H,4 V_L)가 유효로 인정되는 집합에 있는가
    ok = (st == 1 && P.AllowH) || (st == 3 && P.AllowVH) || (st == 4 && P.AllowVL) || (st == 2 && P.AllowL);
end

function [cv, xmax] = move_cg(cs, pose, xmin, xmax0)
% 고정 크기 판: 점 71개(3.5~7 m, 0.05 m 간격). 범위 밖 점은 지우는 대신 식의 행을 0 으로 둠 (최소제곱 결과가 같음)
    n = 71;  Xo = zeros(n, 1);  use = false(n, 1);
    for i = 1:n
        Xo(i) = xmin + 0.05 * (i - 1);  use(i) = Xo(i) <= xmax0 + 1e-9;
    end
    Yo = cs(1) + cs(2) * Xo + cs(3) * Xo .^ 2 + cs(4) * Xo .^ 3;
    px = Xo - pose(1);  py = Yo - pose(2);
    xn = cos(pose(3)) * px + sin(pose(3)) * py;
    yn = -sin(pose(3)) * px + cos(pose(3)) * py;
    A = zeros(n, 4);  y = zeros(n, 1);  cnt = 0;  xm = -inf;
    for i = 1:n
        if use(i) && xn(i) >= xmin
            A(i, :) = [xn(i) ^ 3, xn(i) ^ 2, xn(i), 1];  y(i) = yn(i);  cnt = cnt + 1;  xm = max(xm, xn(i));
        end
    end
    cv = nan(1, 4);  xmax = NaN;
    if cnt >= 8
        p = A \ y;
        cv = [p(4), p(3), p(2), p(1)];
        xmax = xm;
    end
end
