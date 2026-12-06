"""ROS2 생성 코드(lane_std_core · lane_post_entry)를 ctypes 로 부르는 얇은 모듈 + 차선 후보 읽기.
라이브러리가 없으면 core/build.sh 로 만든다 (ROS2 작업공간 원본은 건드리지 않음).
"""
import ctypes, os, subprocess
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
NAN = float('nan')
POST_FIELDS = (['left%d' % i for i in range(4)] + ['right%d' % i for i in range(4)] +
               ['statusL', 'statusR', 'scoreL', 'scoreR', 'dt'] + ['center%d' % i for i in range(4)] +
               ['centerState', 'centerScore', 'centerValid'] + ['path%d' % i for i in range(4)] + ['pathRaw%d' % i for i in range(4)] +
               ['pathState', 'pathAge', 'pathXMax', 'pathValid', 'pathCat', 'slewed', 'c0lim', 'status'])


def _load(name):
    p = os.path.join(HERE, name)
    if not os.path.exists(p): subprocess.run(['bash', os.path.join(HERE, 'build.sh')], check=True)
    return ctypes.CDLL(p, mode=ctypes.RTLD_LOCAL)


_D = ctypes.POINTER(ctypes.c_double)
_ptr = lambda a: a.ctypes.data_as(_D)


class Core:
    """스테이트머신 + 후처리 한 묶음 (상태는 C++ 안의 static → 프로세스에 하나)."""
    def __init__(s):
        s.std = _load('libstd.so'); s.post = _load('libpost.so')
        d = ctypes.c_double
        s.std.std_step.argtypes = [d, d, _D, _D, _D, d, d, d, _D]
        s.post.post_step.argtypes = [d, d, d, d, _D, _D, d, d, d, ctypes.c_int, _D]
        s.o_std = np.zeros(13); s.o_post = np.zeros(64); s.reset()

    def reset(s):
        s.std.std_reset(); s.post.post_reset(); s.first_post = True

    def std_step(s, frame, cands, dt=NAN, speed=NAN, yaw_deg=NAN):
        """cands: [(p[4], xr[2], conf)] 왼쪽→오른쪽 아니어도 됨(생성 코드 입력 그대로). 반환 dict 또는 None(valid=false)."""
        P = np.zeros(32); XR = np.zeros(16); C = np.zeros(8); n = min(8, len(cands))
        for k in range(n):
            p, xr, cf = cands[k]
            for j in range(4): P[j * 8 + k] = p[j]          # 열 우선 8x4 (lane_state_node 와 같음)
            XR[k], XR[8 + k] = xr; C[k] = cf
        s.std.std_step(float(frame), float(n), _ptr(P), _ptr(XR), _ptr(C), dt, speed, yaw_deg, _ptr(s.o_std))
        o = s.o_std
        if o[0] == 0: return None
        return dict(frame=int(o[1]), srcL=int(o[2]), srcR=int(o[3]), tl=o[4:8].copy(), tr=o[8:12].copy(), W=float(o[12]))

    def post_step(s, st, dt=NAN, speed=NAN, yaw_rate=NAN):
        s.post.post_step(float(st['frame']), dt, float(st['srcL']), float(st['srcR']), _ptr(st['tl']), _ptr(st['tr']), st['W'], speed, yaw_rate,
                         int(s.first_post), _ptr(s.o_post))
        s.first_post = False
        return dict(zip(POST_FIELDS, s.o_post[:len(POST_FIELDS)].tolist()))


def load_candidates(path):
    """lane_poly.csv (lane_bev_fit 결과) → {frame: [(p, xr, conf), ...]}  파일 행 순서 그대로."""
    d = pd.read_csv(path); out = {}
    for r in d.itertuples(index=False):
        out.setdefault(int(r.frame), []).append((np.array([r.a0, r.a1, r.a2, r.a3], float), (float(r.x_min), float(r.x_max)), float(r.conf)))
    return out


class Cand:
    """후보 생성 lane_cand (확률맵 384x672, 0~1 → 후보 최대 8개, 차량 좌표)."""
    def __init__(s, cam_h=1.2, pitch=2.4):
        s.lib = _load('libcand.so'); d = ctypes.c_double
        s.lib.cand_step.argtypes = [_D, d, _D, _D, _D]; s.lib.cand_step.restype = d
        s.lib.cand_set_camera.argtypes = [d, d]; s.lib.cand_set_camera(cam_h, pitch)
        s.P = np.zeros(32); s.XR = np.zeros(16); s.C = np.zeros(8)

    def step(s, prob, frame):
        pc = np.asfortranarray(prob, dtype=np.float64).ravel(order='F')       # 열 우선 (lane_cand_node 와 같음)
        n = int(s.lib.cand_step(_ptr(pc), float(frame), _ptr(s.P), _ptr(s.XR), _ptr(s.C)))
        return [(np.array([s.P[j * 8 + k] for j in range(4)]), (s.XR[k], s.XR[8 + k]), s.C[k]) for k in range(n)]


def prob_png(path):
    import cv2
    return cv2.imread(path, cv2.IMREAD_UNCHANGED).astype(np.float64) / 65535.0     # ayolom_chip_run.m: uint16(prob*65535)
