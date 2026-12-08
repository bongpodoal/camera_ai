function [srcL_post, srcR_post, rej_l, rej_r] = c0_jump_reject(valid, srcL, srcR, c0L, c0R, road_mode)
% C0 튐 거절 (run_c0reject_ver01.py 와 같은 규칙)
%   직선 모드의 카메라 실측(출처 1) 차선이 0.3~1.0 m 튀면 그 프레임은 출처 0(못 봄)으로 후처리에 넘김.
%   좌우가 같이 움직였거나 1.0 m 이상이면 통과, 같은 자리에 3프레임 연속이면 받아들임.
%   rej: 0 통과 · 1 거절 · 2 받아들임
persistent ref cand cnt
if isempty(ref), ref = [NaN NaN]; cand = [NaN NaN]; cnt = [0 0]; end
TH = 0.3; BIG = 1.0; SAME = 0.2; N = 3;

src = [srcL srcR]; c0 = [c0L c0R]; fl = [0 0];
if valid == 1
    straight = road_mode == 0;
    d = [NaN NaN];
    for k = 1:2
        if src(k) == 1 && isfinite(ref(k)), d(k) = c0(k) - ref(k); end
    end
    both = all(isfinite(d)) && sign(d(1)) == sign(d(2)) && abs(d(1) - d(2)) < SAME;
    for k = 1:2
        if src(k) ~= 1, cnt(k) = 0; continue; end
        if ~straight || ~isfinite(d(k)) || abs(d(k)) < TH || both || abs(d(k)) >= BIG
            ref(k) = c0(k); cnt(k) = 0; continue
        end
        if cnt(k) > 0 && abs(c0(k) - cand(k)) < TH, cnt(k) = cnt(k) + 1; else, cnt(k) = 1; end
        cand(k) = c0(k);
        if cnt(k) >= N
            ref(k) = c0(k); cnt(k) = 0; fl(k) = 2;
        else
            src(k) = 0; fl(k) = 1;
        end
    end
end
srcL_post = src(1); srcR_post = src(2); rej_l = fl(1); rej_r = fl(2);
end
