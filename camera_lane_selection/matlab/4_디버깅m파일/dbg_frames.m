function frames = dbg_frames(root, frames, k)
% DBG_FRAMES  지정 프레임(1~4개)이 1~k-1단계 결과에 모두 있도록 한다. 없는 프레임은 그 프레임만 추론부터 처리.
%   step2~5 가 시작할 때 부른다. 예: step5_bev_fit(3650) → 3650 이 01_prob 에 없으면 step1 로 3650 만 추론 →
%   2~4단계 중 3650 이 빠진 단계만 다시 실행 → step5 가 3650 그림을 그림.
%   frames 가 비어 있으면 아무것도 안 한다 (무작위 4프레임은 각 step 이 고름).
    frames = unique(frames(:)', 'stable');
    if isempty(frames), return; end
    if numel(frames) > 4, error('지정 프레임은 1~4개까지 넣을 수 있습니다 (지금 %d개: %s)', numel(frames), mat2str(frames)); end
    miss = frames(~arrayfun(@(f) isfile(fullfile(root, '01_prob', sprintf('%06d_prob.png', f))), frames));
    if ~isempty(miss)
        fprintf('[자동] 프레임 %s 을(를) 추론부터 처리합니다 → %s\n', mat2str(miss), root);
        step1_mask_extract([], root, 'Frames', miss, 'Show', false);
    end
    for s = 2:k - 1
        if have_(root, s, frames), continue; end
        fprintf('[자동] %d단계에 프레임 %s 이(가) 없어 다시 실행합니다\n', s, mat2str(frames));
        switch s
            case 2, step2_mask_overlay([], root, 'Show', false);
            case 3, step3_bev_transform([], root, 'Show', false);
            case 4, step4_bev_points([], root, 'Show', false);
            case 5, step5_bev_fit([], root, 'Show', false);
            case 6, step6_state([], root, 'Show', false);
        end
    end
end

function ok = have_(root, s, fr)
    switch s
        case 2, ok = all(arrayfun(@(f) isfile(fullfile(root, '02_overlay', sprintf('%06d.png', f))), fr));
        case 3, ok = all(arrayfun(@(f) isfile(fullfile(root, '03_bev', sprintf('%06d_bevprob.png', f))), fr));
        case 4, p = fullfile(root, '04_points', 'points.mat'); ok = isfile(p) && all(ismember(fr, getfield(load(p, 'frame'), 'frame')));
        case 5, p = fullfile(root, '05_cand', 'cand.mat'); ok = isfile(p) && all(ismember(fr, getfield(load(p, 'frame'), 'frame')));
        otherwise, ok = true;
    end
end
