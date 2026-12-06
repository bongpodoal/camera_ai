#!/usr/bin/env python3
"""차선 신뢰도 시뮬레이션용 합성 데이터: 참값(실제 도로·자차) 을 알고 있는 후보(cand.csv 형식) 를 만든다.
실차 칩 기록(표준 데이터 2502~7007, 4506장) 통계로 맞춘 값: 후보 conf 0.11~0.32(중앙 0.28), xr 시작 2.9~3.6 m · 끝 6.6~7 m,
H 연속 프레임 a0 흔들림 std 0.025 m, 차로 폭 3.7~4.6 m(중앙 3.9). 5 fps.
사용: python3 gen_scenarios.py <출력 폴더> [에피소드 수] [seed]
출력: cand.csv (run_std 입력) · truth.csv (프레임별 참값·사건 라벨)"""
import sys, os, numpy as np

FPS = 5; DT = 1.0 / FPS
QUAL = {  # 차선 페인트/영상 품질별 검출 모델
    'good':   dict(pdet=0.98, s0=0.025, s1=0.008, s2=0.0015, cm=0.29, cs=0.02, xr0=(2.9, 3.6)),
    'medium': dict(pdet=0.85, s0=0.06,  s1=0.02,  s2=0.003,  cm=0.24, cs=0.04, xr0=(3.0, 4.2)),
    'poor':   dict(pdet=0.60, s0=0.12,  s1=0.04,  s2=0.006,  cm=0.15, cs=0.05, xr0=(3.2, 5.2)),
}


def segments(rng, T, rate_per_min, dur_range, log=True):
    """T 프레임 동안 사건 구간 [(시작, 끝)] (끝 미포함)."""
    out = []; t = int(rng.integers(20, 60))
    while t < T:
        lo, hi = dur_range
        d = np.exp(rng.uniform(np.log(lo), np.log(hi))) if log else rng.uniform(lo, hi)
        d = max(1, int(round(d * FPS)))
        out.append((t, min(T, t + d)))
        t += d + int(rng.exponential(60.0 / rate_per_min * FPS)) + 5
    return out


def mask(T, segs):
    m = np.zeros(T, bool)
    for a, b in segs: m[a:b] = True
    return m


