#!/usr/bin/env python3
"""차선 신뢰도 세부 조건표 (Good·Normal·Bad 각 50개 이상) → 결과/20261203_0022_세부조건/차선신뢰도_세부조건.csv
조건 = 지금 후처리·T7·후보 출력 신호 하나 + 범위 + 이어진 프레임 수 (+ 직전 판정).
문턱은 실제 RGB 시뮬레이션의 H/H 프레임 분포(90·99 % 분위)를 기준으로 잡고, 각 조건의 근거(해당 프레임 수, 경로가 0.3 m 넘게 틀린 비율)를 같이 적음.
판정 합치기: 프레임마다 걸린 조건 중 가장 나쁜 판정 (Good 은 Good 조건이 모두 맞을 때만)."""
import numpy as np, pandas as pd, warnings; warnings.filterwarnings('ignore')
import frame_cases as FC
SIDE = {'L': '왼쪽(L1)', 'R': '오른쪽(R1)'}
C = []   # (판정, 분류, 신호, 쪽, 조건식 문장, 마스크 함수, 프레임 a, b, 직전, 설명)


def add(st, cat, sig, side, expr, fn, a=1, b=None, prev='Good/Normal', note='', col=None, lo=None, hi=None, v=None):
    C.append(dict(판정=st, 분류=cat, 신호=sig, 쪽=side, 조건=expr, fn=fn, a=a, b=b, 직전=prev, 설명=note, col=col, lo=lo, hi=hi, v=v))


def sided(st, cat, sig, col, lo, hi, a=1, b=None, note='', need_h=True):
    for s in 'LR':
        c = col + s
        rng = (f'{lo} 이상 ' if lo is not None else '') + (f'{hi} 미만' if hi is not None else '')
        def fn(d, c=c, lo=lo, hi=hi, s=s):
            m = d[c].notna()
            if lo is not None: m &= d[c] >= lo
            if hi is not None: m &= d[c] < hi
            if need_h: m &= d[s.lower()] == 'H'
            return m
        add(st, cat, sig, SIDE[s], f'{SIDE[s]} {sig} {rng.strip()}', fn, a, b, note=note, col=col, lo=lo, hi=hi)


def both(st, cat, sig, col, lo, hi, a=1, b=None, note='', extra=None):
    rng = (f'{lo} 이상 ' if lo is not None else '') + (f'{hi} 미만' if hi is not None else '')
    def fn(d, col=col, lo=lo, hi=hi):
        m = d[col].notna()
        if lo is not None: m &= d[col] >= lo
        if hi is not None: m &= d[col] < hi
        if extra is not None: m &= extra(d)
        return m
    add(st, cat, sig, '양쪽', f'{sig} {rng.strip()}', fn, a, b, note=note, col=col, lo=lo, hi=hi)

HH = lambda d: (d.l == 'H') & (d.r == 'H')
# ---------------- A. 좌우 상태 · 이어진 프레임 (frame_cases 56개)
for _, c in FC.CASES.iterrows():
    def fn(d, c=c):
        o = d.case == c.ID; return o
    C.append(dict(판정=FC.SN[c.판정], 분류='A. 좌우 상태·지속', 신호='L1·R1 상태', 쪽=c.쪽 or '양쪽', 조건=c.조건, fn=fn, a=1, b=None, 직전=c.직전, 설명='frame_cases.py 규칙 (프레임 수는 조건 문장 안)', _case=True))

