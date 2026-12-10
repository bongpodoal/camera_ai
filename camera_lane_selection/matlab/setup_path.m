function setup_path()
% 최신화: 2026-12-10 17:26 — VS Code 실행 버튼용 MATLAB 경로 추가
% SETUP_PATH  camera_lane_selection 의 실행용 m파일 폴더를 MATLAB 경로에 넣는다 (VS Code ▶ 실행 버튼이 파일 이름으로 부르기 때문에 필요).
%   ~/Documents/MATLAB/startup.m 이 MATLAB 을 켤 때마다 부른다 (VS Code 가 띄우는 MATLAB 포함). 손으로: setup_path
%   하위 폴더는 넣지 않는다: 4_디버깅m파일/엔진 · 2_시뮬링크/std 등은 같은 이름 함수(lane_cand 등)가 있어 각 스크립트가 필요할 때 직접 addpath 한다.
    m = fileparts(mfilename('fullpath')); cl = fileparts(m);                      % .../camera_lane_selection/matlab · .../camera_lane_selection
    d = {fullfile(m, '1_m파일'), fullfile(m, '2_시뮬링크'), fullfile(m, '4_디버깅m파일'), fullfile(m, '5_신뢰도노드_ver02_6'), fullfile(cl, '적용영상'), m};
    d = d(cellfun(@isfolder, d));
    addpath(d{:}, '-end');                                                         % 맨 뒤에 넣음: 스크립트가 addpath 로 앞에 넣는 엔진 폴더가 우선
    fprintf('[setup_path] camera_lane_selection m파일 폴더 %d개 경로 추가\n', numel(d));
end
