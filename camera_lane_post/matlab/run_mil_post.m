function run_mil_post(name, varargin)
% RUN_MIL_POST  MATLAB 에서 한 번 실행으로 MIL 검증 전체를 돈다 (터미널 명령을 따로 칠 필요 없음).
%   ① (필요하면) colcon 빌드  ② ROS2 Humble 노드 lane_post_node 를 띄우고 저장된 T7 출력을 재생·기록 (run_post_test.sh)
%   ③ 기준 m파일 make_ref_post  ④ 판정 verify_post.py  ⑤ 그림 5장 compare_post_m_vs_ros2 (+ out/<name>/그림/*.png)
%   ROS2 명령은 system() 으로 bash 를 불러 실행한다. MATLAB 의 LD_LIBRARY_PATH 가 ROS2 라이브러리와 충돌하므로 그 변수는 빼고 부른다.
%   (터미널에서 직접 할 때의 명령은 README 참고. 'source ...' 같은 bash 명령은 MATLAB 명령 창에 치면 안 됨)
% 사용: run_mil_post                                   % 전 프레임 (out/post_full_<오늘 날짜>)
%       run_mil_post('post_test', 'Start', 2502, 'End', 2801)
%       run_mil_post('post_ego', 'Start', 2502, 'End', 2801, 'Extra', '--speed 2.0 --yaw0 0 --yaw-step 0.01 --ego-until 150')
%       run_mil_post('post_dt', 'Start', 2502, 'End', 2801, 'DtStamp', true, 'Extra', '--dt-stamp --jitter 0.03 --invalid-at 50,51,120')
%       run_mil_post('post_full', 'Build', true)        % 코드를 다시 생성했으면 빌드부터
%       run_mil_post('post_full', 'PlotOnly', true)     % 이미 기록된 결과로 판정·그림만
    if nargin < 1 || isempty(name), name = ['post_full_' char(datetime('now', 'Format', 'yyyyMMdd'))]; end
    ip = inputParser; ip.addParameter('Start', 2502); ip.addParameter('End', 7007); ip.addParameter('Extra', ''); ip.addParameter('DtStamp', false);
    ip.addParameter('Timeout', 1.0); ip.addParameter('Build', false); ip.addParameter('PlotOnly', false); ip.parse(varargin{:}); o = ip.Results;
    here = fileparts(mfilename('fullpath')); W = fullfile(here, 'ros2_ws'); outDir = fullfile(W, 'out', name); refDir = fullfile(W, ['ref_full_' name]);
    sh = @(c) system(sprintf('env -u LD_LIBRARY_PATH bash -c ''%s''', c));      % MATLAB 라이브러리 경로를 뺀 bash
    if ~o.PlotOnly
        if o.Build || ~isfolder(fullfile(W, 'install'))
            fprintf('① colcon 빌드 ...\n');
            if sh(sprintf('source /opt/ros/humble/setup.bash && cd "%s" && colcon build --cmake-args -DCMAKE_BUILD_TYPE=Release', W)) ~= 0, error('run_mil_post:build', 'colcon 빌드 실패 (위 출력 확인)'); end
        end
        fprintf('② ROS2 노드 재생·기록 → %s\n', outDir); dts = 'false'; if o.DtStamp, dts = 'true'; end
        st = sh(sprintf('cd "%s" && START=%d END=%d OUT="%s" DT_STAMP=%s TIMEOUT=%.3f EXTRA="%s" bash run_post_test.sh', W, o.Start, o.End, outDir, dts, o.Timeout, o.Extra));
        if st ~= 0 || ~isfile(fullfile(outDir, 'post.csv')), error('run_mil_post:replay', 'ROS2 재생·기록 실패 (위 출력과 %s 확인)', fullfile(outDir, 'post_node.log')); end
        fprintf('③ 기준 m파일\n'); make_ref_post(outDir, refDir);
    end
    fprintf('④ 판정 (verify_post.py)\n'); sh(sprintf('python3 "%s" "%s" "%s"', fullfile(W, 'pkg_scripts', 'verify_post.py'), outDir, refDir));
    fprintf('⑤ 그림\n'); compare_post_m_vs_ros2(outDir, refDir, fullfile(outDir, '그림'));
end
