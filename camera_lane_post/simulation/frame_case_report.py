#!/usr/bin/env python3
"""프레임 케이스 56개를 실제 데이터에 적용: RGB 시나리오 162개(원본 경로와 비교 가능) + 칩 실차 기록(표준 데이터 4506 프레임).
결과: 결과/20261202_2348_케이스_페이지/프레임케이스/index.html · 케이스표.csv · 격자_새판정.png · 격자_기존판정.png"""
import os, sys, html, numpy as np, pandas as pd, warnings; warnings.filterwarnings('ignore')
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
import frame_cases as F
FP = '/usr/share/fonts/opentype/noto/NotoSansCJK-Medium.ttc'; fm.fontManager.addfont(FP); plt.rcParams['font.family'] = fm.FontProperties(fname=FP).get_name(); plt.rcParams['axes.unicode_minus'] = False
O = '결과/20261202_2348_케이스_페이지/프레임케이스'; os.makedirs(O, exist_ok=True)
NM = F.NM; COL = {1: '#2e9e44', 2: '#f2a600', 3: '#e03b3b'}; LC = {'H': '#2e9e44', 'L': '#f28c28', 'V_H': '#9a9a9a', 'V_L': '#6b6b6b', 'X': '#e03b3b'}

# ---- 데이터
R = pd.read_pickle('scen/analyzed2.pkl'); R = R[~R.sid.str.startswith('REF')].sort_values(['sid', 'frame']).reset_index(drop=True)
R = F.apply(R, 'sid'); R['err'] = R.e5 > 0.3; R['nopath'] = ~np.isfinite(R.e5)
sys.path.insert(0, 'simulator'); import sim_data
C, _ = sim_data.load('chip'); C = C.sort_values('frame').reset_index(drop=True); C['sid'] = 'chip'; C = F.apply(C, 'sid')
R['l'] = [NM.get(int(a), 'X') if v == 1 else '-' for a, v in zip(R.status_l.fillna(0), R.valid)]; R['r'] = [NM.get(int(a), 'X') if v == 1 else '-' for a, v in zip(R.status_r.fillna(0), R.valid)]
ok = R[R.ref_ok]                                                         # 원본 경로가 H/H 로 확실한 프레임만 오차 평가

# ---- 케이스별 집계
rows = []
for _, c in F.CASES.iterrows():
    d = ok[ok.case == c.ID]; dc = C[C.case == c.ID]
    ex = R[R.case == c.ID]
    rows.append(dict(ID=c.ID, 직전=c.직전, 조건=c.조건, 판정=F.SN[c.판정], RGB프레임=len(d), 칩프레임=len(dc),
                     틀림_03m=d.err.mean() * 100 if len(d) else np.nan, 경로없음=d.nopath.mean() * 100 if len(d) else np.nan,
                     오차중앙=np.nanmedian(d.e5.replace(np.inf, np.nan)) if len(d) else np.nan,
                     기존_Good=(d.old == 1).mean() * 100 if len(d) else np.nan, 기존_Normal=(d.old == 2).mean() * 100 if len(d) else np.nan, 기존_Bad=(d.old == 3).mean() * 100 if len(d) else np.nan,
                     예=f'{ex.sid.iloc[0]}:{int(ex.frame.iloc[0])}' if len(ex) else ''))
T = pd.DataFrame(rows).round(1); T.to_csv(f'{O}/케이스표.csv', index=False, encoding='utf-8-sig')

# ---- 전체 비교: Request 2(Good·Normal) 인데 경로가 0.3 m 넘게 틀린 프레임
req_old = ok.old <= 2; req_new = ok.new <= 2
S = dict(평가프레임=len(ok), 위험_기존=int((req_old & ok.err).sum()), 위험_새=int((req_new & ok.err).sum()),
         놓친좋은_기존=int((~req_old & ~ok.err).sum()), 놓친좋은_새=int((~req_new & ~ok.err).sum()),
         good_틀림_기존=(ok.err[ok.old == 1].mean() * 100), good_틀림_새=(ok.err[ok.new == 1].mean() * 100),
         normal_틀림_새=(ok.err[ok.new == 2].mean() * 100), bad_틀림_새=(ok.err[ok.new == 3].mean() * 100),
         칩_기존=C.old.map(F.SN).value_counts().to_dict(), 칩_새=C.new.map(F.SN).value_counts().to_dict())
print(S)

