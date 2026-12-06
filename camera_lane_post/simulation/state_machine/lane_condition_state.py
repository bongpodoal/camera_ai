#!/usr/bin/env python3
"""차선 조건별로 상태기 결과 보기 (환경·시나리오 구분 없이 프레임 11,340장 전부를 차선 조건으로 묶음, v1 점수).
프레임마다: 그 프레임 신뢰도를 정한 차선 조건(가장 낮은 점수) · 좌우 차선 종류(H/L/V/X) · 점수 → 상태기 상태(Good/Normal/Bad)
                · 실제 경로가 5 m 앞에서 0.3 m 넘게 틀렸는지
결과: 결과/20261203_2008_상태기적용_주행시뮬/차선조건별_상태/
  1_차선조건별_상태.png / .csv   : 조건 → 점수 → 그 조건일 때 상태 비율 → 실제 틀린 비율 → 그 조건에서 일어난 전환
  2_좌우차선종류별_상태.png / .csv : H/H · L/L · H/V_H … 별 같은 내용
  3_점수구간별_상태.png / .csv     : 점수 구간별"""
import os, sys, re, numpy as np, pandas as pd, matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
from matplotlib.patches import Patch
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); sys.path.insert(0, HERE)
import lane_state_machine as SM
from frame_units import to_frames
FP = '/usr/share/fonts/opentype/noto/NotoSansCJK-Medium.ttc'; fm.fontManager.addfont(FP); plt.rcParams['font.family'] = fm.FontProperties(fname=FP).get_name()
OUT = os.path.join(ROOT, '결과/20261203_2008_상태기적용_주행시뮬/차선조건별_상태'); os.makedirs(OUT, exist_ok=True)
COL = {'Good': '#2e9e44', 'Normal': '#f0b429', 'Bad': '#d64545'}; INK = '#222222'; MUTED = '#6b6b6b'; GRID = '#e6e6e6'
NAME = {1: 'Good', 2: 'Normal', 3: 'Bad'}

d = pd.read_pickle(os.path.join(ROOT, 'scen/confidence.pkl')).reset_index(drop=True)
T = pd.read_pickle(os.path.join(ROOT, 'scen/cond_score.pkl')).drop_duplicates('조건').set_index('조건')          # 쉬운 말 조건 = 프레임 수 범위까지 들어 있어 하나로 정해짐
st = np.zeros(len(d), int); tr = [''] * len(d)
for sid, g in d.groupby('sid', sort=False):
    m = SM.LaneStateMachine()
    for i in g.sort_values('frame').index:
        o = m.step(float(d.신뢰도[i]), bool(d.valid[i] == 1), True); st[i] = o['state']; tr[i] = o['transition'][:2]
d['상태'] = [NAME[s] for s in st]; d['전환'] = tr
d['분류'] = d.신뢰도_정한조건_쉬운말.map(T.분류).fillna('기타')
d['틀림'] = d.bad.astype(bool)


def summarize(key, extra=None):
    g = d.groupby(key, sort=False)
    S = pd.DataFrame(dict(프레임=g.size(), 점수=g.신뢰도.median().round(0)))
    for s in ('Good', 'Normal', 'Bad'): S[f'{s}_%'] = (g.상태.apply(lambda x: (x == s).mean() * 100)).round(1)
    ok = d[d.ref_ok]; S['실제_틀린_%'] = ok.groupby(key).틀림.mean().mul(100).round(1).reindex(S.index)
    S['카메라인데_틀림_장'] = d[(d.상태 != 'Bad') & d.틀림 & d.ref_ok].groupby(key).size().reindex(S.index).fillna(0).astype(int)
    for t in ('T1', 'T2', 'T3', 'T4', 'T5'): S[t] = d[d.전환 == t].groupby(key).size().reindex(S.index).fillna(0).astype(int)
    if extra is not None: S = extra(S)
    return S


def short(s, n=70):
    s = re.sub(r'\s*\(최대 [0-9.]+ s\)', '', s); s = to_frames(s); return s if len(s) <= n else s[:n - 1] + '…'


