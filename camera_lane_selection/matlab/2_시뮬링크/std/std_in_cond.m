function item = std_in_cond(frameIn, nCand, candP, candXr, candConf, dtIn, speed, yaw)
%#codegen
% ① 입력 정리: 후보 개수 제한(0~8), dt·속도 기본값 처리, 헤딩 변화량(dpsi) 계산 → 한 프레임 묶음(61)
%    item = [frame nC dt v dpsi  P(8×4 열우선 32)  Xr(8×2 열우선 16)  Conf(8)]
    persistent yawPrev
    if isempty(yawPrev), yawPrev = NaN; end
    cfg = std_cfg(); nC = 0; if isfinite(nCand), nC = min(max(floor(nCand), 0), 8); end
    dt = 1 / cfg.FPS; if isfinite(dtIn) && dtIn > 0, dt = dtIn; end
    vE = cfg.Speed; if isfinite(speed), vE = speed; end
    dpsi = 0; if isfinite(yaw), if isfinite(yawPrev), dpsi = (mod(yaw - yawPrev + 180, 360) - 180) * pi / 180; end, yawPrev = yaw; end
    P = zeros(8, 4); X = zeros(8, 2); C = zeros(8, 1);
    for q = 1:nC, P(q, :) = candP(q, :); X(q, :) = candXr(q, :); C(q) = candConf(q); end
    item = [frameIn nC dt vE dpsi P(:)' X(:)' C(:)'];
end
