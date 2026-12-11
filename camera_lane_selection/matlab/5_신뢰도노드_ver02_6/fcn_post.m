function [left, right, status_l, status_r, score_l, score_r, center, path, path_state, slewed, c0lim] = ...
    lane_post(valid, frame, srcL_post, srcR_post, tl, tr, W, road_mode)
% 후처리 (차선 필터 · 가상 차선 · 중앙선 · 진행 경로). 아래에 붙는 post/*.m 원본의 lane_post_entry 를 부름
%   자차 속도·회전(speed, yaw)과 프레임 간격(dtIn)은 NaN (녹화 결과와 같은 조건)
left = NaN(4, 1); right = NaN(4, 1); center = NaN(4, 1); path = NaN(4, 1);
status_l = NaN; status_r = NaN; score_l = NaN; score_r = NaN; path_state = NaN; slewed = NaN; c0lim = NaN;
if valid == 1
    o = lane_post_entry(frame, NaN, srcL_post, srcR_post, tl(:).', tr(:).', W, NaN, NaN, false, road_mode);
    left(:) = o.left(:); right(:) = o.right(:); center(:) = o.center(:); path(:) = o.path(:);
    status_l = double(o.statusL); status_r = double(o.statusR);
    score_l = double(o.scoreL); score_r = double(o.scoreR);
    path_state = double(o.pathState); slewed = double(o.slewed); c0lim = double(o.c0lim);
end
end
