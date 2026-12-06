#!/usr/bin/env python3
"""차선 신뢰도 Good·Normal·Bad 케이스 (프레임 단위, 차선 신호만).
입력 = 후처리 L1·R1 상태(H 실측 · L T7 예측 · V_H/V_L 가상 · X 없음) · 가상 차선 점수 · 경로 상태 · 그 조합이 몇 번째 프레임인지 · 직전 판정.
5 fps → 1 프레임 = 0.2 s.  결과: 결과/20261202_2348_케이스_페이지/프레임케이스/ (index.html · 케이스표.csv · 격자 그림)"""
import os, numpy as np, pandas as pd, warnings; warnings.filterwarnings('ignore')
NM = {0: 'X', 1: 'H', 2: 'L', 3: 'V_H', 4: 'V_L'}
SN = {1: 'Good', 2: 'Normal', 3: 'Bad'}
NORMAL_MAX = 25            # Normal 이 25 프레임(5 s) 넘게 이어지면 Bad
UP_N2G = 3; UP_B = 5       # Normal→Good: H/H 3 프레임째 · Bad→카메라: 5 프레임째


def side_case(l, r, sc):
    """좌우 상태 → (조합 이름, 어느 쪽, 점수 구간)"""
    pair = f'{l}/{r}'
    if l == 'H' and r == 'H': return 'H/H', '', ''
    if l == r: return pair, '', ''                                     # L/L · V_L/V_L · X/X
    one = {('H', 'L'): 'L', ('H', 'V_H'): 'V_H', ('H', 'V_L'): 'V_L', ('H', 'X'): 'X', ('L', 'V_L'): 'V_L', ('L', 'X'): 'X', ('V_L', 'X'): 'X',
           ('V_H', 'X'): 'X', ('V_H', 'L'): 'L', ('V_H', 'V_L'): 'V_L'}
    for (a, b), bad in one.items():
        if (l, r) == (a, b): return f'{a}+{b}', '오른쪽', band(b, sc)
        if (l, r) == (b, a): return f'{a}+{b}', '왼쪽', band(b, sc)
    return pair, '', ''


def band(s, sc):
    if s != 'V_H': return ''
    return '점수10' if sc >= 9.5 else ('점수6~9' if sc >= 6 else '점수6미만')


# (조합, 점수, 프레임 a~b (b=None 이면 이상), 판정) — 직전 Good/Normal 공통. '좌우' 가 있는 조합은 왼쪽·오른쪽 따로 케이스
RULE = [
    ('H/H', '', 1, None, 1),
    ('H+L', '', 1, 2, 1), ('H+L', '', 3, 5, 2), ('H+L', '', 6, None, 3),
    ('H+V_H', '점수10', 1, 1, 1), ('H+V_H', '점수10', 2, 10, 2), ('H+V_H', '점수10', 11, None, 3),
    ('H+V_H', '점수6~9', 1, 5, 2), ('H+V_H', '점수6~9', 6, None, 3),
    ('H+V_H', '점수6미만', 1, 1, 2), ('H+V_H', '점수6미만', 2, None, 3),
    ('H+V_L', '', 1, 2, 2), ('H+V_L', '', 3, None, 3),
    ('H+X', '', 1, 2, 2), ('H+X', '', 3, None, 3),
    ('L/L', '', 1, 2, 2), ('L/L', '', 3, None, 3),
    ('L+V_L', '', 1, 1, 2), ('L+V_L', '', 2, None, 3),
    ('L+X', '', 1, 1, 2), ('L+X', '', 2, None, 3),
    ('V_L/V_L', '', 1, 1, 2), ('V_L/V_L', '', 2, None, 3),
    ('V_L+X', '', 1, None, 3), ('X/X', '', 1, None, 3),
]
SIDED = {'H+L', 'H+V_H', 'H+V_L', 'H+X', 'L+V_L', 'L+X', 'V_L+X'}
TXT = {'H': '실측(H)', 'L': 'T7 예측(L)', 'V_H': '가상(V_H)', 'V_L': '가상(V_L)', 'X': '없음(X)'}