# ---------------- B. 실측 차선 NN conf (후보 점 평균확률 × 길이계수)   H/H 분위 5 % 0.18~0.26 · 50 % 0.30
sided('Good', 'B. NN conf', 'NN conf', 'conf', 0.25, None, note='H/H 90 % 가 이 범위')
sided('Good', 'B. NN conf', 'NN conf (1프레임 내려감 허용)', 'conf', 0.15, 0.25, 1, 1, note='1장 떨어짐은 Good 유지')
sided('Normal', 'B. NN conf', 'NN conf', 'conf', 0.15, 0.25, 2, 10)
sided('Bad', 'B. NN conf', 'NN conf', 'conf', 0.15, 0.25, 11, None, note='낮은 conf 가 2 s 넘게')
sided('Normal', 'B. NN conf', 'NN conf', 'conf', 0.10, 0.15, 1, 10, note='데이터로 조정: 4프레임 넘어도 틀림 0 % (100장) → 3→10프레임')
sided('Bad', 'B. NN conf', 'NN conf', 'conf', 0.10, 0.15, 11, None)
sided('Bad', 'B. NN conf', 'NN conf', 'conf', 0.0, 0.10, 2, None, note='거의 안 보이는데 H 로 잡힘')
# ---------------- C. 보이는 길이 (후보 X 범위 max−min, m)   H/H 5 % 2.6~3.3 · 50 % 3.8~4.0
sided('Good', 'C. 보이는 길이', '보이는 길이(m)', 'len', 3.0, None)
sided('Good', 'C. 보이는 길이', '보이는 길이(m) (1프레임 짧아짐 허용)', 'len', 2.0, 3.0, 1, 1)
sided('Normal', 'C. 보이는 길이', '보이는 길이(m)', 'len', 2.0, 3.0, 2, 10)
sided('Bad', 'C. 보이는 길이', '보이는 길이(m)', 'len', 2.0, 3.0, 11, None)
sided('Normal', 'C. 보이는 길이', '보이는 길이(m)', 'len', 1.0, 2.0, 1, 10, note='데이터로 조정: 4프레임 넘어도 틀림 0 % (104장) → 3→10프레임')
sided('Bad', 'C. 보이는 길이', '보이는 길이(m)', 'len', 1.0, 2.0, 11, None)
sided('Bad', 'C. 보이는 길이', '보이는 길이(m)', 'len', 0.0, 1.0, 1, None, note='1 m 도 안 되는 선을 H 로 씀')
# ---------------- D. 가까운 시작점 (후보 X 최소, m)   H/H 50 % 3.0~3.2 · 99 % 4.2~5.5
sided('Good', 'D. 시작 거리', '차선 시작 X(m)', 'near', 0.0, 4.0)
sided('Normal', 'D. 시작 거리', '차선 시작 X(m)', 'near', 4.0, 5.0, 1, 10, note='가까운 쪽이 안 보여 외삽')
sided('Bad', 'D. 시작 거리', '차선 시작 X(m)', 'near', 4.0, 5.0, 11, None)
sided('Normal', 'D. 시작 거리', '차선 시작 X(m)', 'near', 5.0, None, 1, 10, note='데이터로 조정: 3프레임 넘어도 틀림 0 % (141장)')
sided('Bad', 'D. 시작 거리', '차선 시작 X(m)', 'near', 5.0, None, 11, None)
# ---------------- E. 차선 튐 (5 m 지점, 직전 프레임과 차이, m)   H/H 95 % 0.055 · 99 % 0.085
sided('Good', 'E. 프레임 간 튐', '5 m 지점 튐(m)', 'jump', 0.0, 0.06)
sided('Good', 'E. 프레임 간 튐', '5 m 지점 튐(m) (1프레임 허용)', 'jump', 0.06, 0.10, 1, 1)
sided('Normal', 'E. 프레임 간 튐', '5 m 지점 튐(m)', 'jump', 0.06, 0.15, 2, 3)
sided('Bad', 'E. 프레임 간 튐', '5 m 지점 튐(m)', 'jump', 0.06, 0.15, 4, None, note='계속 흔들림')
sided('Normal', 'E. 프레임 간 튐', '5 m 지점 튐(m)', 'jump', 0.15, 0.30, 1, 1)
sided('Bad', 'E. 프레임 간 튐', '5 m 지점 튐(m)', 'jump', 0.15, 0.30, 2, None)
sided('Bad', 'E. 프레임 간 튐', '5 m 지점 튐(m)', 'jump', 0.30, None, 1, None, note='한 장에 0.3 m 넘게 = 다른 선으로 바뀜')
# ---------------- F. T7 출처 (srcL/srcR: 1 측정 · 2 예측 · 3 가상 · 4 유지)
for s, col in (('L', 'srcL'), ('R', 'srcR')):
    for st, v, a, b, nt in (('Good', 1, 1, None, '측정'), ('Normal', 2, 1, 2, '예측'), ('Bad', 2, 3, None, '예측'), ('Normal', 3, 1, 10, '가상'), ('Bad', 3, 11, None, '가상'),
                            ('Normal', 4, 1, 5, '유지'), ('Bad', 4, 6, None, '유지'), ('Bad', 0, 1, None, '없음')):
        add(st, 'F. T7 출처', f'T7 {SIDE[s]} 출처', SIDE[s], f'T7 {SIDE[s]} 출처 = {v} ({nt})', lambda d, col=col, v=v: d[col] == v, a, b, col='src', v=v)
