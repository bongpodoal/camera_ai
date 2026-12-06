# v6 스테이트머신(검사 끔)이 원래 생성 코드와 같은 출력인지, 검사 켬일 때 몇 번 고치는지 확인
import sys, os, ctypes, numpy as np
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(H, '..', 'core'))
import lane_core as lc
z = np.load(os.path.join(H, '..', 'core', 'cand_2502-7000_h0.98_p2.4.npz'), allow_pickle=True); cands = list(z['c'])
def run(lib, on=None):
    c = lc.Core(); c.std = ctypes.CDLL(lib, mode=ctypes.RTLD_LOCAL); d = ctypes.c_double
    c.std.std_step.argtypes = [d, d, lc._D, lc._D, lc._D, d, d, d, lc._D]
    if on is not None: c.std.std_set_idcheck(on)
    c.reset(); out = []; fix = []
    for i, cc in enumerate(cands):
        st = c.std_step(2502 + i, cc)
        if st: out.append(np.r_[st['srcL'], st['srcR'], st['tl'], st['tr'], st['W']])
        if on is not None: fix.append(c.std.std_get_idfix())
    return np.array(out), fix
a, _ = run(os.path.join(H, '..', 'core', 'libstd.so'))
b, _ = run(os.path.join(H, 'libstd_v6.so'), 0)
print('검사 끔 = 원래 코드:', a.shape == b.shape and np.array_equal(np.nan_to_num(a, nan=1e9), np.nan_to_num(b, nan=1e9)))
c_, fx = run(os.path.join(H, 'libstd_v6.so'), 1)
print('검사 켬: 고친 프레임', int(np.sum(np.array(fx) > 0)), '· 출력 다른 프레임', int(np.sum(np.any(np.nan_to_num(a, nan=1e9) != np.nan_to_num(c_, nan=1e9), axis=1))))
print('고친 프레임 번호:', [2502 + i for i, v in enumerate(fx) if v][:40])
if len(sys.argv) > 1:
    A, C = a, c_
    for f in range(int(sys.argv[1]), int(sys.argv[2])):
        i = f - 2502
        print(f, 'src', A[i,0:2].astype(int), C[i,0:2].astype(int), 'L0 %.2f→%.2f R0 %.2f→%.2f W %.2f→%.2f' % (A[i,2], C[i,2], A[i,6], C[i,6], A[i,10], C[i,10]), 'fix', fx[i], 'cands', ' '.join('%.2f' % p[0] for p, _, _ in cands[i]))
    d = np.abs(A[:, [2, 6]] - C[:, [2, 6]]); print('C0 차이 >0.05 m 프레임', int(np.sum(np.nanmax(d, 1) > 0.05)), '· >0.3 m', int(np.sum(np.nanmax(d, 1) > 0.3)), '· NaN 다름', int(np.sum(np.isnan(A[:, 2]) != np.isnan(C[:, 2]))))
