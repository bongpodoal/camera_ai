function render(frames, outdir)
% 프레임별 진단 그림: 좌상 원본+state, 우상 원본+확률, 좌하 BEV확률+점(0.5 흰/0.3 노랑)+후보(채택 색, 탈락 회색), 우하 텍스트
R = '/Users/bong9ry/github/camera_ai/camera_lane_selection'; addpath(fullfile(R,'matlab','1_m파일'));
if ~isfolder(outdir), mkdir(outdir); end
T = readtable('state_now.csv');
vd = fullfile(fileparts(R), '표준영상');
v1 = VideoReader(fullfile(vd,'표준데이터_20261204_0801_교내1바퀴_1of2_000100-003750_5fps.mp4'));
v2 = VideoReader(fullfile(vd,'표준데이터_20261204_0801_교내1바퀴_2of2_003751-007400_5fps.mp4'));
cam = struct('fx',516.9537,'fy',516.8018,'cx',331.5627,'cy',191.5408,'H',1.1,'pitch',2.4*pi/180);
for fr = frames(:)'
  if fr <= 3750, vr = v1; k = fr - 100; else, vr = v2; k = fr - 3751; end
  vr.CurrentTime = k / vr.FrameRate; rgb = readFrame(vr);
  prob = lane_perception('prob', rgb); bev = lane_cand('bev', prob);
  [n, P, Xr, C] = lane_cand('run', prob, fr);
  tried = trylanes(bev, fr, 0.5); tried3 = trylanes(bev, fr, 0.3);
  r = T(T.frame == fr, :);
  % 패널1: 원본 + 후보 + state
  A = rgb;
  for i = 1:n, A = camline(A, P(i,:), Xr(i,:), cam, [200 200 200], false); end
  if ~isnan(r.tl0), A = camline(A, [r.tl0 r.tl1 r.tl2 r.tl3], [2.35 7], cam, [20 70 255], r.srcL == 0, 2); end
  if ~isnan(r.tr0), A = camline(A, [r.tr0 r.tr1 r.tr2 r.tr3], [2.35 7], cam, [255 130 0], r.srcR == 0, 2); end
  % 패널2: 확률 오버레이
  B = double(rgb)/255; pm = prob; B(:,:,1) = B(:,:,1).*(1-pm) + pm; B(:,:,2) = B(:,:,2).*(1-pm); B(:,:,3) = B(:,:,3).*(1-pm) + pm*0.2;
  B(prob>0.3 & prob<=0.5) = B(prob>0.3 & prob<=0.5); B = uint8(B*255);
  % 위쪽 BEV 범위 경계 표시 (X=2.35, 7)
  for X = [2.35 7], v = round(cam.cy + cam.fy*((-X*sin(cam.pitch)+cam.H*cos(cam.pitch))/(X*cos(cam.pitch)+cam.H*sin(cam.pitch)))); if v>=1 && v<=384, B(v,1:4:end,:) = 255; end, end
  % 패널3: BEV
  G = uint8(repmat(bev*200, [1 1 3]));
  G = up(G, 2);
  [pts, ~, np] = lane_cand('points', bev, 0.3); for q = 1:np, G = dot(G, pts(q,:), [255 220 0]); end
  [pts, ~, np] = lane_cand('points', bev, 0.5); for q = 1:np, G = dot(G, pts(q,:), [255 255 255]); end
  for q = 1:size(tried,1), if tried(q,1) == 0 && tried(q,9) > 0, G = bevline(G, tried(q,2:5), tried(q,6:7), [120 120 120]); end, end
  cols = [255 60 60; 60 255 60; 60 160 255; 255 0 255; 0 255 255; 255 255 0; 255 128 0; 128 0 255];
  for i = 1:n, G = bevline(G, P(i,:), Xr(i,:), cols(i,:)); end
  if ~isnan(r.tl0), G = bevline(G, [r.tl0 r.tl1 r.tl2 r.tl3], [2.35 7], [20 70 255], r.srcL==0); end
  if ~isnan(r.tr0), G = bevline(G, [r.tr0 r.tr1 r.tr2 r.tr3], [2.35 7], [255 130 0], r.srcR==0); end
  img = zeros(384 + 470, 672*2, 3, 'uint8'); img(1:384,1:672,:) = A; img(1:384,673:end,:) = B; img(385:384+466, 1:602, :) = G;
  s = sprintf('frame %d  nCand %d  srcL %d srcR %d (1 meas 2 hold 0 virt/none)\nL a0 %+.2f a1 %+.3f   R a0 %+.2f a1 %+.3f   W %.2f\n', fr, n, r.srcL, r.srcR, r.tl0, r.tl1, r.tr0, r.tr1, r.W);
  s = [s sprintf('채택 후보 (Y@3m, a1, a2, X범위, conf):\n')];
  for i = 1:n, y3 = P(i,1)+3*P(i,2)+9*P(i,3)+27*P(i,4); s = [s sprintf(' %d: %+.2f %+.3f %+.4f [%.1f %.1f] %.2f\n', i, y3, P(i,2), P(i,3), Xr(i,1), Xr(i,2), C(i))]; end %#ok<AGROW>
  s = [s sprintf('탈락(0.5): ')]; for q = 1:size(tried,1), if tried(q,1)==0 && tried(q,9)>0, s = [s sprintf('[%+.2f n%d %.1fm] ', tried(q,2)+3*tried(q,3), tried(q,9), tried(q,7)-tried(q,6))]; end, end %#ok<AGROW>
  s = [s sprintf('\n0.3 문턱 채택: ')]; for q = 1:size(tried3,1), if tried3(q,1)==1, y3 = tried3(q,2)+3*tried3(q,3)+9*tried3(q,4)+27*tried3(q,5); s = [s sprintf('[%+.2f %.2f %.1fm] ', y3, tried3(q,8), tried3(q,7)-tried3(q,6))]; end, end %#ok<AGROW>
  try, img = insertText(img, [610 392], s, 'FontSize', 15, 'BoxOpacity', 0, 'TextColor', 'white', 'Font', 'AppleGothic'); catch, try, img = insertText(img, [610 392], s, 'FontSize', 15, 'BoxOpacity', 0, 'TextColor', 'white'); catch, end, end
  imwrite(img, fullfile(outdir, sprintf('%06d.png', fr)));
