function tidy_gate(g)
% TIDY_GATE  1_후처리 의 valid_gate 를 키우고 앞(sched_post)·뒤(출력 포트) 선을 곧게 다시 그음. 배치만 바꿈
%   g: '모델/lane_node/1_후처리' (모델이 열려 있어야 함)
    n = 11;                                                    % sched_post 출력 수
    s = get_param([g '/sched_post'], 'Position');
    step = (s(4) - s(2)) / n;                                  % sched_post 의 포트 간격
    left = s(3) + 110;
    pos = round([left, s(2) - step, left + 260, s(4)]);        % 첫 입력은 valid, 나머지 11개가 sched_post 출력과 같은 높이
    drop_([g '/valid_gate']);
    set_param([g '/valid_gate'], 'Position', pos);
    for i = 1:n
        add_line(g, sprintf('sched_post/%d', i), sprintf('valid_gate/%d', i + 1), 'autorouting', 'smart');
    end
    add_line(g, 'valid/1', 'valid_gate/1', 'autorouting', 'smart');
    pc = get_param([g '/valid_gate'], 'PortHandles');
    outs = {'left', 'right', 'status_l', 'status_r', 'score_l', 'score_r', 'center', 'path', 'path_state', 'slewed', 'c0lim'};
    for i = 1:n
        p = get_param(pc.Outport(i), 'Position');
        b = [g '/' outs{i}]; q = get_param(b, 'Position'); w = q(3) - q(1); h = q(4) - q(2);
        set_param(b, 'Position', round([pos(3) + 120, p(2) - h / 2, pos(3) + 120 + w, p(2) + h / 2]));
        add_line(g, sprintf('valid_gate/%d', i), [outs{i} '/1'], 'autorouting', 'smart');
    end
end

function drop_(blk)
    h = get_param(blk, 'LineHandles');
    for l = [h.Inport(:); h.Outport(:)].'
        if l > 0 && ishandle(l), delete_line(l); end
    end
end