# ---------------- G. 차로 폭 W (T7, m)   H/H 1 % 3.49 · 99 % 4.19
both('Good', 'G. 차로 폭', '차로 폭 W(m)', 'W', 3.4, 4.3)
both('Normal', 'G. 차로 폭', '차로 폭 W(m)', 'W', 3.0, 3.4, 1, 10); both('Bad', 'G. 차로 폭', '차로 폭 W(m)', 'W', 3.0, 3.4, 11, None)
both('Normal', 'G. 차로 폭', '차로 폭 W(m)', 'W', 4.3, 4.8, 1, 10); both('Bad', 'G. 차로 폭', '차로 폭 W(m)', 'W', 4.3, 4.8, 11, None)
both('Bad', 'G. 차로 폭', '차로 폭 W(m)', 'W', None, 3.0, 2, None); both('Bad', 'G. 차로 폭', '차로 폭 W(m)', 'W', 4.8, None, 2, None)
# ---------------- H. 폭 변화 (H/H 폭 − 최근 20장 중앙값, m)   H/H 95 % 0.17 · 99 % 0.23
both('Good', 'H. 폭 변화', '폭 변화(m)', 'dW', 0.0, 0.2)
both('Normal', 'H. 폭 변화', '폭 변화(m)', 'dW', 0.2, 0.4, 1, 5); both('Bad', 'H. 폭 변화', '폭 변화(m)', 'dW', 0.2, 0.4, 6, None)
both('Bad', 'H. 폭 변화', '폭 변화(m)', 'dW', 0.4, None, 2, None)
# ---------------- I. 좌우 평행 (|C1_L − C1_R|, |C2_L − C2_R|)   H/H 99 % 0.094 · C2 차 0
both('Good', 'I. 좌우 평행', '좌우 기울기 차 |ΔC1|', 'dC1', 0.0, 0.08)
both('Normal', 'I. 좌우 평행', '좌우 기울기 차 |ΔC1|', 'dC1', 0.08, 0.15, 1, 15, note='데이터로 조정: 6프레임 넘어도 틀림 0 % (78장) → 5→15프레임'); both('Bad', 'I. 좌우 평행', '좌우 기울기 차 |ΔC1|', 'dC1', 0.08, 0.15, 16, None)
both('Bad', 'I. 좌우 평행', '좌우 기울기 차 |ΔC1|', 'dC1', 0.15, None, 2, None, note='두 선이 모이거나 벌어짐')
both('Good', 'I. 좌우 평행', '좌우 곡률 차 |ΔC2|', 'dC2', 0.0, 0.01)
both('Normal', 'I. 좌우 평행', '좌우 곡률 차 |ΔC2|', 'dC2', 0.01, 0.03, 1, 5); both('Bad', 'I. 좌우 평행', '좌우 곡률 차 |ΔC2|', 'dC2', 0.03, None, 2, None)
# ---------------- J. 경로 (path C0~C2)
both('Good', 'J. 경로 기하', '경로 튐 5 m(m)', 'jump', 0.0, 0.06)
both('Normal', 'J. 경로 기하', '경로 튐 5 m(m)', 'jump', 0.06, 0.15, 1, 3); both('Bad', 'J. 경로 기하', '경로 튐 5 m(m)', 'jump', 0.06, 0.15, 4, None)
both('Bad', 'J. 경로 기하', '경로 튐 5 m(m)', 'jump', 0.15, None, 2, None)
both('Good', 'J. 경로 기하', '경로 횡위치 |C0|(m)', 'aC0', 0.0, 0.5)
both('Normal', 'J. 경로 기하', '경로 횡위치 |C0|(m)', 'aC0', 0.5, 1.0, 1, 2, note='데이터로 조정: 0.5~1.0 m 는 97.6 % 틀림 → 10→2프레임 (주의: 차가 실제로 치우친 경우와 구별 못 함)'); both('Bad', 'J. 경로 기하', '경로 횡위치 |C0|(m)', 'aC0', 0.5, 1.0, 3, None)
both('Bad', 'J. 경로 기하', '경로 횡위치 |C0|(m)', 'aC0', 1.0, None, 2, None)
both('Good', 'J. 경로 기하', '경로 기울기 |C1|', 'aC1', 0.0, 0.15)
both('Normal', 'J. 경로 기하', '경로 기울기 |C1|', 'aC1', 0.15, 0.30, 1, 10); both('Bad', 'J. 경로 기하', '경로 기울기 |C1|', 'aC1', 0.15, 0.30, 11, None)
both('Bad', 'J. 경로 기하', '경로 기울기 |C1|', 'aC1', 0.30, None, 2, None)
both('Good', 'J. 경로 기하', '경로 곡률 |2·C2|(1/m)', 'kap', 0.0, 0.10)
both('Normal', 'J. 경로 기하', '경로 곡률 |2·C2|(1/m)', 'kap', 0.10, 0.25, 1, 1, note='데이터로 조정: 51 % 틀림 → 5→1프레임 (직선 데이터라 곡률 = 오검출)'); both('Bad', 'J. 경로 기하', '경로 곡률 |2·C2|(1/m)', 'kap', 0.10, 0.25, 2, None)
both('Bad', 'J. 경로 기하', '경로 곡률 |2·C2|(1/m)', 'kap', 0.25, None, 1, None, note='차가 못 도는 곡률')
# ---------------- K. 후보 수
for st, lo, hi, a, b, nt in (('Good', 0, 1, 1, None, ''), ('Normal', 1, 2, 1, 10, '데이터로 조정: 1~2프레임도 19.7 % 틀림 → Good 허용 뺌'), ('Bad', 1, 2, 11, None, ''),
                              ('Normal', 2, 3, 1, 1, '데이터로 조정: 41 % 틀림 → 5→1프레임'), ('Bad', 2, 3, 2, None, ''), ('Bad', 3, None, 2, None, '가짜 선 여러 개')):
    both(st, 'K. 후보 수', '차선으로 안 쓰인 후보 수', 'n_extra', lo, hi, a, b, note=nt)
