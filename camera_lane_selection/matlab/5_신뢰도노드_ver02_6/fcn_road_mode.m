function road_mode = road_mode_judge(valid, srcL, srcR, tl, tr)
% 직선(0)/곡선(1) 판정. 아래에 붙는 lane_road_mode_step.m (실차 후보정 원본) 을 후처리 결과가 온 프레임에만 부름
road_mode = NaN;
if valid == 1
    road_mode = lane_road_mode_step(srcL, tl, srcR, tr);
end
end
