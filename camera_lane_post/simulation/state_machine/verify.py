#!/usr/bin/env python3
"""상태기 검증 + 상태도·전환표 → 결과/상태기_ver01/
1) RGB 시나리오 162개 (v1·v2 점수): 예전 규칙(BAD_DOWN_N=1)은 오프라인 판정과, 새 규칙은 Python·C++·따로 만든 계산끼리 프레임마다 같은지
2) 경계 시험 (점수를 직접 넣음): 문턱 바로 위·아래, 연속 프레임 끊김, 60 미만 1프레임 무시 · 2프레임 연속 Bad, 경로 없음, 입력 끊김
3) 전환이 실제로 몇 번 일어났고, 그 전환 뒤 경로가 맞았는지"""
import os, sys, subprocess, numpy as np, pandas as pd, warnings; warnings.filterwarnings('ignore')
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); os.chdir(ROOT); sys.path.insert(0, HERE)
import lane_state_machine as SM
OUT = '결과/상태기_ver01'; os.makedirs(OUT, exist_ok=True)

# ---------- 1) 실제 데이터 재현
# 1-1) BAD_DOWN_N=1 (예전 규칙) 로 돌리면 오프라인 판정과 같아야 함 → 바꾼 곳 말고는 그대로인지 확인
# 1-2) 새 규칙 (60 미만 2프레임 연속 · 경로 없음 바로): Python · C++ · 규칙을 따로 옮겨 쓴 계산이 프레임마다 같은지
SCR = '/tmp/claude-1000/sm'; os.makedirs(SCR, exist_ok=True); exe = f'{SCR}/sm_test'
subprocess.run(['g++', '-std=c++17', '-O2', '-Wall', '-o', exe, f'{HERE}/test_cpp.cpp'], check=True)


def py_run(g, n):
    keep = SM.BAD_DOWN_N; SM.BAD_DOWN_N = n; st = []; tr = []
    try:
        for _, x in g.groupby('sid', sort=False):
            m = SM.LaneStateMachine()
            for c in x.신뢰도.values:
                o = m.step(c, True, True); st.append(o['state']); tr.append(o['transition'][:2])
    finally:
        SM.BAD_DOWN_N = keep
    return np.array(st), tr


def cpp_run(g, n, tag):
    inp, outp = f'{SCR}/in_{tag}.csv', f'{SCR}/out_{tag}.csv'
    pd.DataFrame({'sid': g.sid, 'score': g.신뢰도, 'valid': 1, 'gps': 1}).to_csv(inp, index=False)
    subprocess.run([exe, inp, outp, str(n)], check=True); return pd.read_csv(outp).state.values


def ref_run(g, n):                                # 규칙 글을 그대로 옮긴 따로 만든 계산 (상태기 코드 안 씀)
    G, N, B = 1, 2, 3; out = []
    for _, x in g.groupby('sid', sort=False):
        st, low, cb, cd, cg = G, 0, 0, 0, 0
        for v in x.신뢰도.values:
            low = low + 1 if v < 60 else 0
            if st != B and low >= n: st, cb, cd, cg = B, 0, 0, 0
            elif st == G and v < 85: st, cg = N, 0
            elif st == B:
                cb = cb + 1 if v >= 80 else 0; cd = cd + 1 if v >= 95 else 0
                if cd >= 5: st, cb, cd = G, 0, 0
                elif cb >= 5: st, cb, cd, cg = N, 0, 0, (1 if v >= 95 else 0)
            elif st == N:
                cg = cg + 1 if v >= 95 else 0
                if cg >= 3: st, cg = G, 0
            out.append(st)
    return np.array(out)


def metric(st, g):
    b = g.bad.values.astype(bool); sid = g.sid.values
    return dict(위험프레임=int(((st != 3) & b).sum()), 맞는데_Bad=int(((st == 3) & ~b).sum()),
                판정바뀜_횟수=int(((st[1:] != st[:-1]) & (sid[1:] == sid[:-1])).sum()),
                Good_pct=round((st == 1).mean() * 100, 1), Normal_pct=round((st == 2).mean() * 100, 1), Bad_pct=round((st == 3).mean() * 100, 1),
                Good중_틀림pct=round(b[st == 1].mean() * 100, 2), Normal중_틀림pct=round(b[st == 2].mean() * 100, 2))


