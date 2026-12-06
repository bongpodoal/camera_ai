function lane_idcheck_plot(offCsv, onCsv)
% 차선 번호 바뀜 검사 끔 vs 켬 — state_node(스테이트머신) 출력 L1·R1 C0·C1 + 차 헤딩 비교 (시뮬레이터 v6 headless 결과)
% offCsv/onCsv: v6 frames CSV (같은 조건, 검사만 다름). 헤딩은 같은 이름의 0x320 CSV(_frames 뺀 것)에서 읽음
here = fileparts(mfilename('fullpath'));
if nargin < 1 || isempty(offCsv), offCsv = fullfile(here,'out','v6_3400-4600_seed1_closed_idoff_Ld2_h0.98_frames.csv'); end
if nargin < 2 || isempty(onCsv),  onCsv  = fullfile(here,'out','v6_3400-4600_seed1_closed_idon_Ld2_h0.98_frames.csv'); end
B = readtable(offCsv); A = readtable(onCsv);
B.t_s = (B.frame - 2502) * 0.2; A.t_s = (A.frame - 2502) * 0.2;          % 시간축: 프레임 2502 = 0 s (다른 그래프와 같음)
HB = readtable(strrep(offCsv,'_frames.csv','.csv')); HA = readtable(strrep(onCsv,'_frames.csv','.csv'));
cB1 = [0.55 0.75 1.00]; cB2 = [1.00 0.78 0.50]; cA1 = [0.10 0.30 0.85]; cA2 = [0.85 0.40 0.05];
f = figure('Visible','off','Position',[0 0 2000 1300],'Color','w');
tl = tiledlayout(f,3,1,'TileSpacing','compact','Padding','compact');
[~,nm] = fileparts(onCsv);
title(tl, sprintf('state\\_node 출력 L1·R1  차선 번호 바뀜 검사 끔 vs 켬  (폐루프 · 주시거리 2.0 m 로 S자 주행 유도 · %s)', strrep(nm,'_','\_')),'FontSize',15);
fx = A.t_s(A.idfix > 0);
ax1 = nexttile(tl); hold(ax1,'on'); grid(ax1,'on');
plot(ax1,B.t_s,B.L1_c0,'-','Color',cB1,'LineWidth',2.2); plot(ax1,B.t_s,B.R1_c0,'-','Color',cB2,'LineWidth',2.2);
plot(ax1,A.t_s,A.L1_c0,'-','Color',cA1,'LineWidth',1.2); plot(ax1,A.t_s,A.R1_c0,'-','Color',cA2,'LineWidth',1.2);
if ~isempty(fx), plot(ax1,fx,3.6*ones(size(fx)),'v','Color',[0.75 0.2 0.9],'MarkerFaceColor',[0.75 0.2 0.9],'MarkerSize',5); end
yline(ax1,0,':k'); ylim(ax1,[-4 4]); ylabel(ax1,'C0 횡 위치 [m] (왼쪽 +)');
legend(ax1,{'L1 C0 검사 끔','R1 C0 검사 끔','L1 C0 검사 켬','R1 C0 검사 켬','검사로 고친 프레임'},'Location','northeast');
ax2 = nexttile(tl); hold(ax2,'on'); grid(ax2,'on');
plot(ax2,B.t_s,B.L1_c1,'-','Color',cB1,'LineWidth',2.2); plot(ax2,B.t_s,B.R1_c1,'-','Color',cB2,'LineWidth',2.2);
plot(ax2,A.t_s,A.L1_c1,'-','Color',cA1,'LineWidth',1.2); plot(ax2,A.t_s,A.R1_c1,'-','Color',cA2,'LineWidth',1.2);
yline(ax2,0,':k'); ylim(ax2,[-1.2 1.2]); ylabel(ax2,'C1 기울기 [-]');
legend(ax2,{'L1 C1 검사 끔','R1 C1 검사 끔','L1 C1 검사 켬','R1 C1 검사 켬'},'Location','northeast');
ax3 = nexttile(tl); hold(ax3,'on'); grid(ax3,'on');
tb = (HB.camera_frame - 2502) * 0.2; ta = (HA.camera_frame - 2502) * 0.2;
wr = @(d) mod(d + 180, 360) - 180;                                      % ±180° 로 접음 (돌아 버린 경우)
plot(ax3,tb,wr(HB.psi_deg),'-','Color',[0.6 0.6 0.6],'LineWidth',2.2); plot(ax3,ta,wr(HA.psi_deg),'-','Color',[0.1 0.6 0.3],'LineWidth',1.2);
dB = HB.departure > 0; dA = HA.departure > 0;
plot(ax3,tb(dB),zeros(nnz(dB),1)+170,'.','Color',[0.9 0.2 0.2],'MarkerSize',6);
plot(ax3,ta(dA),zeros(nnz(dA),1)+160,'.','Color',[0.1 0.4 0.2],'MarkerSize',6);
yline(ax3,0,':k'); ylim(ax3,[-185 185]); ylabel(ax3,'차 헤딩 [°] (왼쪽 +)'); xlabel(ax3,'시간 [s]  (프레임 2502 = 0 s, 5 fps)');
legend(ax3,{'헤딩 검사 끔','헤딩 검사 켬','이탈 중 (검사 끔)','이탈 중 (검사 켬)'},'Location','northeast');
linkaxes([ax1 ax2 ax3],'x'); xlim(ax1,[min(A.t_s) max(A.t_s)]);
desk = fullfile(getenv('HOME'),'Desktop'); arch = fullfile(desk,'New Folder 1');
if ~exist(arch,'dir'), mkdir(arch); end
old = [dir(fullfile(desk,'L1R1_C0C1_*.png')); dir(fullfile(desk,'L1R1_전후비교_*.png')); dir(fullfile(desk,'L1R1_안정화비교_*.png')); dir(fullfile(desk,'L1R1_번호검사비교_*.png'))];
for k = 1:numel(old), movefile(fullfile(desk,old(k).name), fullfile(arch,old(k).name)); end
out = fullfile(desk, ['L1R1_번호검사비교_' datestr(now,'yyyymmdd_HHMMSS') '.png']);
exportgraphics(f,out,'Resolution',100); close(f);
fprintf('저장: %s\n', out);
end