both('Bad', 'K. 후보 수', '후보 전체 수', 'n_cand', 0, 1, 2, None, note='후보 0개')
# ---------------- L. 후처리 경로 플래그
for st, col, v, a, b, nt in (('Good', 'path_valid', 1, 1, None, '유효 규칙 만족'), ('Normal', 'path_valid', 0, 1, 2, ''), ('Bad', 'path_valid', 0, 3, None, ''),
                              ('Good', 'slewed', 0, 1, None, '속도 제한 안 걸림'), ('Normal', 'slewed', 1, 1, 1, '경로 변화가 1 m/s 제한에 걸림'), ('Bad', 'slewed', 1, 2, None, ''),
                              ('Good', 'c0lim', 0, 1, None, '시작점 제한 안 걸림'), ('Normal', 'c0lim', 1, 1, 3, '경로 시작점 제한 걸림'), ('Bad', 'c0lim', 1, 4, None, ''),
                              ('Good', 'center_state', 1, 1, None, '양쪽 차선 다 있음(X 아님) → 중앙선 = (왼쪽+오른쪽)/2'),
                              ('Normal', 'center_state', 2, 1, 5, '왼쪽 차선만 있음(오른쪽 X) → 중앙선 = 왼쪽 − 폭/2'), ('Normal', 'center_state', 3, 1, 5, '오른쪽 차선만 있음(왼쪽 X) → 중앙선 = 오른쪽 + 폭/2'),
                              ('Bad', 'center_state', 2, 6, None, '왼쪽 차선만 있음(오른쪽 X) → 중앙선 = 왼쪽 − 폭/2'), ('Bad', 'center_state', 3, 6, None, '오른쪽 차선만 있음(왼쪽 X) → 중앙선 = 오른쪽 + 폭/2'),
                              ('Bad', 'center_state', 0, 1, None, '양쪽 다 X → 중앙선 없음')):
    add(st, 'L. 후처리 플래그', col, '양쪽', f'{col} = {v}' + (f' ({nt})' if nt else ''), lambda d, col=col, v=v: d[col] == v, a, b, col=col, v=v,
        note='center_state 는 차선 질이 아니라 X(없음)인 쪽만 알려줌 → A 분류의 X 조건과 같은 상황 (중복)' if col == 'center_state' else '')