def describe(g, side, sc, a, b):
    fr = f'{a}번째 프레임' if a == b else (f'{a}~{b}번째 프레임' if b else f'{a}번째 프레임 이상')
    if g == 'H/H': return f'왼쪽·오른쪽 모두 실측(H) · {fr}'
    if '/' in g:
        s = g.split('/')[0]; return f'왼쪽·오른쪽 모두 {TXT[s]} · {fr}'
    good, bad = g.split('+'); other = '왼쪽' if side == '오른쪽' else '오른쪽'
    return f'{other} {TXT[good]} · {side} {TXT[bad]}{" " + sc.replace("점수", "점수 ") if sc else ""} · {fr}'


def build_cases():
    C = []
    for g, sc, a, b, st in RULE:
        for side in (['왼쪽', '오른쪽'] if g in SIDED else ['']):
            C.append(dict(직전='Good/Normal', 조합=g, 쪽=side, 점수=sc, 시작=a, 끝=b, 판정=st, 조건=describe(g, side, sc, a, b)))
    C += [dict(직전='Good/Normal', 조합='경로유지', 쪽='', 점수='', 시작=1, 끝=5, 판정=2, 조건='경로 상태 = 유지(hold) · 1~5번째 프레임'),
          dict(직전='Good/Normal', 조합='경로유지', 쪽='', 점수='', 시작=6, 끝=None, 판정=3, 조건='경로 상태 = 유지(hold) · 6번째 프레임 이상'),
          dict(직전='any', 조합='경로없음', 쪽='', 점수='', 시작=1, 끝=None, 판정=3, 조건='경로 상태 = 없음(0) · 1번째 프레임부터'),
          dict(직전='any', 조합='직진보정', 쪽='', 점수='', 시작=1, 끝=None, 판정=3, 조건='경로 상태 = 직진 보정(3) · 1번째 프레임부터'),
          dict(직전='any', 조합='무효', 쪽='', 점수='', 시작=1, 끝=None, 판정=3, 조건='후처리 valid = 0 (상태기 출력 없음) · 1번째 프레임부터'),
          dict(직전='Normal', 조합='H/H', 쪽='', 점수='', 시작=1, 끝=2, 판정=2, 조건='(Normal 에서 회복) 왼쪽·오른쪽 모두 실측(H) · 1~2번째 프레임 → 아직 Normal'),
          dict(직전='Normal', 조합='H/H', 쪽='', 점수='', 시작=3, 끝=None, 판정=1, 조건='(Normal 에서 회복) 왼쪽·오른쪽 모두 실측(H) · 3번째 프레임 → Good'),
          dict(직전='Normal', 조합='Normal누적', 쪽='', 점수='', 시작=26, 끝=None, 판정=3, 조건='Normal 이 26번째 프레임(5 s 넘음)까지 이어짐 → Bad'),
          dict(직전='Bad', 조합='H/H', 쪽='', 점수='', 시작=1, 끝=4, 판정=3, 조건='(Bad·GPS 주행 중) 왼쪽·오른쪽 모두 실측(H) · 1~4번째 프레임 → 아직 Bad'),
          dict(직전='Bad', 조합='H/H', 쪽='', 점수='', 시작=5, 끝=None, 판정=1, 조건='(Bad·GPS 주행 중) 왼쪽·오른쪽 모두 실측(H) · 5번째 프레임 → Good (카메라 복귀)'),
          dict(직전='Bad', 조합='H+V_H', 쪽='', 점수='점수10', 시작=5, 끝=None, 판정=2, 조건='(Bad 에서) 한쪽 실측 · 한쪽 가상(V_H) 점수 10 · 5번째 프레임 → Normal (카메라 복귀)'),
          dict(직전='Bad', 조합='그밖', 쪽='', 점수='', 시작=1, 끝=None, 판정=3, 조건='(Bad 에서) 그 밖 조합 → Bad 유지 (GPS 주행 계속)')]
    for i, c in enumerate(C): c['ID'] = f'C{i + 1:02d}'
    return pd.DataFrame(C)


CASES = build_cases()


