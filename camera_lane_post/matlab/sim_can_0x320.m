function PF = sim_can_0x320(P, L, x)
% SIM_CAN_0X320  후처리 표 P(post.csv 형식, valid 행)의 각 프레임 값으로 lane_can_tx_node 가 보낼 0x320 기대 바이트(can_0x320_pack)를 만들고,
%   차(canpc, car_0x320_steer)와 같은 방식으로 풀어 Request·Confidence·C0~C3(float32)·조향 ref δ 를 낸다. (실제 CAN 기록 없이 규칙을 바꿨을 때 보기용)
%   L 축거 [m], x 주시거리 [m].  출력 PF = realtest_can_frames 의 perFrame 과 같은 열 (frame, req, conf, c, delta_deg)
    n = height(P); PF = table(P.frame, nan(n, 1), nan(n, 1), nan(n, 4), nan(n, 1), 'VariableNames', {'frame', 'req', 'conf', 'c', 'delta_deg'});
    for i = 1:n
        b = can_0x320_pack(true, P.status(i), P.center_score(i), [P.path0(i) P.path1(i) P.path2(i) P.path3(i)], [P.center0(i) P.center1(i) P.center2(i) P.center3(i)], 0);
        c = zeros(1, 4); for q = 1:4, c(q) = double(typecast(b(4 * q + 1:4 * q + 4), 'single')); end
        PF.req(i) = double(b(3)); PF.conf(i) = double(b(27)); PF.c(i, :) = c;
        if b(3) == 2 && b(1) == 0xD9, y = c(1) + c(2) * x + c(3) * x ^ 2 + c(4) * x ^ 3; PF.delta_deg(i) = atan(2 * L * y / (x ^ 2 + y ^ 2)) * 180 / pi; end
    end
end
