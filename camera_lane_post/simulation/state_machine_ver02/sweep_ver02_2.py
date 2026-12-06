import sys, itertools, numpy as np, pandas as pd
sys.path.insert(0, 'state_machine_ver02'); import lane_state_machine_ver02_2 as M, lane_state_machine_ver02 as M1
O = pd.read_csv('결과/상태기_ver02/20261203_2257_표준데이터전체_ver02/data/표준데이터_전체_프레임별_ver02.csv')
F = pd.read_pickle('결과/상태기_ver02/20261203_2200_전환기준_후보비교_RGB실차설정/data/RGB시나리오_점수_ver02.pkl').sort_values(['sid','frame']).reset_index(drop=True)
F['score'] = F['신뢰도']; F['wrong'] = F['bad'].astype(int); F['ref_ok'] = F['ref_ok'].astype(int)
lostO = ((O.path_state == 0) | ((O.status_l == 0) & (O.status_r == 0))).values
def runs(st):
    b = np.r_[0, np.flatnonzero(st[1:] != st[:-1]) + 1, len(st)]; return np.diff(b)
def ev(st, cs=None):
    o = dict(); n = len(O)
    o.update(원본_Good=round((st == 1).mean() * 100, 1), 원본_Normal=round((st == 2).mean() * 100, 1), 원본_Bad=round((st == 3).mean() * 100, 1),
             원본_전환_분당=round((st[1:] != st[:-1]).sum() / (n / 300), 1), 원본_5프레임미만_머묾=int((runs(st)[1:-1] < 5).sum()),
             원본_경로없음인데카메라=int(((st < 3) & lostO).sum()))
    return o
def evs(st):
    ok = F.ref_ok.values == 1; b = F.wrong.values == 1; sid = F.sid.values
    late = []
    for s_ in pd.unique(sid):
        ix = np.where(sid == s_)[0]; bb = b[ix] & ok[ix]; ss = st[ix]; k = 0
        while k < len(ix):
            if bb[k] and (k == 0 or not bb[k - 1]):
                j = k
                while j < len(ix) and ss[j] < 3 and bb[j]: j += 1
                late.append(j - k); k = j
            k += 1
    return dict(RGB_위험=int(((st < 3) & b & ok).sum()), RGB_맞는데Bad=int(((st == 3) & ~b & ok).sum()), RGB_Bad까지최대=int(max(late)), RGB_Bad까지평균=round(float(np.mean(late)), 2))
rows = []
st, _ = M1.run(O.score.values, O.valid.values == 1, np.zeros(len(O)), **M1.P02); st2, _ = M1.run(F.score.values, F.valid.values == 1, F.sid.values, **M1.P02)
rows.append(dict(이름='ver02 (지금)', **ev(st), **evs(st2)))
G = dict(DN_RATE=(10, 15, 20, 30), UP_RATE=(5, 10), G_DN_N=(2, 3), B_DN_N=(2, 3), MIN_NORMAL=(0, 3), B_UP_N=(5,), G_UP=(90, 95), G_UP_N=(3, 5))
for v in itertools.product(*G.values()):
    p = dict(zip(G.keys(), v))
    a, _, ca = M.run(O.score.values, O.valid.values == 1, np.zeros(len(O)), **p)
    b, _, cb = M.run(F.score.values, F.valid.values == 1, F.sid.values, **p)
    rows.append(dict(이름='', **p, **ev(a), **evs(b)))
K = pd.DataFrame(rows); K.to_csv('/tmp/claude-1000/s/043928392665/scratchpad/sweep2.csv', index=False, encoding='utf-8-sig')
pd.set_option('display.width', 300); pd.set_option('display.max_columns', 40)
print(K.iloc[:1].to_string())
c = ['DN_RATE','UP_RATE','G_DN_N','B_DN_N','MIN_NORMAL','G_UP','G_UP_N','원본_Good','원본_Normal','원본_Bad','원본_전환_분당','원본_5프레임미만_머묾','원본_경로없음인데카메라','RGB_위험','RGB_맞는데Bad','RGB_Bad까지최대','RGB_Bad까지평균']
X = K[['RGB_위험', '원본_5프레임미만_머묾', '원본_경로없음인데카메라']].values
par = [i for i in range(1, len(K)) if not ((X <= X[i]).all(1) & (X < X[i]).any(1)).any()]
print(K.iloc[par][c].sort_values(['RGB_위험', '원본_5프레임미만_머묾']).head(25).to_string(index=False))
