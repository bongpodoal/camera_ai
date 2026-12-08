function M = state_exp(src, opts, tag)
% src: 'cache' 또는 variants.mat 의 번호. opts: 실험 설정 구조체. 결과 CSV state_<tag>.csv
global LSX; LSX = opts; clear ls_exp
if ischar(src), CC = load('/Users/bong9ry/github/camera_ai/camera_lane_selection/적용영상/_cache/cand_cache.mat'); else, S = load('variants.mat'); CC = S.V(src); end
N = numel(CC.n); rows = zeros(N, 14);
for j = 1:N
  [valid,~,sL,sR,tl,tr,W] = ls_exp(99+j, CC.n(j), squeeze(CC.P(j,:,:)), squeeze(CC.Xr(j,:,:)), CC.C(j,:)', 0.2, 1.0, 0);
  rows(j,:) = [99+j CC.n(j) valid sL sR tl tr W];
end
writetable(array2table(rows,'VariableNames',{'frame','nCand','valid','srcL','srcR','tl0','tl1','tl2','tl3','tr0','tr1','tr2','tr3','W'}), sprintf('state_%s.csv', tag));
LSX = [];
end
