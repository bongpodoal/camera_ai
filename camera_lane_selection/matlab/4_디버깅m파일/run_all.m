function run_all(src, root, varargin)
% 최신화: 2026-12-07 23:13 — 1~6단계 한 번에
% RUN_ALL  1~6단계를 차례로 실행한다 (그림 없이). 인자는 step1_mask_extract 와 같다. 그림은 각 step 파일을 따로 실행.
%   run_all                                              % 표준영상 무작위 100장 → ~/Desktop/MATLAB/디버깅_결과
%   run_all([], [], 'Range', [3600 3700], 'Sample', 0)  % 연속 구간 (state 확인용)
%   run_all([], 'D:/결과', 'Range', [2700 2730], 'Sample', 0)
    if nargin < 1, src = []; end
    if nargin < 2 || isempty(root), root = fullfile(getenv('HOME'), 'Desktop', 'MATLAB', '디버깅_결과'); end
    t0 = tic;
    step1_mask_extract(src, root, varargin{:}, 'Show', false);
    step2_mask_overlay([], root, 'Show', false);
    step3_bev_transform([], root, 'Show', false);
    step4_bev_points([], root, 'Show', false);
    step5_bev_fit([], root, 'Show', false);
    step6_state([], root, 'Show', false);
    fprintf('전체 완료 (%.0f s): %s\n', toc(t0), root);
end
