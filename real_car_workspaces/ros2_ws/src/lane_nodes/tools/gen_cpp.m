function gen_cpp()
% GEN_CPP  lane_cand.m · lane_std_core.m (camera_lane_selection/matlab/1_m파일) → MATLAB Coder C++ (이 패키지의 gen/cand, gen/std)
%   생성 뒤 patch_cand_camera.py 로 lane_cand_set_camera(높이, 피치) 를 넣는다. 다른 사본(real_car_workspaces/ros2_ws/src/lane_nodes/gen)에는 복사.
%   2026-12-08 작성 (처음 쓰던 cg_cpp.m 은 분실, ~/Desktop/LAB/ROS2_Jazzy_C++_변환형식_전달문서.md 4절 설정 + lane_cand 에 -nargout 4)
    here = fileparts(mfilename('fullpath')); pkg = fileparts(here); G = fullfile(pkg, 'gen');
    addpath(fullfile(pkg, '..', '..', 'matlab', '1_m파일'));
    cfg = coder.config('lib'); cfg.TargetLang = 'C++'; cfg.GenCodeOnly = true; cfg.GenerateReport = false; cfg.EnableOpenMP = false;
    cfg.EnableVariableSizing = false; cfg.GenerateExampleMain = 'DoNotGenerate'; cfg.MATLABSourceComments = false;
    for d = {'std', 'cand'}, if isfolder(fullfile(G, d{1})), rmdir(fullfile(G, d{1}), 's'); end, end
    codegen('-config', cfg, 'lane_std_core', '-args', {0, 0, zeros(8,4), zeros(8,2), zeros(8,1), 0, 0, 0}, '-d', fullfile(G, 'std'), '-silent');
    codegen('-config', cfg, 'lane_cand', '-args', {coder.Constant('run'), zeros(384,672), 0}, '-nargout', 4, '-d', fullfile(G, 'cand'), '-silent');
    for d = {'std', 'cand'}                                                       % 빌드에 필요 없는 것 지움
        for x = {'_clang-format', 'codedescriptor.dmr', 'examples', 'interface', 'html'}
            p = fullfile(G, d{1}, x{1}); if isfolder(p), rmdir(p, 's'); elseif isfile(p), delete(p); end
        end
        delete(fullfile(G, d{1}, '*.mat'));
    end
    [st, out] = system(sprintf('python3 "%s" "%s"', fullfile(here, 'patch_cand_camera.py'), fullfile(G, 'cand'))); disp(out); assert(st == 0, '카메라 패치 실패');
end
