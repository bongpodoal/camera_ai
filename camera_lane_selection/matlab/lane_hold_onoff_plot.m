function lane_hold_onoff_plot(csvPath)
% 직선 C0 안정화(0.3 m) 넣기 전(스테이트머신 원래 출력) vs 넣은 후 L1·R1 C0·C1 비교
% 같은 시뮬레이터 frames CSV 의 L1raw/R1raw(안정화 전) 와 L1/R1(안정화 후) 사용
here = fileparts(mfilename('fullpath'));
if nargin < 1 || isempty(csvPath), csvPath = fullfile(here,'out','v5_2502-7000_seed1_c0thr0.3_h0.98_frames.csv'); end
A = readtable(csvPath); t = A.t_s;
cB1 = [0.55 0.75 1.00]; cB2 = [1.00 0.78 0.50];   % 안 넣음: 옅은 색
cA1 = [0.10 0.30 0.85]; cA2 = [0.85 0.40 0.05];   % 넣음: 진한 색
f = figure('Visible','off','Position',[0 0 2000 1100],'Color','w');
tl = tiledlayout(f,2,1,'TileSpacing','compact','Padding','compact');
title(tl,'L1·R1 C0·C1  직선 C0 안정화 0.3 m  안 넣음 vs 넣음  (프레임 2502~6999, 카메라 높이 0.98 m)','FontSize',16);
ax1 = nexttile(tl); hold(ax1,'on'); grid(ax1,'on');
plot(ax1,t,A.L1raw_c0,'-','Color',cB1,'LineWidth',2.2);
plot(ax1,t,A.R1raw_c0,'-','Color',cB2,'LineWidth',2.2);
plot(ax1,t,A.L1_c0,'-','Color',cA1,'LineWidth',1.2);
plot(ax1,t,A.R1_c0,'-','Color',cA2,'LineWidth',1.2);
yline(ax1,0,':k'); ylim(ax1,[-4 4]); xlim(ax1,[0 max(t)]);
ylabel(ax1,'C0 횡 위치 [m] (왼쪽 +)');
legend(ax1,{'L1 C0 안 넣음','R1 C0 안 넣음','L1 C0 0.3 넣음','R1 C0 0.3 넣음'},'Location','northeast');
ax2 = nexttile(tl); hold(ax2,'on'); grid(ax2,'on');
plot(ax2,t,A.L1raw_c1,'-','Color',cB1,'LineWidth',2.2);
plot(ax2,t,A.R1raw_c1,'-','Color',cB2,'LineWidth',2.2);
plot(ax2,t,A.L1_c1,'-','Color',cA1,'LineWidth',1.2);
plot(ax2,t,A.R1_c1,'-','Color',cA2,'LineWidth',1.2);
yline(ax2,0,':k'); ylim(ax2,[-0.4 0.5]); xlim(ax2,[0 max(t)]);
ylabel(ax2,'C1 기울기 [-]'); xlabel(ax2,'시간 [s]  (프레임 2502 = 0 s, 5 fps)');
legend(ax2,{'L1 C1 안 넣음','R1 C1 안 넣음','L1 C1 0.3 넣음','R1 C1 0.3 넣음'},'Location','northeast');
linkaxes([ax1 ax2],'x');
desk = fullfile(getenv('HOME'),'Desktop'); arch = fullfile(desk,'New Folder 1');
if ~exist(arch,'dir'), mkdir(arch); end
old = [dir(fullfile(desk,'L1R1_C0C1_*.png')); dir(fullfile(desk,'L1R1_전후비교_*.png')); dir(fullfile(desk,'L1R1_안정화비교_*.png'))];
for k = 1:numel(old), movefile(fullfile(desk,old(k).name), fullfile(arch,old(k).name)); end
out = fullfile(desk, ['L1R1_안정화비교_C0기준0.3_' datestr(now,'yyyymmdd_HHMMSS') '.png']);
exportgraphics(f,out,'Resolution',100); close(f);
fprintf('저장: %s\n', out);
end
