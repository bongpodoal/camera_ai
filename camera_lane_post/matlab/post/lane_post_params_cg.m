function P = lane_post_params_cg()
%#codegen
% LANE_POST_PARAMS_CG  통합 진입점 lane_post_step_cg 의 설정 = 차선 후처리 설정(P.lane) + 진행 경로 설정(P.path). 모든 값은 확정값.
    P.lane = lane_filter_params_cg();
    P.path = lane_path_params_cg();
end
