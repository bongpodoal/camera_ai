warning('off','all');
R = '/Users/bong9ry/github/camera_ai/camera_lane_selection'; addpath(fullfile(R,'matlab','1_m파일')); vd = fullfile(fileparts(R), '표준영상');
files = {'표준데이터_20261204_0801_교내1바퀴_1of2_000100-003750_5fps.mp4', 100; '표준데이터_20261204_0801_교내1바퀴_2of2_003751-007400_5fps.mp4', 3751};
fn = {@lc_v0, @lc_v1, @lc_v2, @lc_v3}; NV = numel(fn); N = 7301;
V = repmat(struct('n', zeros(N,1), 'P', zeros(N,8,4), 'Xr', zeros(N,8,2), 'C', zeros(N,8)), NV, 1);
tic; k = 0;
for ip = 1:2
  vr = VideoReader(fullfile(vd, files{ip,1})); fr = files{ip,2} - 1;
  while hasFrame(vr)
    rgb = readFrame(vr); fr = fr + 1; j = fr - 99; k = k + 1;
    prob = lane_perception('prob', rgb);
    for v = 1:NV, [n, P, Xr, C] = fn{v}('run', prob, fr); V(v).n(j) = n; V(v).P(j,:,:) = P; V(v).Xr(j,:,:) = Xr; V(v).C(j,:) = C(:)'; end
    if mod(k, 500) == 0, fprintf('%d %.0f s\n', k, toc); end
  end
end
save('variants.mat', 'V'); fprintf('done %.0f s\n', toc);