r1 = []; cmp_rows = []
for ver, pk in (('v1', 'scen/confidence.pkl'), ('v2', 'scen/confidence_v2.pkl')):
    g = pd.read_pickle(pk)
    o_py, _ = py_run(g, 1); o_cpp = cpp_run(g, 1, ver + 'o')
    n_py, n_tr = py_run(g, SM.BAD_DOWN_N); n_cpp = cpp_run(g, SM.BAD_DOWN_N, ver + 'n'); n_ref = ref_run(g, SM.BAD_DOWN_N)
    r1.append(dict(점수=ver, 프레임=len(g),
                   예전규칙_Python_오프라인일치=int((o_py == g.판정.values).sum()), 예전규칙_CPP_오프라인일치=int((o_cpp == g.판정.values).sum()),
                   새규칙_Python_CPP일치=int((n_py == n_cpp).sum()), 새규칙_Python_따로계산일치=int((n_py == n_ref).sum())))
    cmp_rows.append(dict(점수=ver, T1='예전: 60 미만 1프레임 → Bad', **metric(o_py, g)))
    cmp_rows.append(dict(점수=ver, T1='지금: 60 미만 2프레임 연속 → Bad', **metric(n_py, g)))
    if ver == 'v1': d = g.copy(); d['sm_py'] = n_py; d['sm_tr'] = n_tr
R1 = pd.DataFrame(r1); print('1) 실제 데이터'); print(R1.to_string(index=False))
C = pd.DataFrame(cmp_rows); C.to_csv(f'{OUT}/T1_2프레임_전후비교.csv', index=False, encoding='utf-8-sig'); print(C.to_string(index=False))

# ---------- 2) 경계 시험
def run(scores, valid=None, path=None, start=SM.GOOD):
    m = SM.LaneStateMachine(start); out = []
    for k, s in enumerate(scores):
        out.append(m.step(s, True if valid is None else valid[k], True))
    return out
def st(o): return ''.join('GNB'[x['state'] - 1] for x in o)
T = [
 ('Good 에서 85점 유지', [85] * 5, None, None, SM.GOOD, 'GGGGG'),
 ('Good 에서 84점 1프레임 → 그 프레임에 Normal', [99, 84, 99], None, None, SM.GOOD, 'GNN'),
 ('Good 에서 60점 → Normal (Bad 아님)', [60], None, None, SM.GOOD, 'N'),
 ('Good 에서 59점 1프레임 → Normal (Bad 아님), 다음 99점이면 Normal 유지', [99, 59, 99], None, None, SM.GOOD, 'GNN'),
 ('Good 에서 0점 1프레임이어도 → Normal (점수 크기와 상관없이 1프레임은 Bad 아님)', [0, 99], None, None, SM.GOOD, 'NN'),
 ('Good 에서 59·59 → 2번째에 Bad', [99, 59, 59], None, None, SM.GOOD, 'GNB'),
 ('Normal 에서 59점 1프레임 → Normal 그대로', [59, 84], None, None, SM.NORMAL, 'NN'),
 ('Normal 에서 59·59 → 2번째에 Bad', [59, 59], None, None, SM.NORMAL, 'NB'),
 ('59·70·59 → 연속이 아니라 Bad 안 감', [59, 70, 59, 70], None, None, SM.GOOD, 'NNNN'),
 ('Normal 에서 95·95·59·95·95·95 → 59 에서 95점 연속 횟수 0, 다시 3번째에 Good', [95, 95, 59, 95, 95, 95], None, None, SM.NORMAL, 'NNNNNG'),
 ('경로 없음 (점수 0) 1프레임 → Normal, 2프레임 연속 → Bad (T1 과 같게 봄)', [99, 0, 99, 0, 0], None, None, SM.GOOD, 'GNNNB'),
 ('Bad 에서 99·99·99·90·99 → 90 에서 95점 횟수 0, 80점 횟수는 이어져 5번째에 T3 Normal', [99, 99, 99, 90, 99], None, None, SM.BAD, 'BBBBN'),
 ('Bad 에서 99·99·99·70·99×5 → 70 에서 두 횟수 모두 0, 다시 99 다섯 번째에 T5 Good', [99, 99, 99, 70] + [99] * 5, None, None, SM.BAD, 'BBBBBBBBG'),
 ('T3 로 Normal 에 막 돌아온 뒤 59 한 번 → Normal 유지', [85] * 5 + [59, 85], None, None, SM.BAD, 'BBBBNNN'),
 ('Normal 에서 95점 3프레임 → 3번째에 Good', [95, 95, 95], None, None, SM.NORMAL, 'NNG'),
 ('Normal 에서 94점은 아무리 길어도 Normal', [94] * 20, None, None, SM.NORMAL, 'N' * 20),
 ('Normal 에서 95·95·90·95·95·95 → 연속 끊기면 다시 셈', [95, 95, 90, 95, 95, 95], None, None, SM.NORMAL, 'NNNNNG'),
 ('Bad 에서 80점 5프레임 → 5번째에 Normal', [80] * 5, None, None, SM.BAD, 'BBBBN'),
 ('Bad 에서 79점은 아무리 길어도 Bad', [79] * 20, None, None, SM.BAD, 'B' * 20),
 ('Bad 에서 80×4 · 70 · 80×5 → 끊기면 다시 셈', [80] * 4 + [70] + [80] * 5, None, None, SM.BAD, 'BBBBBBBBBN'),
 ('Bad 에서 95점 5프레임 → 5번째에 바로 Good (T5)', [95] * 5, None, None, SM.BAD, 'BBBBG'),
 ('Bad 에서 94점 5프레임 → Good 아니고 Normal (T3)', [94] * 5, None, None, SM.BAD, 'BBBBN'),
 ('Bad 에서 99×4 · 85 → 95 연속 끊김, 80 연속은 5번 → Normal (T3)', [99] * 4 + [85], None, None, SM.BAD, 'BBBBN'),
 ('Bad 에서 85 · 99×4 · 99 → 80 연속 5번째에 Normal, 그다음 Good 은 T4 로', [85] + [99] * 6, None, None, SM.BAD, 'BBBBNNG'),
 ('Bad 복귀 중 59점 1프레임 → 연속 횟수 0부터 다시, 그 뒤 99점 5번째에 바로 Good', [99, 99, 99, 59, 99, 99, 99, 99, 99], None, None, SM.BAD, 'BBBBBBBBG'),
 ('Normal 에서 84점 (Bad 안 감, Good 안 감)', [84] * 5, None, None, SM.NORMAL, 'NNNNN'),
 ('입력 1프레임 끊김 → 상태 유지', [99, 99, 99], [True, False, True], None, SM.GOOD, 'GGG'),
 ('입력 2프레임 끊김 → Bad', [99, 99, 99, 99], [True, False, False, True], None, SM.GOOD, 'GGBB'),
]
rows = []
for name, sc, v, pth, s0, want in T:
    got = st(run(sc, v, pth, s0)); rows.append(dict(시험=name, 시작=SM.NAME[s0], 점수=' '.join(map(str, sc)), 기대=want, 결과=got, 통과=got == want))
