function [mode, c, miss] = confidence_update(valid, score_raw, hh, oneh, geo, lc, no_lane)
% 신뢰도 갱신 (상태기 ver02_6 에서 상태와 무관한 부분). 상태 전환은 다음 Stateflow 차트가 함
%   mode: 0 후처리 결과 없음 · 1 H/H · 2 G1 차선 변경 · 3 G0 방향 어긋남 · 4 보통 · 5 차선 없음
persistent cc m noH wasGood
if isempty(cc), cc = 100; m = 0; noH = 0; wasGood = false; end
if no_lane   % T7 이 선을 하나도 주지 않은 상태 3프레임째부터: 상태기가 바로 Bad (2026-12-11)
    m = 0; cc = min(cc, 59); mode = 5; noH = 3; wasGood = false;
elseif valid ~= 1
    m = m + 1; mode = 0;
elseif hh
    m = 0; cc = 100; mode = 1; noH = 0; wasGood = false;
else
    m = 0; sc = score_raw;
    % 직전까지 Good(85 이상)이었으면 H 가 잠깐 없어져도 GRACE 프레임까지는 한쪽 H 와 같게 보호 (2026-12-10)
    GRACE = 2;
    if oneh, noH = 0; wasGood = false;
    else
        noH = min(noH + 1, GRACE + 1);
        if noH == 1, wasGood = cc >= 85; end
    end
    if ~oneh && wasGood && noH >= 1 && noH <= GRACE, oneh = true; end
    if oneh && ~lc, sc = max(sc, 60); cc = max(cc, 60); end   % 한쪽 H (경로 있음): 하한 60
    if lc
        cc = min([cc, sc, 59]); mode = 2;
    elseif geo && ~oneh
        cc = min(cc, sc); mode = 3;
    else
        if sc >= 100, cc = 100;
        elseif sc < cc, cc = max(sc, cc - 1);                 % 내려갈 때 1점씩
        else, cc = min(sc, cc + 5);                           % 올라갈 때 5점씩
        end
        mode = 4;
    end
end
c = cc; miss = m;
end