# center_score = min(좌 점수, 우 점수) 0~10 = 0x320 Byte 26 신뢰도 0~100 %. 값 자체가 신뢰도라 시간 조건 없이 값으로만 (지속 시간은 A 분류가 봄)
for st, lo, hi, nt in (('Good', 9, None, '90~100 %'), ('Normal', 5, 9, '50~80 % (5점 = 대부분 L/L 6프레임째, 그때는 A 분류 L/L 3프레임 이상 Bad 가 먼저 걸림)'), ('Bad', 0, 5, '0~40 %')):
    both(st, 'L. 후처리 플래그', 'center_score (좌우 점수 최소, ×10 = 신뢰도 %)', 'center_score', lo, hi, 1, None, note=nt)
# ---------------- M. 이력
both('Good', 'M. 이력', '마지막 H/H 뒤 경과(s)', 'tHH', 0.0, 0.01, note='지금 H/H')
both('Normal', 'M. 이력', '마지막 H/H 뒤 경과(s)', 'tHH', 0.01, 2.01, note='H/H 잃은 지 10프레임 안')
both('Bad', 'M. 이력', '마지막 H/H 뒤 경과(s)', 'tHH', 2.01, None, note='H/H 잃은 지 10프레임 넘음')

# ---------------- N. Good 유지 허용 (1프레임만 벗어남 — 점선 끊김·순간 깜빡임은 Good 유지)
T1 = '1프레임만 벗어남 → Good 유지'
both('Good', 'N. 1프레임 허용', '차로 폭 W(m)', 'W', 3.0, 3.4, 1, 1, note=T1); both('Good', 'N. 1프레임 허용', '차로 폭 W(m)', 'W', 4.3, 4.6, 1, 1, note=T1)
both('Good', 'N. 1프레임 허용', '폭 변화(m)', 'dW', 0.2, 0.3, 1, 1, note=T1)
both('Good', 'N. 1프레임 허용', '좌우 기울기 차 |ΔC1|', 'dC1', 0.08, 0.12, 1, 1, note=T1)
both('Good', 'N. 1프레임 허용', '경로 튐 5 m(m)', 'jump', 0.06, 0.10, 1, 1, note=T1)
both('Good', 'N. 1프레임 허용', '경로 곡률 |2·C2|(1/m)', 'kap', 0.10, 0.15, 1, 1, note=T1)
for s, col in (('L', 'srcL'), ('R', 'srcR')):
    add('Good', 'N. 1프레임 허용', f'T7 {SIDE[s]} 출처', SIDE[s], f'T7 {SIDE[s]} 출처 = 3 (가상)', lambda d, col=col: d[col] == 3, 1, 1, note=T1, col='src', v=3)
for col, nt in (('c0lim', 1),):
    add('Good', 'N. 1프레임 허용', col, '양쪽', f'{col} = {nt}', lambda d, col=col, v=nt: d[col] == v, 1, 1, note=T1, col=col, v=nt)
sided('Good', 'N. 1프레임 허용', '차선 시작 X(m)', 'near', 4.0, 4.5, 1, 1, note=T1)



def sel_matrix(d):
    """d (frame_cases.apply·signals.add 를 거친 프레임 표, sid·frame 순) → (프레임 × 조건) 참/거짓 행렬 (프레임 수 조건까지 반영)"""
    S = np.zeros((len(d), len(C)), bool); sid = d.sid.values
    for i, c in enumerate(C):
        m = c['fn'](d).fillna(False).values.astype(bool); run = np.zeros(len(d), int)
        for j in range(len(d)):
            run[j] = (run[j - 1] + 1 if (j and m[j] and m[j - 1] and sid[j] == sid[j - 1]) else (1 if m[j] else 0))
        a, b = c['a'], c['b']; sel = m & (run >= a) & ((run <= b) if b else True)
        if c['판정'] == 'Good' and not c.get('_case'): sel &= ((d.l == 'H') & (d.r == 'H')).values
        S[:, i] = sel
    return S


