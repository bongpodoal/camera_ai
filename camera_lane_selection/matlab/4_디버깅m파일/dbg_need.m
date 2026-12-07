function dbg_need(root, k, step1Args)
% DBG_NEED  k단계 결과가 <root> 에 없으면 1~k단계 중 빠진 것을 차례로 먼저 실행한다 (그림 없이).
%   각 step 파일이 시작할 때 부른다. 예: step6_state 는 dbg_need(root, 5, ...) → 05_cand/cand.mat 이 없으면 step1~5 실행.
%   step1Args: step1 을 새로 돌려야 할 때 넘길 인자 (예: {'Range', [3600 3799], 'Sample', 0}). 생략하면 step1 기본값(무작위 100장).
    if nargin < 3, step1Args = {}; end
    if k < 1 || have_(root, k), return; end
    dbg_need(root, k - 1, step1Args);
    fprintf('[자동] %d단계 결과가 없어 먼저 실행합니다 → %s\n', k, root);
    switch k
        case 1, step1_mask_extract([], root, step1Args{:}, 'Show', false);
        case 2, step2_mask_overlay([], root, 'Show', false);
        case 3, step3_bev_transform([], root, 'Show', false);
        case 4, step4_bev_points([], root, 'Show', false);
        case 5, step5_bev_fit([], root, 'Show', false);
    end
end

function ok = have_(root, k)
    switch k
        case 1, ok = ~isempty(dir(fullfile(root, '01_prob', '*_prob.png')));
        case 2, ok = ~isempty(dir(fullfile(root, '02_overlay', '0*.png')));
        case 3, ok = ~isempty(dir(fullfile(root, '03_bev', '*_bevprob.png')));
        case 4, ok = isfile(fullfile(root, '04_points', 'points.mat'));
        case 5, ok = isfile(fullfile(root, '05_cand', 'cand.mat'));
        otherwise, ok = true;
    end
end
