function run2(tag, opts)
global LSX; LSX = opts; clear ls2
CC = load('/Users/bong9ry/github/camera_ai/camera_lane_selection/적용영상/_cache/cand_cache.mat');
N = numel(CC.n); rows = zeros(N, 14);
for j = 1:N
  [valid,~,sL,sR,tl,tr,W] = ls2(99+j, CC.n(j), squeeze(CC.P(j,:,:)), squeeze(CC.Xr(j,:,:)), CC.C(j,:)', 0.2, 1.0, 0);
  rows(j,:) = [99+j CC.n(j) valid sL sR tl tr W];
end
writetable(array2table(rows, 'VariableNames', {'frame','nCand','valid','srcL','srcR','tl0','tl1','tl2','tl3','tr0','tr1','tr2','tr3','W'}), ['state_' tag '.csv']);
end
