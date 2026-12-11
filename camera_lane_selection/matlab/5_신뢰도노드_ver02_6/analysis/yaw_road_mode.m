function [mode, avg] = yaw_road_mode(frames)
%YAW_ROAD_MODE  요레이트 기준 직선(0) · 곡선(1) 판정 (분석용 잠정값, 노드에는 넣지 않음)
%   최근 15프레임 요레이트 평균의 크기 avg 가 1.3 deg/s 이상으로 17프레임 연속이면 곡선,
%   0.4 deg/s 미만으로 17프레임 연속이면 직선, 그 밖은 직전 판정 유지 (처음은 직선)
%   요레이트: yaw_from_video.py 가 영상에서 추정한 결과/yaw_video.csv
M = 15; N = 17; ON = 1.3; OFF = 0.4;
Y = readtable(fullfile(fileparts(mfilename('fullpath')), '결과', 'yaw_video.csv'));
assert(isequal(Y.frame, frames), '요레이트 파일과 결과의 프레임이 다름');
w = Y.yaw_deg_s; w(~isfinite(w)) = 0;
avg = abs(movmean(w, [M - 1 0]));
mode = zeros(numel(w), 1); m = 0; a = 0; b = 0;
for k = 1:numel(w)
    if avg(k) >= ON, a = a + 1; b = 0; if a >= N, m = 1; end
    elseif avg(k) < OFF, b = b + 1; a = 0; if b >= N, m = 0; end
    else, a = 0; b = 0;
    end
    mode(k) = m;
end
end