o = run([99, 70, 40, 40]); rows.append(dict(시험='주행: Good·Normal 카메라 · Bad GPS (GPS 항상 준비 가정)', 시작='Good', 점수='99 70 40 40', 기대='camera camera camera gps',
                 결과=' '.join(x['drive'] for x in o), 통과=[x['drive'] for x in o] == ['camera', 'camera', 'camera', 'gps']))
rows.append(dict(시험='Request: Good·Normal 2 · Bad 0 (40점 첫 프레임은 아직 Normal)', 시작='Good', 점수='99 70 40 40', 기대='2 2 2 0', 결과=' '.join(str(x['request']) for x in o), 통과=[x['request'] for x in o] == [2, 2, 2, 0]))
B = pd.DataFrame(rows); B.to_csv(f'{OUT}/경계시험.csv', index=False, encoding='utf-8-sig')
print(f'2) 경계 시험 {B.통과.sum()} / {len(B)} 통과'); print(B[~B.통과].to_string(index=False))

# ---------- 3) 전환별 실제 횟수와 결과
ok = d.ref_ok.values; bad = d.bad.values; sid = d.sid.values
rows = []
for code, name, frm, to in (('T1', '60점 미만 2프레임 연속 → Bad', 'Good/Normal', 'Bad'), ('T2', 'Good 에서 85점 미만 → Normal', 'Good', 'Normal'),
                             ('T3', 'Bad 에서 80점 이상 5프레임 연속 → Normal', 'Bad', 'Normal'), ('T4', 'Normal 에서 95점 이상 3프레임 연속 → Good', 'Normal', 'Good'),
                             ('T5', 'Bad 에서 95점 이상 5프레임 연속 → Good (바로)', 'Bad', 'Good')):
    ix = np.where(d.sm_tr.values == code)[0]
    nxt = []                                                              # 전환 뒤 5프레임(1 s) 동안 경로 틀림 비율
    for k in ix:
        j = [k + q for q in range(5) if k + q < len(d) and sid[k + q] == sid[k] and ok[k + q]]
        nxt += list(bad[j])
    prev_bad = []                                                         # 전환 직전 5프레임 경로 틀림 비율
    for k in ix:
        j = [k - q for q in range(1, 6) if k - q >= 0 and sid[k - q] == sid[k] and ok[k - q]]
        prev_bad += list(bad[j])
    rows.append(dict(전환=code, 내용=name, 에서=frm, 으로=to, 실제_횟수=len(ix),
                     직전_1s_경로틀림pct=round(np.mean(prev_bad) * 100, 1) if prev_bad else '', 직후_1s_경로틀림pct=round(np.mean(nxt) * 100, 1) if nxt else ''))
