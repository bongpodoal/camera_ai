#!/usr/bin/env python3
"""162개 RGB 시나리오 + 창별 원본 기준(REF) 실행. 결과 scen/recs.pkl (프레임별), scen/meta.csv
추론: 기본 PC (OpenVINO, 실차 INFER=p 와 같은 ONNX). --chip 이면 OAK 칩 호스트 입력 추론 → scen_chip/ (약 1시간).
  칩은 사용자 '시작' 뒤에만: GO=시작 python3 run_scenarios.py --chip   (GO 없으면 칩을 열기 전에 끝냄)"""
import os, sys, time
CHIP = '--chip' in sys.argv
if CHIP and os.environ.get('GO') != '시작':
    raise SystemExit('칩 실행은 GO=시작 환경변수가 있어야 합니다 (칩을 열지 않고 끝냄).')
import numpy as np, pandas as pd, pipeline as PL, scenarios as SC
WIN = [3357, 3897, 4287, 4767, 6777]
OUT = 'scen_chip' if CHIP else 'scen'


class ChipInfer:
    def __init__(s):
        sys.path.insert(0, os.path.expanduser('~/Desktop/ayolom_result/python')); import chip_replay as cr
        s.cr = cr; s.info = cr.open(nn_threads=2, nce_per_thread=1)
        for _ in range(2): cr._run(PL.rgb(3000), 'letterbox', -1)

    def __call__(s, bgr):
        return s.cr._run(bgr, 'letterbox', -1)[0].astype(np.float32) / 65535.0


os.makedirs(OUT, exist_ok=True); S = SC.build(); inf = ChipInfer() if CHIP else PL.Infer(); ch = PL.Chain(); out = []; meta = []; t0 = time.time()
def run(sid, w, sc):
    ch.reset(); rng = np.random.default_rng(abs(hash(sid)) % 2**32)
    for f in range(w - SC.LEAD, w + SC.PERT + SC.TAIL):
        k = f - w; on = sc is not None and 0 <= k < sc['dur']
        src = f + (int(sc['seq'](k)) if on and sc['seq'] else 0)
        src = min(max(src, 2502), 7007); img = PL.rgb(src)
        if on and sc['fn']:
            pc = inf(PL.rgb(f)) if sc['need_prob'] else None
            img = sc['fn'](img, rng, pc)
        r = ch.step(inf(img), f); r.update(sid=sid, k=k, on=int(on), src=src); out.append(r)
for w in WIN: run(f'REF_{w}', w, None); meta.append(dict(sid=f'REF_{w}', cls='REF', name='원본 기준', kind='기준', w=w, dur=0, unexpected=False))
for i, sc in enumerate(S):
    w = WIN[i % len(WIN)]; run(sc['id'], w, sc)
    meta.append(dict(sid=sc['id'], cls=sc['cls'], name=sc['name'], kind=sc['kind'], w=w, dur=sc['dur'], unexpected=sc['unexpected']))
    if i % 20 == 0: print(i, sc['id'], '%.0f s' % (time.time() - t0), flush=True)
pd.DataFrame(out).to_pickle(f'{OUT}/recs.pkl'); pd.DataFrame(meta).to_csv(f'{OUT}/meta.csv', index=False, encoding='utf-8-sig'); print('끝 %.0f s' % (time.time() - t0))