# ---- 격자: 조합 × 몇 번째 프레임 (직전 Good/Normal)
G0 = ok[ok.valid == 1].copy()                                            # 판정과 상관없이 모든 프레임 (근거 데이터)
def gname(l, r, sc):
    g, side, b = F.side_case(l, r, sc); return g + (f' ({b})' if b else '')
G0['grp'] = [gname(l, r, min(a, b)) for l, r, a, b in zip(G0.l, G0.r, G0.score_l, G0.score_r)]
G0 = G0.sort_values(['sid', 'frame']); n = []; prev = None; k = 0
for s_, g_ in zip(G0.sid, G0.grp):
    k = k + 1 if (s_, g_) == prev else 1; prev = (s_, g_); n.append(k)
G0['nn'] = np.minimum(n, 15)
order = ['H/H', 'H+L', 'H+V_H (점수10)', 'H+V_H (점수6~9)', 'H+V_H (점수6미만)', 'H+V_L', 'H+X', 'L/L', 'L+V_L', 'L+X', 'V_L/V_L', 'V_L+X', 'X/X']
def rule_state(grp, nn):
    g = grp.split(' (')[0]; b = grp.split(' (')[1][:-1] if '(' in grp else ''
    for gg, sc_, a, bb, st in F.RULE:
        if gg == g and sc_ == b and nn >= a and (bb is None or nn <= bb): return st
    return 3
for which in ('새', '기존'):
    fig, ax = plt.subplots(figsize=(13, 6.4))
    for yi, grp in enumerate(order):
        for nn in range(1, 16):
            d = G0[(G0.grp == grp) & (G0.nn == nn)]
            if which == '새': st = rule_state(grp, nn)
            else:
                st = int(d.old.mode().iloc[0]) if len(d) else (1 if grp in ('H/H', 'H+L', 'L/L') else (3 if grp == 'X/X' and nn >= 3 else 2))
            ax.add_patch(plt.Rectangle((nn - 0.5, yi - 0.5), 1, 1, color=COL[st], alpha=0.85 if len(d) else 0.35, lw=0))
            if len(d): ax.text(nn, yi, f'{d.err.mean() * 100:.0f}%\n{len(d)}', ha='center', va='center', fontsize=7, color='white' if st != 2 else '#333')
    ax.set_xlim(0.5, 15.5); ax.set_ylim(len(order) - 0.5, -0.5); ax.set_yticks(range(len(order))); ax.set_yticklabels(order, fontsize=10)
    ax.set_xticks(range(1, 16)); ax.set_xticklabels([str(i) for i in range(1, 15)] + ['15+']); ax.set_xlabel('그 조합이 이어진 프레임 수 (1 프레임 = 0.2 s)')
    ax.set_title(f'{which} 판정 — 칸 색 = 판정(초록 Good · 주황 Normal · 빨강 Bad), 숫자 = 실제 RGB 시뮬레이션에서 경로가 0.3 m 넘게 틀린 비율 / 프레임 수', fontsize=10)
    for s_ in ax.spines.values(): s_.set_visible(False)
    fig.tight_layout(); fig.savefig(f'{O}/격자_{which}판정.png', dpi=110); plt.close(fig)

# ---- 케이스 예시 띠 (실제 데이터에서 그 케이스가 처음 나온 곳 앞 6 프레임 ~ 뒤 2 프레임)
def strip(sid, fr):
    g = R[R.sid == sid].set_index('frame'); cells = []
    for f in range(fr - 6, fr + 3):
        if f not in g.index: continue
        r = g.loc[f]; mark = 'outline:3px solid #1565c0;' if f == fr else ''
        cells.append(f'<td style="padding:2px;{mark}"><div style="background:{LC.get(r.l, "#ccc")};color:#fff;font-size:11px;width:38px">{r.l}</div>'
                     f'<div style="background:{LC.get(r.r, "#ccc")};color:#fff;font-size:11px">{r.r}</div>'
                     f'<div style="background:{COL[int(r.old)]};font-size:10px;color:#fff">기존</div><div style="background:{COL[int(r.new)]};font-size:10px;color:#fff">새</div>'
                     f'<div style="font-size:9px;color:#666">{"-" if not np.isfinite(r.e5) else ("%.2f" % r.e5 if r.e5 < 9 else "경로X")}</div></td>')
    return '<table style="border:none"><tr>' + ''.join(cells) + '</tr></table>'