end
end

function L = trylanes(bev, fr, thr)   % 순차 RANSAC 8회, 탈락 포함 [valid a0..a3 x0 x1 conf n]
  [pts, pw, np] = lane_cand('points', bev, thr); left = ones(512,1); alive = 1; L = zeros(8, 9);
  for k = 1:8
    [best, ok] = lane_cand('ransac', k, pts, pw, np, left, alive, fr); alive = ok;
    [ii, cf, xr, nn] = lane_cand('fit', pts, best, ok); [lane, left] = lane_cand('validate', pts, pw, ii, cf, xr, nn, left, ok);
    if lane(1) > 0, L(k,:) = lane; elseif ok, L(k,:) = [0 cf xr 0 nn]; end
  end
end
function G = up(G, s), G = imresize(G, s, 'nearest'); end
function [r, c] = b2p(X, Y), r = round(((7 - X)/0.02 + 1)*2); c = round(((3 - Y)/0.02 + 1)*2); end
function G = dot(G, p, col)
  [r, c] = b2p(p(1), p(2)); for dr = -2:2, for dc = -2:2, a = r+dr; b = c+dc; if a>=1 && a<=size(G,1) && b>=1 && b<=size(G,2), G(a,b,:) = col; end, end, end
end
function G = bevline(G, p, xr, col, dashed)
  if nargin < 5, dashed = false; end
  X = linspace(xr(1), xr(2), 300); Y = p(1)+p(2)*X+p(3)*X.^2+p(4)*X.^3;
  for t = 1:numel(X), if dashed && mod(floor(t/12),2), continue; end, [r, c] = b2p(X(t), Y(t)); for d = -1:1, for e = -1:1, a=r+d; b=c+e; if a>=1 && a<=size(G,1) && b>=1 && b<=size(G,2), G(a,b,:) = col; end, end, end, end
end
function img = camline(img, p, xr, cam, col, dashed, w)
  if nargin < 7, w = 1; end
  X = linspace(xr(1), xr(2), 400)'; Y = p(1)+p(2)*X+p(3)*X.^2+p(4)*X.^3; sp = sin(cam.pitch); cp = cos(cam.pitch); zc = X*cp + cam.H*sp;
  u = round(cam.cx + cam.fx*(-Y./zc)); v = round(cam.cy + cam.fy*((-X*sp + cam.H*cp)./zc)); [h, ww, ~] = size(img);
  for t = 1:numel(u), if dashed && mod(floor(t/20),2), continue; end, for d = -w:w, for e = -w:w, a=v(t)+d; b=u(t)+e; if a>=1&&a<=h&&b>=1&&b<=ww, img(a,b,:) = reshape(uint8(col),1,1,3); end, end, end, end
end
