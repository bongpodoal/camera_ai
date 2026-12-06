function S = lane_post_init_cg()
%#codegen
% LANE_POST_INIT_CG  통합 진입점 lane_post_step_cg 의 상태 초기값 = 차선 후처리 상태(S.lane) + 진행 경로 상태(S.path).
    S.lane = lane_filter_init_cg();
    S.path = lane_path_init_cg();
end
