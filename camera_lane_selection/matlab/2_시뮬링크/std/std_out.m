function [valid, frame, srcL, srcR, tl, tr, W] = std_out(ready, f, res)
%#codegen
% ⑨ 출력 정리: 선 상태를 1(실제 검출) / 2(추정) / 0(그 외)로 바꾸고 L1·R1 다항식과 차로 폭을 내보낸다. 확정 전(valid=0)에는 NaN
    valid = ready > 0; frame = NaN; srcL = 0; srcR = 0; tl = nan(1, 4); tr = nan(1, 4); W = NaN;
    if valid
        frame = f; W = res(22);
        if res(2) == 1 || res(2) == 2, srcL = 1; elseif res(2) == 4, srcL = 2; end
        if res(3) == 1 || res(3) == 2, srcR = 1; elseif res(3) == 4, srcR = 2; end
        if res(4) > 0, tl = res(5:8); end, if res(13) > 0, tr = res(14:17); end
        cfg = std_cfg();   % [12-07] 출력 제한: |a0| > OutMax(2.75 m) 선은 출력 안 함 (내부 추적 상태는 그대로)
        if abs(tl(1)) > cfg.OutMax, tl = nan(1, 4); srcL = 0; end
        if abs(tr(1)) > cfg.OutMax, tr = nan(1, 4); srcR = 0; end
    end
end
