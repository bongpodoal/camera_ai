R = '/Users/bong9ry/github/camera_ai/camera_lane_selection';
addpath(fullfile(R,'matlab','1_m파일'));
CC = load(fullfile(R,'적용영상','_cache','cand_cache.mat'));
disp(CC.key)
N = numel(CC.n); clear lane_std_core
rows = zeros(N, 14 + 6);
for j = 1:N
    fr = 99 + j; n = CC.n(j); P = squeeze(CC.P(j,:,:)); Xr = squeeze(CC.Xr(j,:,:)); C = CC.C(j,:)';
    [valid,~,sL,sR,tl,tr,W] = lane_std_core(fr, n, P, Xr, C, 0.2, 1.0, 0);
    % 후보 요약: 강한 후보(conf>=0.25, span>=2.5) 좌/우 수, a0 of nearest strong left/right
    sl = 0; sr = 0; bl = NaN; br = NaN;
    for i = 1:n
        if C(i) >= 0.25 && Xr(i,2)-Xr(i,1) >= 2.5
            y = P(i,1)+P(i,2)*3+P(i,3)*9+P(i,4)*27;
            if y > 0, sl = sl+1; if isnan(bl) || y < bl, bl = y; end
            else, sr = sr+1; if isnan(br) || y > br, br = y; end, end
        end
    end
    rows(j,:) = [fr n valid sL sR tl tr W sl sr bl br CC.frame(j) 0];
end
T = array2table(rows, 'VariableNames', {'frame','nCand','valid','srcL','srcR','tl0','tl1','tl2','tl3','tr0','tr1','tr2','tr3','W','nStrongL','nStrongR','yStrongL3','yStrongR3','cacheFrame','z'});
writetable(T, 'state_now.csv');
% 후보 전체도 저장
cr = zeros(0, 9);
for j = 1:N, for i = 1:CC.n(j), cr(end+1,:) = [99+j i squeeze(CC.P(j,i,:))' squeeze(CC.Xr(j,i,:))' CC.C(j,i)]; end, end %#ok<AGROW>
writetable(array2table(cr,'VariableNames',{'frame','i','a0','a1','a2','a3','x0','x1','conf'}), 'cands.csv');