P = ['<!DOCTYPE html><html lang="ko"><head><meta charset="utf-8"><title>차선 신뢰도 프레임 케이스</title><style>',
     'body{font-family:"Noto Sans CJK KR",sans-serif;margin:24px;color:#222;max-width:1300px}table{border-collapse:collapse;font-size:13px}td,th{border:1px solid #ddd;padding:4px 6px;text-align:center}',
     'th{background:#f4f4f4}.Good{background:#e6f4ea}.Normal{background:#fff4d6}.Bad{background:#fde4e4}h2{margin-top:34px;border-bottom:2px solid #ddd}</style></head><body>',
     '<h1>차선 신뢰도 Good · Normal · Bad — 프레임 단위 케이스 56개</h1>',
     '<p>조건은 <b>후처리 L1·R1 상태</b>(H 실측 · L T7 예측 · V_H/V_L 가상 · X 없음), <b>가상 차선 점수</b>, <b>경로 상태</b>, 그 상태가 <b>몇 번째 프레임째인지</b>, <b>직전 판정</b>만 씁니다. 1 프레임 = 0.2 s (5 fps).</p>',
     f'<p>검증 데이터: 실제 RGB 시나리오 162개를 실차와 같은 후보·상태기·후처리에 넣은 결과 {S["평가프레임"]} 프레임 (같은 구간 원본 경로와 5 m 앞에서 비교) + 칩 실차 기록 {len(C)} 프레임.</p>',
     f'<p><b>Request 2(Good·Normal)인데 경로가 0.3 m 넘게 틀린 프레임: 기존 {S["위험_기존"]} → 새 {S["위험_새"]}</b> · '
     f'Good 으로 판정한 프레임 중 틀린 비율: 기존 {S["good_틀림_기존"]:.1f}% → 새 {S["good_틀림_새"]:.1f}% · 새 Normal 중 {S["normal_틀림_새"]:.1f}% · 새 Bad 중 {S["bad_틀림_새"]:.1f}% · '
     f'경로가 맞았는데 Request 0 으로 끈 프레임: 기존 {S["놓친좋은_기존"]} → 새 {S["놓친좋은_새"]}</p>',
     f'<p>칩 실차 기록(표준 데이터) 판정 분포: 기존 {S["칩_기존"]} → 새 {S["칩_새"]}</p>',
     '<h2>한눈에 보기: 조합 × 이어진 프레임 수</h2><p>왼쪽 = 새 판정, 오른쪽 = 기존 판정. 칸 숫자 = 그 칸에 해당한 실제 프레임에서 경로가 0.3 m 넘게 틀린 비율과 프레임 수 (흐린 칸 = 데이터 없음).</p>',
     '<img src="격자_새판정.png" width="1250"><br><img src="격자_기존판정.png" width="1250">',
     '<h2>케이스 56개</h2><p>예시 띠: 실제 데이터에서 그 케이스가 처음 나온 프레임(파란 테두리)과 앞뒤. 위 2줄 = 왼쪽·오른쪽 차선, 다음 = 기존·새 판정, 맨 아래 = 경로 오차(m).</p>',
     '<table><tr><th>ID</th><th>직전 판정</th><th>조건 (프레임 단위)</th><th>판정</th><th>실제 RGB 프레임</th><th>0.3 m 넘게 틀림</th><th>경로 없음</th><th>기존이 Good/Normal/Bad 로 본 비율</th><th>칩 실차 프레임</th><th>예시 (실제 데이터)</th></tr>']
for _, r in T.iterrows():
    f_ = lambda v: '-' if not np.isfinite(v) else f'{v:.0f}%'
    ex = strip(*[r.예.split(':')[0], int(r.예.split(':')[1])]) if r.예 else '데이터에 없음'
    P.append(f'<tr class="{r.판정}"><td>{r.ID}</td><td>{r.직전}</td><td style="text-align:left">{html.escape(r.조건)}</td><td><b>{r.판정}</b></td><td>{r.RGB프레임}</td><td>{f_(r.틀림_03m)}</td><td>{f_(r.경로없음)}</td>'
             f'<td>{f_(r.기존_Good)} / {f_(r.기존_Normal)} / {f_(r.기존_Bad)}</td><td>{r.칩프레임}</td><td>{ex}</td></tr>')
P.append('</table></body></html>')
open(f'{O}/index.html', 'w').write('\n'.join(P)); print(f'{O}/index.html')
print(T[['ID', '판정', '조건', 'RGB프레임', '틀림_03m', '경로없음', '기존_Good', '칩프레임']].to_string(index=False))
