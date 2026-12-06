#!/usr/bin/env python3
"""시뮬레이터 입력 데이터: 프레임별 T7 상태기 출력(L1 = tl, R1 = tr, src) + 후처리(path·status) + 새 신뢰도 C.
출처: chip = 12-02 칩 추론 실차 기록(표준 데이터 2502~7007) · pc = PC 추론 기준 실행(base/recs.pkl) · scen:<ID> = RGB 시나리오(그 구간만 바꿈, 나머지 pc)"""
import os, sys, json, numpy as np, pandas as pd
H = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, H)
import conf_model as M
from features import build
CHIP = os.path.expanduser('~/Desktop/실차_표준데이터전체_SHAVE6_T2_NCE1_20261202/1_디버깅모드_2502-7007_중복시도2_정상종료였음_판정오류/seg01/')
F0, F1 = 2500, 7000


def _with_conf(cand, state, post):
    p = post.copy(); v = p.valid == 1
    f = build(cand[cand.frame.isin(p.frame[v])], state, p[v])
    T = json.load(open(os.path.join(H, 'tables.json')))['TABLES']
    C = pd.Series(M.apply(f, T), index=f.frame.values)
    p['C'] = p.frame.map(C).fillna(0.0)
    return p


# 2026-12-03 상태기 출력 후보정 (실차 lane_state_node 와 같은 C++ lane_postcorr.hpp → lib/libpostcorr.so). 켜면 후처리도 보정된 tl·tr 로 다시 계산.
PC_DEFAULT = dict(c1_thresh=0.07, n_mode=5, c0_thresh=0.3, n_hold=3)


def apply_postcorr(state, post, **kw):
    import ctypes as C
    import pipeline as PL
    k = dict(PC_DEFAULT, **{a: b for a, b in kw.items() if b is not None})
    L = C.CDLL(os.path.join(H, 'lib/libpostcorr.so')); D = C.POINTER(C.c_double)
    L.c_pc_reset.argtypes = [C.c_double, C.c_int, C.c_double, C.c_int]; L.c_pc_step.argtypes = [C.c_double, C.c_double, D, D, D]
    L.c_pc_reset(k['c1_thresh'], int(k['n_mode']), k['c0_thresh'], int(k['n_hold'])); PL._post.c_post_reset()
    st = state.sort_values('frame').reset_index(drop=True).copy()
    TL = ['tl0', 'tl1', 'tl2', 'tl3']; TR = ['tr0', 'tr1', 'tr2', 'tr3']
    for c in TL + TR: st[c + '_raw'] = st[c]
    st['road_mode'] = np.nan; st['road_c1'] = np.nan; st['hold_l'] = np.nan; st['hold_r'] = np.nan
    rows = []; o = np.zeros(12); q = np.zeros(31)
    for i, r in st.iterrows():
        if r.valid != 1:
            rows.append(dict(frame=r.frame, valid=0, **{c: np.nan for c in PL.POST_COLS})); continue
        tl = np.ascontiguousarray(r[TL].values, float); tr = np.ascontiguousarray(r[TR].values, float)
        L.c_pc_step(float(r.srcL), float(r.srcR), PL.ptr(tl), PL.ptr(tr), PL.ptr(o))
        st.loc[i, ['road_mode', 'road_c1', 'hold_l', 'hold_r']] = o[:4]; st.loc[i, TL] = o[4:8]; st.loc[i, TR] = o[8:12]
        a = np.ascontiguousarray(o[4:8]); b = np.ascontiguousarray(o[8:12])
        PL._post.c_post(float(r.frame), float(r.srcL), float(r.srcR), PL.ptr(a), PL.ptr(b), float(r.W), PL.ptr(q))
        rows.append(dict(frame=r.frame, valid=1, **dict(zip(PL.POST_COLS, q))))
    newp = pd.DataFrame(rows)
    keep = [c for c in post.columns if c not in PL.POST_COLS and c != 'valid']        # 칩 기록의 나머지 열(시각 등)은 그대로
    newp = newp.merge(post[keep], on='frame', how='left') if len(keep) > 1 else newp
    return st, newp


def load(src='chip', postcorr=False, **pc):
    if src == 'chip':
        cand = pd.read_csv(CHIP + 'cand.csv'); state = pd.read_csv(CHIP + 'state.csv'); post = pd.read_csv(CHIP + 'post.csv')
        if postcorr: state, post = apply_postcorr(state, post, **pc)
        post = _with_conf(cand, state, post)
        df = state[['frame', 'valid', 'srcL', 'srcR', 'tl0', 'tl1', 'tl2', 'tl3', 'tr0', 'tr1', 'tr2', 'tr3', 'W'] + [c for c in state.columns if c.endswith('_raw') or c in ('road_mode', 'road_c1', 'hold_l', 'hold_r')]].merge(
            post.drop(columns=['valid']), on='frame').merge(cand.drop(columns=[c for c in ('proc_ms', 'sec', 'nsec', 't_recv') if c in cand]), on='frame', how='left')
        label = '칩 추론 실차 기록 (12-02, SHAVE6)'
    else:
        import pipeline as PL
        b = pd.read_pickle(os.path.join(H, 'base/recs.pkl')); label = 'PC 추론 기준 (OpenVINO)'
        if src.startswith('scen:'):
            sid = src[5:]; r = pd.read_pickle(os.path.join(H, 'scen/recs.pkl')); r = r[r.sid == sid]
            b = pd.concat([b[~b.frame.isin(r.frame)], r.drop(columns=['sid', 'k', 'on', 'src'])]).sort_values('frame')
            label = f'RGB 시나리오 {sid} (그 구간만, 나머지 PC 기준)'
        c, s, p = PL.to_tables(b.to_dict('records'))
        if postcorr: s, p = apply_postcorr(s, p, **pc)
        p = _with_conf(c, s, p)
        df = s.merge(p.drop(columns=['valid']), on='frame').merge(c, on='frame', how='left')
    if postcorr: label += ' · 후보정 켬'
    import extra_checks as X
    df = X.add(df.sort_values('frame').reset_index(drop=True)).reset_index(drop=True)
    df['C1'] = df.C; df['C'] = df.C1 * X.factor(df)            # 새 신뢰도 = 표(C1) × 추가 조건(영상 멈춤·카메라 자세)
    # 0x320 Request (실차 lane_can_tx_node 와 같은 규칙): Good·Normal 이고 center_score > 0 → 2
    df['req_old'] = ((df.valid == 1) & df.status.isin([1, 2]) & (df.center_score > 0)).astype(int)
    df['req_new'] = ((df.valid == 1) & (df.C >= 50)).astype(int)
    return df, label
