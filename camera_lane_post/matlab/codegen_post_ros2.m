function codegen_post_ros2()
% CODEGEN_POST_ROS2  나의 후처리 m파일(post/lane_post_entry.m) -> MATLAB Coder C++ -> ROS2 Humble 노드(lane_post_node)용 생성 코드.
%   형식은 ~/Desktop/ROS2_Jazzy_C++_변환형식_전달문서.md 4절과 같다 (coder.config('lib'), C++, GenCodeOnly, 가변 크기 끔, 예제 main 없음).
%   진입점  lane_post_entry(frame, dtIn, srcL, srcR, tl(1x4), tr(1x4), W, speed, yaw, reset) -> out (고정 크기 구조체)
%           상태 S·설정 P 는 함수 안 persistent (생성 코드에서는 static, 첫 호출 때 자동 초기화)
%   결과    ros2_ws/src/lane_post_nodes/gen/post/  (이전 생성물은 지우고 다시 만듦)
%   생성 코드는 손으로 고치지 않는다. post/*.m 을 고치면 이 스크립트를 다시 돌리고 MIL 검증(run_post_test.sh -> make_ref_post -> verify_post.py)을 다시 한다.
% 사용: 이 폴더에서 codegen_post_ros2
    here = fileparts(mfilename('fullpath')); addpath(fullfile(here, 'post'));
    G = fullfile(here, 'ros2_ws', 'src', 'lane_post_nodes', 'gen'); d = fullfile(G, 'post');
    if isfolder(d), rmdir(d, 's'); end, if ~isfolder(G), mkdir(G); end
    cfg = coder.config('lib');             % 정적 라이브러리 형태(실행 파일 아님)
    cfg.TargetLang = 'C++';
    cfg.GenCodeOnly = true;                % 컴파일은 colcon 이 한다
    cfg.GenerateReport = false;
    cfg.EnableOpenMP = false;
    % 문서(4절)는 EnableVariableSizing = false 이지만, 확정 후처리 코드는 median(Wh(1:nW)) 처럼 '최대 크기가 정해진' 가변 길이를 쓴다.
    % 확정 m파일을 바꾸지 않으려고 가변 크기는 켜되 동적 메모리 할당은 끈다 -> 모든 배열이 최대 크기로 고정(정적) 할당되어 문서의 고정 크기 의도와 같다.
    cfg.EnableVariableSizing = true;
    cfg.EnableDynamicMemoryAllocation = false;
    cfg.GenerateExampleMain = 'DoNotGenerate';
    cfg.MATLABSourceComments = false;
    %          frame dtIn srcL srcR tl         tr         W  speed yaw reset
    args = {0, 0, 0, 0, zeros(1, 4), zeros(1, 4), 0, 0, 0, false};
    codegen('-config', cfg, 'lane_post_entry', '-args', args, '-d', d, '-silent');
    % 빌드에 필요 없는 생성물 정리 (문서 4절)
    for x = {'_clang-format', 'codedescriptor.dmr', 'lane_post_entry_rtw.mk'}, f = fullfile(d, x{1}); if isfile(f), delete(f); end, end
    gc = fullfile(G, 'common'); if ~isfolder(gc), mkdir(gc); end                      % rtwtypes.h 가 부르는 tmwtypes.h (T7 의 gen/common 과 같은 방식)
    copyfile(fullfile(matlabroot, 'extern', 'include', 'tmwtypes.h'), gc, 'f');   % 원본이 읽기 전용이라 'f'
    delete(fullfile(d, '*.mat'));
    for x = {'examples', 'interface', 'html'}, f = fullfile(d, x{1}); if isfolder(f), rmdir(f, 's'); end, end
    fprintf('생성 완료: %s\n', d); dd = dir(fullfile(d, '*.*')); fprintf('  %s\n', dd(~[dd.isdir]).name);
    h = fileread(fullfile(d, 'lane_post_entry.h')); s = regexp(h, 'extern void lane_post_entry\([^;]*;', 'match', 'once'); fprintf('\n시그니처:\n%s\n', s);
end
