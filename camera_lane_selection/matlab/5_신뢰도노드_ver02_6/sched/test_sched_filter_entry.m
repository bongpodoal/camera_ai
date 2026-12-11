% TEST_SCHED_FILTER_ENTRY  테스트 벤치: 표준영상 7,301프레임을 상태기 순서(sched_filter_entry)와 지금 필터(lane_filter_step_cg)에 넣어 비교
%   codegen -config:mex 의 입력 형식 확인과, MEX 결과 확인(useMex = true)에 씀
if ~exist('useMex', 'var'), useMex = false; end
here = fileparts(mfilename('fullpath'));
addpath(here, fullfile(here, '..', 'coder_entry'));
T = readtable('C:/camera_ai/camera_lane_selection/matlab/5_신뢰도노드_ver02_6/out/inputs.csv', 'Encoding', 'UTF-8');
N = height(T); tl = T{:, {'tl0','tl1','tl2','tl3'}}; tr = T{:, {'tr0','tr1','tr2','tr3'}};
at = @(c, x) [c(1)+c(2)*x+c(3)*x^2+c(4)*x^3; c(2)+2*c(3)*x+3*c(4)*x^2; c(3)+3*c(4)*x; c(4)];   % 3.5 m 앞 좌표로
clear c0_jump_reject lane_road_mode_step sched_filter_entry sched_filter_entry_mex
Pc = lane_filter_params_cg(); Sc = lane_filter_init_cg(); nBad = 0; mx = 0;
for k = 1:N
    a = at(tl(k, :), 3.5); b = at(tr(k, :), 3.5);
    rm = road_mode_judge(1, T.srcL(k), T.srcR(k), tl(k, :).', tr(k, :).');
    [sL, sR] = c0_jump_reject(1, T.srcL(k), T.srcR(k), a(1), b(1), rm);
    if useMex
        [l, r, stL, stR, scL, scR, dt, Wu] = sched_filter_entry_mex(T.frame(k), sL, sR, a, b, T.W(k), rm);
    else
        [l, r, stL, stR, scL, scR, dt, Wu] = sched_filter_entry(T.frame(k), sL, sR, a, b, T.W(k), rm);
    end
    [Sc, o] = lane_filter_step_cg(Sc, struct('frame', T.frame(k), 'dtIn', NaN, 'srcL', sL, 'srcR', sR, 'tl', a.', 'tr', b.', 'W', T.W(k), 'road', rm), Pc);
    x = [l; r; stL; stR; scL; scR; dt; Wu];
    y = [o.left(:); o.right(:); o.statusL; o.statusR; o.scoreL; o.scoreR; o.dt; o.W];
    d = abs(x - y); d(isnan(x) & isnan(y)) = 0;
    if any(isnan(d) | d > 0), nBad = nBad + 1; end
    mx = max([mx; d(~isnan(d))]);
end
fprintf('상태기 순서 vs 지금 필터 (MEX=%d): %d프레임 중 다른 프레임 %d, 최대 차이 %g\n', useMex, N, nBad, mx);
assert(nBad == 0);