def draw(S, labels, title, fname, sub, cats=None, h=0.34):
    n = len(S); H = 1.9 + h * n
    fig = plt.figure(figsize=(22, H)); ax = fig.add_axes([0.40, 0.55 / H, 0.36, (H - 1.55) / H])
    y = np.arange(n)[::-1]; left = np.zeros(n)
    for s in ('Good', 'Normal', 'Bad'):
        v = S[f'{s}_%'].values; ax.barh(y, v, left=left, color=COL[s], height=0.72, edgecolor='white', lw=1.5, label=s)
        for yi, l, vv in zip(y, left, v):
            if vv >= 12: ax.text(l + vv / 2, yi, f'{vv:.0f}%', ha='center', va='center', fontsize=8, color='white' if s != 'Normal' else INK)
        left += v
    ax.set_xlim(0, 100); ax.set_ylim(-0.6, n - 0.4); ax.set_yticks(y); ax.set_yticklabels(labels, fontsize=8.8)
    ax.set_xticks([0, 25, 50, 75, 100]); ax.set_xticklabels(['0', '25', '50', '75', '100 %'], fontsize=8.5)
    ax.tick_params(length=0); [sp.set_visible(False) for sp in ax.spines.values()]
    X0 = 101.5                                                                       # 오른쪽 숫자 칸
    heads = [('프레임', 9), ('점수', 7), ('실제 틀림', 9), ('카메라인데\n틀림', 10), ('일어난 전환', 22)]
    xs = [X0]; [xs.append(xs[-1] + w) for _, w in heads[:-1]]
    for (hname, _), x in zip(heads, xs): ax.text(x, n - 0.1, hname, fontsize=8.8, color=MUTED, va='bottom', clip_on=False)
    ax.text(-1, n - 0.1, '그 조건일 때 상태 비율 (Good · Normal · Bad)', fontsize=8.8, color=MUTED, va='bottom', ha='left', clip_on=False, transform=ax.transData) if False else None
    for yi, (_, r) in zip(y, S.iterrows()):
        e = r['실제_틀린_%']; tt = ' '.join(f'{t}×{int(r[t])}' for t in ('T1', 'T2', 'T3', 'T4', 'T5') if r[t] > 0) or '-'
        vals = [f'{int(r.프레임):,}', f'{r.점수:.0f}', '-' if pd.isna(e) else f'{e:.1f}%', f'{int(r.카메라인데_틀림_장)}', tt]
        for v, x, i in zip(vals, xs, range(5)):
            c = '#b02a2a' if (i == 2 and not pd.isna(e) and e >= 10) or (i == 3 and r.카메라인데_틀림_장 > 0) else INK
            ax.text(x, yi, v, fontsize=8.6, va='center', color=c, clip_on=False)
    if cats is not None:                                                             # 분류 구분선·이름
        prev = None
        for yi, c in zip(y, cats):
            if c != prev:
                if prev is not None: ax.axhline(yi + 0.5, color=MUTED, lw=0.6, xmin=-0.95, xmax=2.05, clip_on=False)
                ax.text(-0.985, yi + 0.42, c, transform=ax.get_yaxis_transform(), fontsize=9.2, color='#2b5fa8', va='top', ha='left', clip_on=False)
                prev = c
    fig.text(0.012, 1 - 0.3 / H, title, fontsize=15, color=INK, va='top')
    fig.text(0.012, 1 - 0.72 / H, sub, fontsize=9.3, color=MUTED, va='top')
    fig.legend(handles=[Patch(color=COL[k], label=k) for k in ('Good', 'Normal', 'Bad')], loc='upper right', bbox_to_anchor=(0.99, 1 - 0.2 / H), ncol=3, frameon=False, fontsize=11)
    fig.savefig(os.path.join(OUT, fname), dpi=115, bbox_inches='tight'); plt.close(fig)


