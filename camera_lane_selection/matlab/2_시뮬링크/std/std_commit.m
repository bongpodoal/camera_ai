function [Sc_next, hist_next, prevFr_next] = std_commit(ready, Sf, f, real1, Sc_eff, hist_eff, prevFr_d)
%#codegen
% ⑧ 확정·상태 갱신: 맨 앞 프레임을 확정하면 선정 상태 · 검출 이력(최근 8프레임) · 마지막 확정 프레임 번호를 갱신한다 (다음 프레임에서 되돌려 읽음)
    Sc_next = Sc_eff; hist_next = hist_eff; prevFr_next = prevFr_d;
    if ready > 0
        Sc_next = Sf; prevFr_next = f; hn = hist_eff(1); hf = hist_eff(2:9); hr = reshape(hist_eff(10:25), 8, 2);
        if hn < 8, hn = hn + 1; else, hf(1:7) = hf(2:8); hr(1:7, :) = hr(2:8, :); end
        hf(hn) = f; hr(hn, :) = real1; hist_next = [hn hf(:)' hr(:)'];
    end
end