if __name__ == '__main__':
    R = pd.read_pickle('scen/signals.pkl'); R['err'] = R.e5 > 0.3
    # ---------------- 근거 계산: 프레임마다 조건 맞는지 + 이어진 프레임 수
    FCx = FC.apply(R.sort_values(['sid', 'frame']).reset_index(drop=True), 'sid')
    d = FCx; ok_ref = d.ref_ok.values
    rows = []
    for i, c in enumerate(C):
        m = c['fn'](d).fillna(False).values.astype(bool)
        run = np.zeros(len(d), int); sid = d.sid.values
        for j in range(len(d)):
            run[j] = (run[j - 1] + 1 if (j and m[j] and m[j - 1] and sid[j] == sid[j - 1]) else (1 if m[j] else 0))
        a, b = c['a'], c['b']
        sel = m & (run >= a) & ((run <= b) if b else True)
        if c['판정'] == 'Good' and not c.get('_case'): sel &= ((d.l == 'H') & (d.r == 'H')).values      # Good 조건 근거는 H/H 프레임 안에서
        e = d[sel & ok_ref]
        fr = '' if c.get('_case') else (f'{a}' if a == b else (f'{a}~{b}' if b else f'{a} 이상'))
        rows.append({'판정': c['판정'], '분류': c['분류'], '신호': c['신호'], '쪽': c['쪽'], '조건': c['조건'], '이어진 프레임 수': fr, '직전 판정': c['직전'], '설명': c['설명'],
                     '근거: 해당 프레임 수': int(len(e)), '근거: 경로 0.3 m 넘게 틀린 비율 %': round(e.err.mean() * 100, 1) if len(e) else '',
                     '근거: 경로 없음 %': round((~np.isfinite(e.e5)).mean() * 100, 1) if len(e) else '',
                     '실제 데이터에서 나온 좌우 상태 (왼쪽/오른쪽: 프레임 수, 틀림 %)': ' · '.join(f'{p}: {n}장 {e[e.pair == p].err.mean() * 100:.0f}%' for p, n in e.pair.value_counts().head(6).items()) + (f' · 그 밖 {e.pair.value_counts().iloc[6:].sum()}장' if e.pair.nunique() > 6 else '') if len(e) else '',
                     '기존 판정 Good/Normal/Bad %': (lambda s: f'{(s == 1).mean() * 100:.0f}/{(s == 2).mean() * 100:.0f}/{(s == 3).mean() * 100:.0f}')(e.status) if len(e) else ''})
    T = pd.DataFrame(rows)
    def judge(r):
        n = r['근거: 해당 프레임 수']; e = r['근거: 경로 0.3 m 넘게 틀린 비율 %']
        if n == 0: return '데이터 없음 (제안값, 신호 주입 시험 필요)'
        if n < 20: return f'데이터 적음 ({n}장)'
        if r['판정'] == 'Good': return '데이터 일치' if e <= 5 else '확인 필요 (Good 인데 틀림 많음)'
        if r['판정'] == 'Normal': return '데이터 일치' if e <= 15 else '확인 필요 (Normal 인데 틀림 많음 → Bad 검토)'
        return '데이터 일치' if e >= 20 else '보수적 (직선 데이터에선 덜 틀림 · 곡선·시간 여유 때문에 Bad 유지)'
    T['근거 판단'] = T.apply(judge, axis=1); T['_o'] = T.판정.map({'Good': 0, 'Normal': 1, 'Bad': 2}); T = T.sort_values(['_o', '분류'], kind='stable').drop(columns='_o')
    T.insert(0, 'ID', [f'{s[0]}{i + 1:03d}' for i, s in enumerate(T.판정)]); T['ID'] = [f'{s[0]}{n:03d}' for s, n in zip(T.판정, T.groupby('판정').cumcount() + 1)]
    T.to_csv('결과/20261203_0022_세부조건/차선신뢰도_세부조건.csv', index=False, encoding='utf-8-sig')
    print(T.판정.value_counts().to_dict(), '전체', len(T))
    print(T.groupby(['판정', '분류']).size().unstack(0).fillna(0).astype(int).to_string())
    