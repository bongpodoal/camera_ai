#!/usr/bin/env python3
"""시뮬레이터를 화면 없이 처음부터 끝까지 (2502~7000) 돌려 원인 분석.
Request 활성인 동안 차가 참값 차로 중앙에서 0.4 m·0.6 m 넘게 벗어난 사건을 세고 (차로 이탈 = 여유 < 0 도 같이 셈), 사건 직전 2 s 의 후처리 상태로 원인을 붙인다.
Request 0(비활성) 동안은 실차처럼 제어를 안 하는 것으로 보고 세지 않으며, 다시 활성이 되면 차를 차로 중앙에 다시 놓는다(운전자 개입 가정).
사용: python3 sim_batch.py [--src chip] [--seeds 5]  → 결과/20261202_2208_RGB시나리오_평가/시뮬_원인분석.txt · 결과/20261202_2208_RGB시나리오_평가/시뮬_사건.csv"""
import os, sys, argparse, math, numpy as np, pandas as pd, warnings; warnings.filterwarnings('ignore')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sim_data, sim_core as SC
NM = {0: 'X', 1: 'H', 2: 'L', 3: 'V_H', 4: 'V_L'}; SN = {1: 'Good', 2: 'Normal', 3: 'Bad'}
PS = ['없음', '유효', '유지', '직진', 'H확정']


def run(w, rule, seed, latency=0.35, f0=2502, f1=6999):
    car = SC.Car(w, seed=seed, latency=latency, rule=rule); car.reset(f0)
    rows = []; was = 0; dt = 0.02
    while car.frame_now() < f1:
        car.step(dt); act = car.req
        if act and not was: car.y = sum(w.ref(car.s)[:2]) / 2; car.psi = 0.0; car.delta_cmd = 0.0   # 다시 활성 → 중앙에서 시작
        was = act
        if int(round(car.t / dt)) % 10 == 0:                    # 0.2 s 마다 기록
            ls = car.lane_state(); rows.append((car.frame_now(), car.rx_frame or 0, act, ls['margin'], ls['off'], ls['ref_gap'], math.degrees(car.delta)))
    return pd.DataFrame(rows, columns=['frame', 'rx', 'act', 'margin', 'off', 'ref_gap', 'delta'])


def events(r, df, th):
    """활성 중 차로 중앙에서 th m 넘게 벗어난 사건 (1 s 안 연속은 하나로)"""
    m = (r.act == 1) & (r.off.abs() > th) & (r.ref_gap < 1.0); ev = []; last = -99
    for i in np.where(m.values)[0]:
        if i - last > 5:
            f = int(r.frame.iloc[i]); rx = int(r.rx.iloc[i]); win = df[(df.frame > rx - 10) & (df.frame <= rx)]
            if len(win) == 0: continue
            pair = win.apply(lambda q: NM.get(int(q.status_l), '?') + '/' + NM.get(int(q.status_r), '?') if q.valid == 1 else '-', axis=1)
            ev.append(dict(frame=f, rx=rx, off_max=float(r.off.iloc[i:i + 10].abs().max()), status=SN.get(int(win.status.iloc[-1]), '-'), C=float(win.C.iloc[-1]),
                           pair_main=pair.value_counts().idxmax(), path_state=PS[int(np.nan_to_num(win.path_state.iloc[-1]))],
                           LL_비율=float((pair == 'L/L').mean()), 가상_비율=float(pair.str.contains('V').mean()), 유지_비율=float((win.path_state == 2).mean()),
                           C_최소=float(win.C.min()), 자세벗어남=float(np.nanmax(win.pose_dev)) if win.pose_dev.notna().any() else np.nan))
        last = i
    return ev


def cause(e):
    if e['LL_비율'] >= 0.5: return 'L/L(검출 없이 T7 예측만)'
    if e['유지_비율'] >= 0.5: return '경로 유지(2 s 안)'
    if e['가상_비율'] >= 0.5: return '한쪽 가상 차선'
    if e['C_최소'] < 70: return '신뢰도 낮은 구간 통과'
    return 'H/H 인데 벗어남(제어·지연·오차)'


if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('--src', default='chip'); ap.add_argument('--seeds', type=int, default=5)
    ap.add_argument('--postcorr', type=int, default=0, help='1 = 상태기 출력 후보정 (결과 파일 이름 끝에 _후보정)'); a = ap.parse_args()
    df, label = sim_data.load(a.src, a.postcorr == 1); w = SC.World(df); TAG = a.src + ('_후보정' if a.postcorr == 1 else '')
    O = os.path.expanduser('~/Desktop/lane_pose_simulation/결과/'); txt = open(O + f'시뮬_원인분석_{TAG}.txt', 'w')
    def P(*x):
        s = ' '.join(str(v) for v in x); print(s, flush=True); txt.write(s + '\n')
    P(f'== 시뮬레이터 전 구간 (2502~6999, {label}) · 속도 1.8~2.2 km/h · 조향 오차 ±1° (1 s 마다) · 지연 0.35 s · seed {a.seeds}개')
    allev = []; summ = []
    for rule in ('old', 'new'):
        for seed in range(1, a.seeds + 1):
            r = run(w, rule, seed); e_out = events(r, df, 0.6); e_near = events(r, df, 0.4)
            for e in e_out: e.update(rule=rule, seed=seed, kind='중앙 0.6 m 넘음')
            for e in e_near: e.update(rule=rule, seed=seed, kind='중앙 0.4 m 넘음')
            allev += e_out + e_near
            act = r.act == 1
            summ.append(dict(rule=rule, seed=seed, 활성비율=act.mean() * 100, 사건06=len(e_out), 사건04=len(e_near), 차로이탈=int(((r.margin < 0) & act).sum()), 여유_최소=r.margin[act & (r.ref_gap < 1)].min(),
                             중앙오차_평균=r.off[act].abs().mean(), 중앙오차_95=np.percentile(r.off[act].abs(), 95)))
            P(f'  {rule} seed {seed}: 활성 {act.mean() * 100:.1f}% · 0.6 m 넘음 {len(e_out)} · 0.4 m 넘음 {len(e_near)} · 중앙에서 평균 {r.off[act].abs().mean():.3f} m')
    S = pd.DataFrame(summ); E = pd.DataFrame(allev)
    P('== 기준별 평균 (old = 기존 status 로 Request · new = 새 신뢰도 C≥50)'); P(S.groupby('rule')[['활성비율', '사건06', '사건04', '차로이탈', '여유_최소', '중앙오차_평균', '중앙오차_95']].mean().round(3).to_string())
    if len(E):
        E['원인'] = E.apply(cause, axis=1); E.to_csv(O + f'시뮬_사건_{TAG}.csv', index=False, encoding='utf-8-sig')
        P('== 사건 원인 (seed 합계)'); P(pd.crosstab([E.kind, E.원인], E.rule).to_string())
        P('== 사건 때 기존 status / 새 C 평균'); P(E.groupby(['rule', 'kind']).agg(n=('C', 'size'), C평균=('C', 'mean'), C최소평균=('C_최소', 'mean'), Good비율=('status', lambda s: (s == 'Good').mean() * 100)).round(1).to_string())
        P('== 사건이 자주 난 위치 (old, 프레임 50장 단위)'); P(E[E.rule == 'old'].assign(구간=lambda d: (d.rx // 50) * 50).groupby('구간').size().sort_values(ascending=False).head(10).to_string())
    txt.close()
