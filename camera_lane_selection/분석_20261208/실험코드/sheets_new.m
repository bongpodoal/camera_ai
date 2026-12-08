R = '/Users/bong9ry/github/camera_ai/camera_lane_selection'; vd = fullfile(fileparts(R), '표준영상');
T = readtable('state_new1208.csv'); CC = load(fullfile(R,'적용영상','_cache','cand_cache.mat'));
cam = struct('fx',516.9537,'fy',516.8018,'cx',331.5627,'cy',191.5408,'H',1.1,'pitch',0.6*pi/180);
files = {'표준데이터_20261204_0801_교내1바퀴_1of2_000100-003750_5fps.mp4', 100; '표준데이터_20261204_0801_교내1바퀴_2of2_003751-007400_5fps.mp4', 3751};
if ~isfolder('sheets_new'), mkdir('sheets_new'); end
step = 10; tw = 224; th = 128; nc = 8; nr = 6; per = nc*nr; buf = {}; bf = []; sh = 0;
for ip = 1:2
  vr = VideoReader(fullfile(vd, files{ip,1})); fr = files{ip,2} - 1;
  while hasFrame(vr)
    rgb = readFrame(vr); fr = fr + 1; if mod(fr, step) ~= 0, continue; end
    j = fr - 99; r = T(j,:); img = rgb;
    for i = 1:CC.n(j), img = cl(img, squeeze(CC.P(j,i,:))', squeeze(CC.Xr(j,i,:))', cam, [190 190 190], false, 1); end
    if ~isnan(r.tl0), img = cl(img, [r.tl0 r.tl1 r.tl2 r.tl3], [2.35 7], cam, [20 70 255], r.srcL==0, 3); end
    if ~isnan(r.tr0), img = cl(img, [r.tr0 r.tr1 r.tr2 r.tr3], [2.35 7], cam, [255 130 0], r.srcR==0, 3); end
    s = sprintf('%d c%d L%d R%d', fr, r.nCand, r.srcL*(~isnan(r.tl0)) + 9*isnan(r.tl0), r.srcR*(~isnan(r.tr0)) + 9*isnan(r.tr0));
    img = imresize(img, [th tw]); img = insertText(img, [1 1], s, 'FontSize', 11, 'BoxOpacity', 0.6, 'BoxColor', 'black', 'TextColor', 'white');
    buf{end+1} = img; bf(end+1) = fr; %#ok<AGROW>
    if numel(buf) == per, sh = sh + 1; save_(buf, nc, nr, tw, th, sprintf('sheets_new/s%02d_%d-%d.png', sh, bf(1), bf(end))); buf = {}; bf = []; end
  end
end
if ~isempty(buf), sh = sh + 1; save_(buf, nc, nr, tw, th, sprintf('sheets_new/s%02d_%d-%d.png', sh, bf(1), bf(end))); end
function save_(buf, nc, nr, tw, th, fn)
  S = zeros(nr*th, nc*tw, 3, 'uint8');
  for k = 1:numel(buf), r = floor((k-1)/nc); c = mod(k-1, nc); S(r*th+(1:th), c*tw+(1:tw), :) = buf{k}; end
  imwrite(S, fn);
end
function img = cl(img, p, xr, cam, col, dashed, w)
  X = linspace(xr(1), xr(2), 300)'; Y = p(1)+p(2)*X+p(3)*X.^2+p(4)*X.^3; sp = sin(cam.pitch); cp = cos(cam.pitch); zc = X*cp + cam.H*sp;
  u = round(cam.cx + cam.fx*(-Y./zc)); v = round(cam.cy + cam.fy*((-X*sp + cam.H*cp)./zc)); [h, ww, ~] = size(img);
  for t = 1:numel(u), if dashed && mod(floor(t/15),2), continue; end, for d = -w:w, for e = -w:w, a=v(t)+d; b=u(t)+e; if a>=1&&a<=h&&b>=1&&b<=ww, img(a,b,:) = reshape(uint8(col),1,1,3); end, end, end, end
end