class FrameRule:
    """프레임마다 판정 + 걸린 케이스 ID"""
    def __init__(s): s.reset()

    def reset(s): s.state = 1; s.key = None; s.n = 0; s.up = 0; s.nN = 0; s.hold = 0

    def step(s, valid, l, r, sc, ps):
        if not valid: return s._set(3, '무효', '', '', 1)
        g, side, b = side_case(l, r, sc); key = (g, side, b)
        s.n = s.n + 1 if key == s.key else 1; s.key = key
        s.hold = s.hold + 1 if ps == 2 else 0
        want = 3; rg, rs, rb = g, side, b; n_used = s.n
        for gg, sc_, a, bb, st in RULE:
            if gg == g and sc_ == b and s.n >= a and (bb is None or s.n <= bb): want = st; break
        if want < 3 and ps in (0, 3):                                            # 차선 조합은 괜찮은데 경로가 없음/직진 보정
            want = 3; rg, rs, rb = ('경로없음' if ps == 0 else '직진보정'), '', ''
        if s.hold:
            hw = 2 if s.hold <= 5 else 3
            if hw > want: want = hw; rg, rs, rb = '경로유지', '', ''; n_used = s.hold
        prev = s.state
        if prev == 3:                                                            # Bad 에서 올라가기: 5 프레임 연속
            ok = want < 3; s.up = s.up + 1 if ok else 0
            if s.up >= UP_B: s.up = 0; s.nN = 0; return s._set(want, g if g in ('H/H', 'H+V_H') else '그밖', '', b, s.up or UP_B, prev='Bad')
            return s._set(3, g if (g == 'H/H' and ok) else ('그밖' if not (rg in ('경로없음', '직진보정', '무효')) else rg), '', '', s.up if ok else s.n, prev='Bad', raw=(rg, rs, rb, want))
        if want == 1 and prev == 2:                                              # Normal 에서 Good: H/H 3 프레임째
            s.up += 1
            if s.up < UP_N2G: return s._set(2, 'H/H', '', '', s.up, prev='Normal')
            s.up = 0; s.nN = 0; return s._set(1, 'H/H', '', '', UP_N2G, prev='Normal')
        s.up = 0
        if want == 2:
            s.nN += 1
            if s.nN > NORMAL_MAX: return s._set(3, 'Normal누적', '', '', s.nN, prev='Normal')
        elif want == 1: s.nN = 0
        return s._set(want, rg, rs, rb, n_used)

    def _set(s, st, g, side, b, n, prev=None, raw=None):
        s.state = st
        return dict(state=st, g=g, side=side, band=b, n=n, prev=prev or 'Good/Normal')


def match_case(o):
    """프레임 판정 결과 → 케이스 ID"""
    d = CASES
    m = d[(d.조합 == o['g']) & (d.쪽 == o['side']) & (d.점수 == o['band'])]
    pv = o['prev']
    if pv in ('Normal', 'Bad'):
        mm = m[m.직전 == pv]
        if len(mm): m = mm
    else: m = m[m.직전 != 'Bad']
    m = m[(m.시작 <= o['n']) & (m.끝.isna() | (m.끝 >= o['n']))] if len(m) > 1 else m
    if pv == 'Good/Normal': m = m[m.직전 != 'Normal'] if (m.직전 != 'Normal').any() else m
    return m.ID.iloc[0] if len(m) else '?'


def old_state(l, r, xx):
    if l in ('H', 'L') and r in ('H', 'L'): return 1
    if l == 'X' and r == 'X' and xx >= 3: return 3
    return 2


def apply(df, by):
    """df (프레임 순서, by 마다 따로) → 새 판정·케이스 ID·기존 판정"""
    out = []
    for _, g in df.groupby(by, sort=False):
        fr = FrameRule(); xx = 0
        for r in g.itertuples():
            v = r.valid == 1; l = NM.get(int(r.status_l), 'X') if v else 'X'; rr = NM.get(int(r.status_r), 'X') if v else 'X'
            sc = min(r.score_l, r.score_r) if v else 0
            o = fr.step(v, l, rr, sc, int(r.path_state) if v and np.isfinite(r.path_state) else 0)
            xx = xx + 1 if (l == 'X' and rr == 'X') else 0
            out.append((r.Index, o['state'], match_case(o), old_state(l, rr, xx) if v else 3))
    o = pd.DataFrame(out, columns=['i', 'new', 'case', 'old']).set_index('i')
    return df.join(o)
