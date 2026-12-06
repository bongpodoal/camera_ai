%RUN_ALL_VER01  상태기 ver01 그림을 MATLAB 으로 모두 만들기
%   MATLAB 에서:   cd ~/Desktop/차선신뢰도_시뮬레이션_20261202/결과/상태기_ver01/matlab ; run_all_ver01
%   터미널에서:    matlab -batch "cd('~/Desktop/차선신뢰도_시뮬레이션_20261202/결과/상태기_ver01/matlab'); run_all_ver01"
%   실행 폴더(날짜_시간_내용)마다:  입력 = 실행폴더/data/*.csv   그림 = 실행폴더/결과_matlab/*.png
%   상태기는 MATLAB 에서 다시 계산(lane_state_machine_ver01.m)하고 Python 결과와 같은지 출력함.
%   새 실행을 그리려면 아래 목록에 한 줄 추가.
here = fileparts(mfilename('fullpath')); addpath(here);
% ---- 표준 데이터 전체 (프레임 2502~7007): 점수 · C0~C3 (배경 = 상태)
plot_full_run_ver01('20261203_2016_표준데이터전체_카메라1.1m_후보정켬', '카메라 1.1 m · 후보정 켬');
plot_full_run_ver01('20261203_2024_표준데이터전체_카메라1.1m_C0안정화뺌', '카메라 1.1 m · C0 0.3 m 안정화 뺌');
plot_full_run_ver01('20261203_2032_표준데이터전체_카메라1.1m_새C0튐거절3프레임', '카메라 1.1 m · 새 C0 튐 거절 3프레임');
plot_full_run_ver01('20261203_2032_표준데이터전체_카메라1.1m_새C0튐거절5프레임', '카메라 1.1 m · 새 C0 튐 거절 5프레임');
% ---- RGB 시나리오 162개 (11,340장)
R = '20261203_2016_RGB시나리오162개_예전설정1.2m';
plot_all_frames_ver01(R);        % 모든 프레임 상태
plot_lane_condition_ver01(R);    % 차선 조건별 상태 비율
plot_scenario_ver01(R);          % 시나리오 예시 (점수 + 전환 이유)
% ---- 프레임 보기 (RGB + 상태 + 그래프, 창으로 엶):  lane_frame_viewer_ver01('<표준데이터 실행 폴더>')
disp('끝');
