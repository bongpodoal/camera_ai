function lane_heading_plot(noneCsv, headCsv)
% heading 입력 없음 vs 받음 — state_node(스테이트머신) 출력 L1·R1 C0·C1 + 시뮬레이터 차 헤딩 (폐루프, 구간 합침)
% 입력: 구간별 v6 headless 결과를 합친 CSV (out/v6_헤딩비교_ego*_구간합침_frames.csv, seg·psi_deg·dep 열 포함)
here = fileparts(mfilename('fullpath'));
if nargin < 1 || isempty(noneCsv), noneCsv = fullfile(here,'out','v6_헤딩비교_egonone_구간합침_frames.csv'); end
if nargin < 2 || isempty(headCsv), headCsv = fullfile(here,'out','v6_헤딩비교_egogpsyaw_구간합침_frames.csv'); end
B = readtable(noneCsv); A = readtable(headCsv);
B.t = (B.frame - 2502) * 0.2; A.t = (A.frame - 2502) * 0.2;
B = gapnan(B); A = gapnan(A);
cB1 = [0.55 0.75 1.00]; cB2 = [1.00 0.78 0.50]; cA1 = [0.10 0.30 0.85]; cA2 = [0.85 0.40 0.05];
f = figure('Visible','off','Position',[0 0 2000 1300],'Color','w');
tl = tiledlayout(f,3,1,'TileSpacing','compact','Padding','compact');
title(tl,'state\_node 출력 L1·R1 C0·C1  heading 없음 vs heading 받음 (GPS 헤딩 1 s 늦음)  · 폐루프 · 주시 3.5 m · 회색 = 제외 구간(알려진 이탈 지점)','FontSize',15);
gaps = [(2830-2502) (2900-2502); (5100-2502) (5300-2502); (5500-2502) (5960-2502)] * 0.2;
ax1 = nexttile(tl); hold(ax1,'on'); grid(ax1,'on'); shade(ax1,gaps,[-4 4]);
p = plot(ax1,B.t,B.L1_c0,'-','Color',cB1,'LineWidth',2.2); p(2) = plot(ax1,B.t,B.R1_c0,'-','Color',cB2,'LineWidth',2.2);
p(3) = plot(ax1,A.t,A.L1_c0,'-','Color',cA1,'LineWidth',1.1); p(4) = plot(ax1,A.t,A.R1_c0,'-','Color',cA2,'LineWidth',1.1);
yline(ax1,0,':k'); ylim(ax1,[-4 4]); ylabel(ax1,'C0 횡 위치 [m] (왼쪽 +)');
legend(ax1,p,{'L1 C0 heading 없음','R1 C0 heading 없음','L1 C0 heading 받음','R1 C0 heading 받음'},'Location','northeast');
ax2 = nexttile(tl); hold(ax2,'on'); grid(ax2,'on'); shade(ax2,gaps,[-0.6 0.6]);
p = plot(ax2,B.t,B.L1_c1,'-','Color',cB1,'LineWidth',2.2); p(2) = plot(ax2,B.t,B.R1_c1,'-','Color',cB2,'LineWidth',2.2);
p(3) = plot(ax2,A.t,A.L1_c1,'-','Color',cA1,'LineWidth',1.1); p(4) = plot(ax2,A.t,A.R1_c1,'-','Color',cA2,'LineWidth',1.1);
yline(ax2,0,':k'); ylim(ax2,[-0.6 0.6]); ylabel(ax2,'C1 기울기 [-]');
legend(ax2,p,{'L1 C1 heading 없음','R1 C1 heading 없음','L1 C1 heading 받음','R1 C1 heading 받음'},'Location','northeast');
ax3 = nexttile(tl); hold(ax3,'on'); grid(ax3,'on'); shade(ax3,gaps,[-60 60]);
p = plot(ax3,B.t,B.psi_deg,'-','Color',[0.6 0.6 0.6],'LineWidth',2.2); p(2) = plot(ax3,A.t,A.psi_deg,'-','Color',[0.1 0.6 0.3],'LineWidth',1.1);
yline(ax3,0,':k'); ylim(ax3,[-60 60]); ylabel(ax3,'차 헤딩 [°] (왼쪽 +, 구간 시작 = 0)'); xlabel(ax3,'시간 [s]  (프레임 2502 = 0 s, 5 fps)');
legend(ax3,p,{'heading 없음','heading 받음'},'Location','northeast');
linkaxes([ax1 ax2 ax3],'x'); xlim(ax1,[0 (7000-2502)*0.2]);
desk = fullfile(getenv('HOME'),'Desktop'); arch = fullfile(desk,'New Folder 1');
if ~exist(arch,'dir'), mkdir(arch); end
old = [dir(fullfile(desk,'L1R1_C0C1_*.png')); dir(fullfile(desk,'L1R1_전후비교_*.png')); dir(fullfile(desk,'L1R1_안정화비교_*.png')); dir(fullfile(desk,'L1R1_번호검사비교_*.png')); dir(fullfile(desk,'L1R1_헤딩비교_*.png'))];
for k = 1:numel(old), movefile(fullfile(desk,old(k).name), fullfile(arch,old(k).name)); end
out = fullfile(desk, ['L1R1_헤딩비교_' datestr(now,'yyyymmdd_HHMMSS') '.png']);
exportgraphics(f,out,'Resolution',100); close(f);
fprintf('저장: %s\n', out);
end

function T = gapnan(T)   % 구간 경계에서 선이 이어지지 않게 NaN 행 끼움
seg = string(T.seg); k = find(seg(2:end) ~= seg(1:end-1));
for j = numel(k):-1:1
  r = T(k(j),:); v = varfun(@isnumeric, r, 'OutputFormat','uniform');
  nm = r.Properties.VariableNames(v); for q = 1:numel(nm), r.(nm{q}) = NaN; end
  T = [T(1:k(j),:); r; T(k(j)+1:end,:)];
end
end

function shade(ax, gaps, yl)
for g = 1:size(gaps,1)
  patch(ax,[gaps(g,1) gaps(g,2) gaps(g,2) gaps(g,1)],[yl(1) yl(1) yl(2) yl(2)],[0.85 0.85 0.85],'EdgeColor','none','FaceAlpha',0.6,'HandleVisibility','off');
end
end
