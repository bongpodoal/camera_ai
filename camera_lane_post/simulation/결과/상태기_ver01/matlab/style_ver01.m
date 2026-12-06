function S = style_ver01(runDir)
%STYLE_VER01  그림 공통 설정 (글꼴 · 상태 색 · 폴더)
%   runDir = 실행 폴더 이름 (예: '20261203_2016_표준데이터전체_카메라1.1m_후보정켬') 또는 전체 경로.
%   입력 = runDir/data/*.csv · 그림 = runDir/결과_matlab/
here = fileparts(mfilename('fullpath'));
S.root = fileparts(here);
if ~isfolder(runDir), runDir = fullfile(S.root, runDir); end
assert(isfolder(runDir), '실행 폴더가 없음: %s', runDir);
S.run = runDir;
S.data = fullfile(runDir, 'data');
S.out = fullfile(runDir, '결과_matlab'); if ~exist(S.out, 'dir'), mkdir(S.out); end
S.font = 'Noto Sans CJK KR';
set(groot, 'defaultAxesFontName', S.font, 'defaultTextFontName', S.font, 'defaultLegendFontName', S.font, ...
    'defaultAxesFontSize', 10, 'defaultFigureColor', 'w');
S.bg = [0.812 0.925 0.812; 0.992 0.890 0.690; 0.965 0.788 0.788];     % 배경 띠: Good · Normal · Bad
S.col = [0.180 0.620 0.267; 0.941 0.706 0.161; 0.839 0.271 0.271];    % 막대: Good · Normal · Bad
S.name = {'Good', 'Normal', 'Bad'};
S.trname = {'T1', 'T2', 'T3', 'T4', 'T5', 'T0'};
end
