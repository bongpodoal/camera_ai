function [exL, exR, real1] = std_minrun(Qm, n, res1, res2, res3, hist)
%#codegen
% ⑤ MinRun 판정 (짧은 검출 제거): 맨 앞 프레임의 한쪽 선이 MinRun(3) 프레임 미만만 실측이고 앞뒤가 비실측이며 반대쪽이 실측이면 그 선의 후보를 버린다.
%    exL/exR = 버릴 후보 번호(0 = 없음), real1 = 맨 앞 프레임의 [왼쪽 실측, 오른쪽 실측] (이력용)
    cfg = std_cfg(); exL = 0; exR = 0; R = [res1; res2; res3]; frames = Qm(:, 1)';
    realL = (R(:, 2) == 1 | R(:, 2) == 2)'; realR = (R(:, 3) == 1 | R(:, 3) == 2)'; real1 = double([realL(1) realR(1)]);
    hn = hist(1); hf = hist(2:9); hr = reshape(hist(10:25), 8, 2);
    for side = 1:2
        if side == 1, rs = realL; ot = realR; else, rs = realR; ot = realL; end
        if ~(rs(1) && ot(1)), continue; end
        k = hn; b = 0; pv = frames(1);
        while k >= 1 && hf(k) == pv - 1 && hr(k, side) > 0, b = b + 1; pv = hf(k); k = k - 1; end
        bb = k >= 1 && hf(k) == pv - 1;
        j = 2; while j <= n && frames(j) == frames(j - 1) + 1 && rs(j), j = j + 1; end
        bf = j <= n && frames(j) == frames(j - 1) + 1;
        if bb && bf && (b + 1 + (j - 2)) < cfg.MinRun, if side == 1, exL = res1(24); else, exR = res1(25); end, end
    end
end