E = pd.DataFrame(rows); E.to_csv(f'{OUT}/전환별_실제결과.csv', index=False, encoding='utf-8-sig'); print('3)'); print(E.to_string(index=False))

# ---------- 전환표 (사람이 읽는 표)
P = SM
TT = pd.DataFrame([
 dict(번호='T0', 이름='입력 끊김', 어디서='Good · Normal', 어디로='Bad', 언제=f'후처리 결과가 {P.MISS_N}프레임 연속(전혀) 안 옴 (0.4 s)', 쉬운설명='후처리 노드가 멈추거나 늦어서 새 차선 결과가 0.4초 동안 안 오면 바로 Bad.'),
 dict(번호='T1', 이름='Bad 로 떨어짐', 어디서='Good · Normal', 어디로='Bad', 언제=f'신뢰도 {P.BAD_DOWN}점 미만이 {P.BAD_DOWN_N}프레임 연속 (0.4 s)', 쉬운설명='후처리 결과는 나왔는데 차선 신뢰도가 나쁨. 60점 밑이 2프레임 이어지면 Bad. 1프레임만이면 Bad 아님 (Good 이면 Normal 로만).'),
 dict(번호='T2', 이름='Normal 로 떨어짐', 어디서='Good', 어디로='Normal', 언제=f'신뢰도 {P.GOOD_DOWN}점 미만 (1프레임, 0.2 s)', 쉬운설명='85점 밑이 1프레임만 나와도 바로 Normal (연속 필요 없음). 60점 밑 1프레임도 여기로.'),
 dict(번호='T3', 이름='Bad 에서 Normal 로 돌아옴', 어디서='Bad', 어디로='Normal', 언제=f'신뢰도 {P.BAD_UP}점 이상이 {P.BAD_UP_N}프레임 연속 (1.0 s)', 쉬운설명='80점 이상이 1초 이어지면 카메라로 돌아옴 (Normal). 중간에 80점 밑이면 0부터 다시 셈.'),
 dict(번호='T4', 이름='Normal 에서 Good 으로 올라감', 어디서='Normal', 어디로='Good', 언제=f'신뢰도 {P.GOOD_UP}점 이상이 {P.GOOD_UP_N}프레임 연속 (0.6 s)', 쉬운설명='95점 이상이 0.6초 이어지면 정상 속도. 중간에 95점 밑이면 0부터 다시 셈.'),
 dict(번호='T5', 이름='Bad 에서 Good 으로 바로 올라감', 어디서='Bad', 어디로='Good', 언제=f'신뢰도 {P.DIRECT_UP}점 이상이 {P.DIRECT_UP_N}프레임 연속 (1.0 s)', 쉬운설명='95점 이상이 1초 이어지면 Normal 을 거치지 않고 바로 Good. T3 와 같은 프레임에 되면 T5 가 먼저.'),
 dict(번호='-', 이름='머무름', 어디서='Good', 어디로='Good', 언제=f'{P.GOOD_DOWN}점 이상', 쉬운설명=''),
 dict(번호='-', 이름='머무름', 어디서='Normal', 어디로='Normal', 언제=f'{P.BAD_DOWN}점 이상이고 T4 아직', 쉬운설명='95점 이상 연속 횟수를 세는 중'),
 dict(번호='-', 이름='머무름', 어디서='Bad', 어디로='Bad', 언제='T3 · T5 아직', 쉬운설명='80점 이상 연속 횟수와 95점 이상 연속 횟수를 따로 세는 중. Request 0 · GPS 로 주행 (GPS 는 항상 준비된 것으로 가정)')])
TT = TT.rename(columns={'어디서': '지금 상태', '어디로': '바뀌는 상태', '언제': '언제', '쉬운설명': '쉬운 설명'})
TT.to_csv(f'{OUT}/전환표.csv', index=False, encoding='utf-8-sig')
for f in ('상태도.dot',):
    if os.path.exists(f'{OUT}/{f}'): os.remove(f'{OUT}/{f}')
subprocess.run([sys.executable, f'{HERE}/draw_state_machine.py'], check=True, stdout=subprocess.DEVNULL)
R1.to_csv(f'{OUT}/실제데이터_재현.csv', index=False, encoding='utf-8-sig')
print('끝', OUT)
