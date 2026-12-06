function lane_before_after_plot(beforeCsv, afterCsv)
% 후보정 전(이미지(2) 제어 모드 그래프에서 추출한 C0) vs 후보정 후(시뮬레이터 frames CSV) C0·C1 비교
% 전: digitize_img2.py 결과 (t_s, L1_c0, R1_c0) — C1 없음
% 후: lane_sim_v5 headless frames CSV (L1_c0, R1_c0, L1_c1, R1_c1)
here = fileparts(mfilename('fullpath'));
if nargin < 1 || isempty(beforeCsv), beforeCsv = fullfile(here,'out','이미지2_제어모드_C0_추출.csv'); end
if nargin < 2 || isempty(afterCsv),  afterCsv  = fullfile(here,'out','v5_2502-7000_seed1_c0thr0.3_h0.98_frames.csv'); end
B = readtable(beforeCsv); A = readtable(afterCsv);
cB1 = [0.55 0.75 1.00]; cB2 = [1.00 0.78 0.50];   % 전: 옅은 색
cA1 = [0.10 0.30 0.85]; cA2 = [0.85 0.40 0.05];   % 후: 진한 색
f = figure('Visible','off','Position',[0 0 2000 1100],'Color','w');
tl = tiledlayout(f,2,1,'TileSpacing','compact','Padding','compact');
title(tl, sprintf('L1·R1 C0·C1 후보정 전후 비교  (전: 제어 모드 그래프 이미지에서 추출 · 후: 시뮬레이터 직선 C0 안정화 0.3 m)'),'FontSize',16);
ax1 = nexttile(tl); hold(ax1,'on'); grid(ax1,'on');
plot(ax1,B.t_s,B.L1_c0,'-','Color',cB1,'LineWidth',2.2);
plot(ax1,B.t_s,B.R1_c0,'-','Color',cB2,'LineWidth',2.2);
plot(ax1,A.t_s,A.L1_c0,'-','Color',cA1,'LineWidth',1.3);
plot(ax1,A.t_s,A.R1_c0,'-','Color',cA2,'LineWidth',1.3);
yline(ax1,0,':k'); ylim(ax1,[-4 4]); xlim(ax1,[0 max(A.t_s)]);
ylabel(ax1,'C0 횡 위치 [m] (왼쪽 +)');
legend(ax1,{'L1 C0 후보정 전','R1 C0 후보정 전','L1 C0 후보정 후','R1 C0 후보정 후'},'Location','northeast');
ax2 = nexttile(tl); hold(ax2,'on'); grid(ax2,'on');
plot(ax2,A.t_s,A.L1_c1,'-','Color',cA1,'LineWidth',1.3);
plot(ax2,A.t_s,A.R1_c1,'-','Color',cA2,'LineWidth',1.3);
yline(ax2,0,':k'); ylim(ax2,[-0.4 0.5]); xlim(ax2,[0 max(A.t_s)]);
ylabel(ax2,'C1 기울기 [-]'); xlabel(ax2,'시간 [s]  (프레임 2502 = 0 s, 5 fps)');
legend(ax2,{'L1 C1 후보정 후','R1 C1 후보정 후'},'Location','northeast');
text(ax2,0.01,0.95,'후보정 전 C1: 원래 그래프(이미지)에 C1 이 없어 비교 불가','Units','normalized','FontSize',11,'Color',[0.4 0.4 0.4]);
linkaxes([ax1 ax2],'x');
% 바탕화면 저장 (이전 이미지는 New Folder 1 로)
desk = fullfile(getenv('HOME'),'Desktop'); arch = fullfile(desk,'New Folder 1');
if ~exist(arch,'dir'), mkdir(arch); end
old = [dir(fullfile(desk,'L1R1_C0C1_*.png')); dir(fullfile(desk,'L1R1_전후비교_*.png'))];
for k = 1:numel(old), movefile(fullfile(desk,old(k).name), fullfile(arch,old(k).name)); end
out = fullfile(desk, ['L1R1_전후비교_C0C1_' datestr(now,'yyyymmdd_HHMMSS') '.png']);
exportgraphics(f,out,'Resolution',100); close(f);
fprintf('저장: %s\n', out);
end
