function R = make_ref_post(outDir, refDir)
% MAKE_REF_POST  MIL 검증 4-2: 노드가 받은 입력(<outDir>/inputs.csv) 그대로 m파일 post/lane_post_entry.m 에 넣어 기준 ref_post.csv 를 만든다.
%   프레임마다 한 번씩 보낸 순서대로 호출한다 (상태는 persistent 라 처음에 clear). 속도·헤딩·dt 는 inputs.csv 의 기대값(exp_*) 을 쓴다.
%   valid_in = 0 인 프레임은 노드처럼 후처리를 부르지 않고 valid=0 행만 쓴다.
%   열 순서는 재생 도구의 post.csv 와 같다 (status = 코드 1 Good · 2 Normal · 3 Bad · 0 valid 아님, proc_ms 는 NaN).
% 사용: make_ref_post('ros2_ws/out/post_full_20261126', 'ros2_ws/ref_full_post_20261126')
    here = fileparts(mfilename('fullpath')); addpath(fullfile(here, 'post'));
    if nargin < 2 || isempty(refDir), [p, nm] = fileparts(outDir); refDir = fullfile(fileparts(p), ['ref_full_' nm]); end
    if ~isfolder(refDir), mkdir(refDir); end
    I = readmatrix(fullfile(outDir, 'inputs.csv'), 'NumHeaderLines', 1);   % idx frame valid_in srcL srcR tl0~3 tr0~3 W sec nsec exp_speed exp_yaw exp_dt
    N = size(I, 1); R = nan(N, 41);
    clear lane_post_entry
    for i = 1:N
        x = I(i, :); sec = x(15); nsec = x(16);
        if x(3) ~= 1
            R(i, :) = [sec nsec 0 -1 nan(1, 8) 0 0 nan(1, 3) nan(1, 4) 0 NaN 0 nan(1, 8) 0 NaN NaN 0 0 0 0 0 NaN];   % status 0 = 빈 문자열
            continue
        end
        o = lane_post_entry(x(2), x(19), x(4), x(5), x(6:9), x(10:13), x(14), x(17), x(18), false);
        R(i, :) = [sec nsec 1 x(2) o.left o.right o.statusL o.statusR o.scoreL o.scoreR o.dt o.center o.centerState o.centerScore double(o.centerValid ~= 0) ...
                   o.path o.pathRaw o.pathState o.pathAge o.pathXMax double(o.pathValid ~= 0) o.pathCat double(o.slewed ~= 0) double(o.c0lim ~= 0) o.status NaN];
    end
    a = @(p) cellstr(strcat(p, string(0:3)));
    nm = [{'sec', 'nsec', 'valid', 'frame'}, a('left'), a('right'), {'status_l', 'status_r', 'score_l', 'score_r', 'dt'}, a('center'), {'center_state', 'center_score', 'center_valid'}, ...
          a('path'), a('path_raw'), {'path_state', 'path_age', 'path_xmax', 'path_valid', 'path_cat', 'slewed', 'c0lim', 'status', 'proc_ms'}];
    fid = fopen(fullfile(refDir, 'ref_post.csv'), 'w'); fprintf(fid, '%s\n', strjoin(nm, ','));               % %.17g: CSV 저장 반올림 없이 double 그대로
    fprintf(fid, [strjoin(repmat({'%.17g'}, 1, 41), ',') '\n'], R'); fclose(fid);
    fprintf('기준 저장: %s (%d프레임, valid %d)\n', fullfile(refDir, 'ref_post.csv'), N, nnz(R(:, 3) == 1));
end
