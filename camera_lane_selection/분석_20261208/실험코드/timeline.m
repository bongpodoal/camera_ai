T = readtable('state_now.csv'); f = T.frame;
segs = [100 1300; 1300 2500; 2500 3700; 3700 4900; 4900 6100; 6100 7400];
for s = 1:size(segs,1)
  fg = figure('Visible','off','Position',[0 0 1800 900],'Color','w');
  m = f >= segs(s,1) & f <= segs(s,2);
  subplot(3,1,1); hold on; grid on
  cols = {[0.6 0.6 0.6],[0 0.3 1],[0.4 0.7 1],[0.9 0.2 0.9]};
  for side = 1:2
    if side==1, a0 = T.tl0; src = T.srcL; c = [0 0.3 1]; else, a0 = T.tr0; src = T.srcR; c = [1 0.5 0]; end
    mm = m & src==1; plot(f(mm), a0(mm), '.', 'Color', c, 'MarkerSize', 6);
    mm = m & src==2; plot(f(mm), a0(mm), 'o', 'Color', c, 'MarkerSize', 3);
    mm = m & src==0 & ~isnan(a0); plot(f(mm), a0(mm), 'x', 'Color', c*0.5+0.5, 'MarkerSize', 3);
  end
  ylim([-3.2 3.2]); xlim(segs(s,:)); ylabel('a0 (m)'); title('L 파랑 / R 주황 : · 실측  o 추정  x 가상');
  subplot(3,1,2); hold on; grid on
  C = readtable('cands.csv'); mc = C.frame>=segs(s,1) & C.frame<=segs(s,2);
  y3 = C.a0 + 3*C.a1 + 9*C.a2 + 27*C.a3; strong = C.conf>=0.25 & (C.x1-C.x0)>=2.5;
  scatter(C.frame(mc & strong), y3(mc & strong), 6, C.conf(mc & strong), 'filled'); 
  plot(C.frame(mc & ~strong), y3(mc & ~strong), '.', 'Color', [0.8 0.8 0.8], 'MarkerSize', 4);
  colormap(gca, turbo); caxis([0.25 0.8]); colorbar; ylim([-3.5 3.5]); xlim(segs(s,:)); ylabel('후보 Y(X=3m)'); title('후보 (색 = 신뢰도, 회색 = 약한 후보)');
  subplot(3,1,3); hold on; grid on
  plot(f(m), T.W(m), 'k-'); plot(f(m), T.tl0(m)-T.tr0(m), 'r.', 'MarkerSize', 4); plot(f(m), T.nCand(m)*0.5, 'g-');
  xlim(segs(s,:)); ylim([0 5]); legend('W', 'tl0-tr0', 'nCand×0.5'); 
  exportgraphics(fg, sprintf('tl_%d.png', s), 'Resolution', 80); close(fg);
end
