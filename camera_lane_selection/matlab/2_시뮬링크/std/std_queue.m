function [Qm, n, ready, reset] = std_queue(item)
%#codegen
% ② 프레임 대기열: MinRun 이 앞으로 MinRun-1(=2) 프레임을 볼 수 있을 때까지 프레임을 쌓는다. 번호가 끊기면 대기 프레임을 버리고 reset=1.
%    Qm = 대기열(3×61, 맨 앞이 가장 오래된 프레임), n = 쌓인 개수, ready = 맨 앞 프레임을 확정할 수 있는가(n ≥ MinRun)
    persistent Q qn lastFr
    cfg = std_cfg(); D = max(0, cfg.MinRun - 1);
    if isempty(Q), Q = zeros(3, 61); qn = 0; lastFr = -inf; end
    reset = 0; f = item(1);
    if isfinite(lastFr) && (isnan(f) || f - lastFr ~= 1), qn = 0; reset = 1; end
    qn = qn + 1; Q(qn, :) = item; lastFr = f;
    Qm = Q; n = qn; ready = double(qn >= D + 1);
    if qn >= D + 1, for i = 1:qn - 1, Q(i, :) = Q(i + 1, :); end, qn = qn - 1; end        % 맨 앞 프레임은 이번에 확정하므로 대기열에서 뺌
end