SUB = ('상태 = 상태기(T1 60점 미만 2프레임 연속 → Bad · T2 85점 미만 → Normal · T3 80점 이상 5연속 → Normal · T4 95점 이상 3연속 → Good · T5 95점 이상 5연속 → Good)가 그 프레임에서 낸 결과.\n'
       '실제 틀림 = 그 조건일 때 경로가 5 m 앞에서 0.3 m 넘게 틀린 비율 · 카메라인데 틀림 = Good·Normal(카메라로 달림)인데 실제로 틀린 프레임 수 (빨간 글자 = 위험) · '
       '일어난 전환 = 그 조건이 점수를 정한 프레임에서 상태가 바뀐 횟수')

# 1. 점수를 정한 차선 조건별
S1 = summarize('신뢰도_정한조건_쉬운말')
S1['분류'] = [T.분류.get(k, '기타') for k in S1.index]; S1['조건_쉬운말'] = [to_frames(k) for k in S1.index]; S1['코드속_조건'] = [T.코드이름.get(k, '') for k in S1.index]
S1['조건판정'] = [T.판정.get(k, '') for k in S1.index]
S1 = S1.sort_values(['분류', '점수'], ascending=[True, False])
S1.reset_index(drop=True).to_csv(os.path.join(OUT, '1_차선조건별_상태.csv'), index=False, encoding='utf-8-sig')
P = S1[S1.프레임 >= 8]
draw(P, [short(s) for s in P.조건_쉬운말], f'차선 조건별 상태기 결과 — 프레임 11,340장을 "그 프레임 점수를 정한 차선 조건"으로 묶음 (8장 이상인 {len(P)}개 조건, 전체 {len(S1)}개는 CSV)',
     '1_차선조건별_상태.png', SUB, cats=list(P.분류))

# 2. 좌우 차선 종류 조합별
S2 = summarize('pair').sort_values('프레임', ascending=False); S2.to_csv(os.path.join(OUT, '2_좌우차선종류별_상태.csv'), encoding='utf-8-sig')
PN = {'H': '카메라로 봄', 'L': '예측', 'V_H': '가상(실측 기준)', 'V_L': '가상(예측 기준)', 'X': '없음'}
lab2 = []
for k in S2.index:
    a, b = (k.split('/') + [''])[:2] if '/' in str(k) else (k, '')
    lab2.append(f'{k}   왼쪽 {PN.get(a, a)} · 오른쪽 {PN.get(b, b)}' if b else str(k))
draw(S2, lab2, '좌우 차선 종류별 상태기 결과 (왼쪽/오른쪽 · H 카메라로 봄 · L 앞 프레임으로 예측 · V 가상 · X 없음)', '2_좌우차선종류별_상태.png', SUB, h=0.42)

# 3. 점수 구간별
d['점수구간'] = pd.cut(d.신뢰도, [-1, 9, 29, 49, 59, 69, 79, 84, 89, 94, 100], labels=['0~9', '10~29', '30~49', '50~59', '60~69', '70~79', '80~84', '85~89', '90~94', '95~100'])
S3 = summarize('점수구간').sort_index(ascending=False); S3.index = S3.index.astype(str); S3.to_csv(os.path.join(OUT, '3_점수구간별_상태.csv'), encoding='utf-8-sig')
draw(S3, [f'점수 {k}' for k in S3.index], '점수 구간별 상태기 결과', '3_점수구간별_상태.png', SUB, h=0.48)

print(S2[['프레임', '점수', 'Good_%', 'Normal_%', 'Bad_%', '실제_틀린_%', '카메라인데_틀림_장']].to_string())
print(S3[['프레임', 'Good_%', 'Normal_%', 'Bad_%', '실제_틀린_%', '카메라인데_틀림_장']].to_string())
print(len(S1), len(P), int(S1.카메라인데_틀림_장.sum()))
print(S1[S1.카메라인데_틀림_장 > 0][['조건_쉬운말', '프레임', '점수', 'Bad_%', '실제_틀린_%', '카메라인데_틀림_장']].to_string())