def episode(rng, T):
    v = rng.uniform(0.8, 2.0)                                  # 실제 속도 (T7 은 속도 입력 없으면 1.0 m/s 로 가정)
    s = v * DT * np.arange(T)
    # 도로 곡률: 구간마다 직선 또는 R 20~150 m 곡선, 5 m 램프
    kap = np.zeros(T); i = 0
    while i < T:
        L = int(rng.uniform(10, 40) / (v * DT))
        k = 0.0 if rng.random() < 0.5 else rng.choice([-1, 1]) / rng.uniform(20, 150)
        kap[i:i + L] = k; i += L
    ramp = max(1, int(5.0 / (v * DT)))
    kap = np.convolve(np.r_[np.full(ramp, kap[0]), kap, np.full(ramp, kap[-1])], np.ones(ramp) / ramp, 'same')[ramp:ramp + T]
    dkap = np.gradient(kap, s) if T > 1 else np.zeros(T)
    # 차로 폭: 기본 + 폭 변화 사건 (합류·확장)
    W = np.full(T, rng.uniform(3.4, 4.2))
    wseg = segments(rng, T, 0.6, (4, 10), log=False)
    for a, b in wseg:
        dw = rng.choice([-1, 1]) * rng.uniform(0.3, 0.8); n = b - a; r = min(n // 2, 10)
        prof = np.ones(n) * dw; prof[:r] = np.linspace(0, dw, r); prof[n - r:] = np.linspace(dw, 0, r)
        W[a:b] += prof
    # 자차: 차선 안에서 흔들림 (OU 헤딩 + 중앙 복귀)
    psi = np.zeros(T); d = np.zeros(T); d[0] = rng.uniform(-0.3, 0.3)
    for t in range(1, T):
        psi[t] = psi[t - 1] * np.exp(-DT / 2.0) + rng.normal(0, 0.012) - 0.08 * d[t - 1] * DT
        d[t] = d[t - 1] + v * DT * psi[t]
    # 사건
    q_ep = rng.choice(['good', 'medium', 'poor'], p=[0.55, 0.3, 0.15])
    ev = {}
    ev['dropL'] = mask(T, segments(rng, T, 1.0, (0.4, 8)))
    ev['dropR'] = mask(T, segments(rng, T, 1.0, (0.4, 8)))
    ev['dropB'] = mask(T, segments(rng, T, 1.2, (0.4, 12)))
    ev['wornL'] = mask(T, segments(rng, T, 0.8, (2, 10)))
    ev['wornR'] = mask(T, segments(rng, T, 0.8, (2, 10)))
    ev['outL'] = mask(T, segments(rng, T, 1.0, (0.2, 0.6)))
    ev['outR'] = mask(T, segments(rng, T, 1.0, (0.2, 0.6)))
    ev['fake'] = mask(T, segments(rng, T, 1.5, (0.2, 2)))
    ev['wchg'] = mask(T, wseg)
    for k in ev: ev[k][:30] = False                            # 처음 6 s 는 깨끗하게 (상태기 안정)
    outsign = {'L': rng.choice([-1, 1]), 'R': rng.choice([-1, 1])}
    outmag = {'L': rng.uniform(0.6, 1.5), 'R': rng.uniform(0.6, 1.5)}
    fake_off = rng.uniform(-1.2, 1.2)
    rows = []; truth = []
    for t in range(T):
        base = np.array([-d[t], -psi[t], kap[t] / 2, dkap[t] / 6])   # 자차 기준 중앙선 y(x) = a0 + a1 x + a2 x^2 + a3 x^3 (왼쪽 +)
        cands = []
        for side, sg in (('L', 1), ('R', -1)):
            if ev['drop' + side][t] or ev['dropB'][t]: continue
            q = 'poor' if ev['worn' + side][t] else q_ep
            Q = QUAL[q]
            if rng.random() > Q['pdet']: continue
            p = base.copy(); p[0] += sg * W[t] / 2
            p += [rng.normal(0, Q['s0']), rng.normal(0, Q['s1']), rng.normal(0, Q['s2']), 0.0]
            if ev['out' + side][t]: p[0] += outsign[side] * outmag[side]
            xr = [rng.uniform(*Q['xr0']), min(7.0, rng.uniform(6.5, 7.3))]
            conf = float(np.clip(rng.normal(Q['cm'], Q['cs']), 0.05, 0.34))
            cands.append((p, xr, conf))
        if ev['fake'][t]:                                      # 노면 표시·그림자 등 가짜 선 (차로 안)
            p = base.copy(); p[0] += fake_off + rng.normal(0, 0.05); p[1] += rng.normal(0, 0.05)
            cands.append((p, [rng.uniform(3.5, 5.0), rng.uniform(5.5, 7.0)], float(rng.uniform(0.08, 0.28))))
        rng.shuffle(cands)
        rows.append(cands)
        c = lambda x: base[0] + base[1] * x + base[2] * x * x + base[3] * x ** 3
        truth.append(dict(c35=c(3.5), c5=c(5.0), c7=c(7.0), W=W[t], kap=kap[t], v=v, q=q_ep,
                          **{k: int(ev[k][t]) for k in ev}))
    return rows, truth


def main():
    out = sys.argv[1]; NE = int(sys.argv[2]) if len(sys.argv) > 2 else 300; seed = int(sys.argv[3]) if len(sys.argv) > 3 else 1
    os.makedirs(out, exist_ok=True); rng = np.random.default_rng(seed); T = 400
    hdr = ['frame', 'n_cand'] + [f'p{k}_{j}' for k in range(8) for j in range(4)] + \
          [f'xr{k}_{m}' for k in range(8) for m in ('min', 'max')] + [f'conf{k}' for k in range(8)]
    fc = open(os.path.join(out, 'cand.csv'), 'w'); fc.write(','.join(hdr) + '\n')
    ft = None
    for e in range(NE):
        rows, truth = episode(rng, T)
        for t, (cands, tr) in enumerate(zip(rows, truth)):
            fr = 100000 + e * 1000 + t
            P = np.zeros((8, 4)); X = np.zeros((8, 2)); C = np.zeros(8)
            for k, (p, xr, cf) in enumerate(cands[:8]): P[k] = p; X[k] = xr; C[k] = cf
            fc.write(','.join([str(fr), str(min(8, len(cands)))] + ['%.9g' % x for x in P.ravel()] +
                              ['%.4g' % x for x in X.ravel()] + ['%.4g' % x for x in C]) + '\n')
            tr = dict(frame=fr, ep=e, t=t, **tr)
            if ft is None: ft = open(os.path.join(out, 'truth.csv'), 'w'); ft.write(','.join(tr) + '\n')
            ft.write(','.join(str(x) for x in tr.values()) + '\n')
    fc.close(); ft.close(); print('에피소드', NE, '프레임', NE * T, '->', out)


if __name__ == '__main__':
    main()
