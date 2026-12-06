#!/usr/bin/env python3
"""RGB → 추론 → 후보(lane_cand) → T7 상태기(lane_std_core) → 후처리(lane_post_entry) → 신뢰도.
후보·상태기·후처리는 실차 노드와 같은 생성 C++ (lib/*.so, ctypes). 추론은 PC (OpenVINO, 실차 INFER=p 와 같은 ONNX·전후처리).
칩 추론은 이 파일에서 하지 않는다 (칩 실행은 사용자 '시작' 뒤 별도 스크립트, GO=시작 가드)."""
import os, sys, ctypes as C, numpy as np, pandas as pd, cv2

H = os.path.dirname(os.path.abspath(__file__))
ONNX = os.path.expanduser('~/models/a_yolom_n_cam01_ft1_672x384_lane_deliver/a_yolom_n_cam01_ft1_672x384_lane_only_672x384.onnx')
RGB_DIR = os.path.expanduser('~/Desktop/ayolom_matlab/RGB')          # 표준 데이터 002502~007007.png (영상 프레임 번호와 같음)
D = C.POINTER(C.c_double); F = C.POINTER(C.c_float)
_cand = C.CDLL(os.path.join(H, 'lib/libcand.so')); _std = C.CDLL(os.path.join(H, 'lib/libstd.so')); _post = C.CDLL(os.path.join(H, 'lib/libpost.so'))
_cand.c_cand.restype = C.c_int; _cand.c_cand.argtypes = [F, C.c_double, D, D, D]
_cand.c_cand_set_camera.argtypes = [C.c_double, C.c_double]
_std.c_std.argtypes = [C.c_double, C.c_double, D, D, D, D]
_post.c_post.argtypes = [C.c_double, C.c_double, C.c_double, D, D, C.c_double, D]
POST_COLS = ['left0', 'left1', 'left2', 'left3', 'right0', 'right1', 'right2', 'right3', 'status_l', 'status_r', 'score_l', 'score_r',
             'center0', 'center1', 'center2', 'center3', 'center_state', 'center_score', 'path0', 'path1', 'path2', 'path3',
             'path_state', 'path_age', 'path_valid', 'path_cat', 'slewed', 'c0lim', 'status']
ptr = lambda a: a.ctypes.data_as(D)


def set_camera(h=1.2, pitch=2.4):
    _cand.c_cand_set_camera(h, pitch)


set_camera()


class Infer:
    """PC 추론. run(bgr 672x384) → 확률맵 (384,672) float32 0~1 (칩과 같이 uint16 반올림 뒤 /65535)."""
    def __init__(s, threads=0):
        sys.path.insert(0, os.path.expanduser('~/Desktop/ayolom_result/python')); import pc_infer
        s.run_logit, s.desc = pc_infer.make_runner(ONNX, 'openvino', threads)

    def __call__(s, bgr):
        if bgr.shape[:2] != (384, 672): bgr = cv2.resize(bgr, (672, 384))
        lane = s.run_logit(bgr); d = lane[1] - lane[0]
        p16 = np.round(1.0 / (1.0 + np.exp(-np.clip(d, -50, 50))) * 65535).astype(np.uint16)
        return p16.astype(np.float32) / 65535.0


class Chain:
    """후보 → T7 → 후처리 (프레임 순서대로 step). reset() 은 상태기·후처리를 처음 상태로."""
    def __init__(s): s.reset()

    def reset(s):
        _std.c_std_reset(); _post.c_post_reset()

    def cand(s, prob, frame):
        p = np.zeros(32); xr = np.zeros(16); cf = np.zeros(8)
        n = _cand.c_cand(np.ascontiguousarray(prob, np.float32).ctypes.data_as(F), float(frame), ptr(p), ptr(xr), ptr(cf))
        return n, p, xr, cf

    def step_cand(s, frame, n, p, xr, cf):
        o = np.zeros(13); _std.c_std(float(frame), float(n), ptr(np.ascontiguousarray(p, float)), ptr(np.ascontiguousarray(xr, float)), ptr(np.ascontiguousarray(cf, float)), ptr(o))
        rec = dict(frame=frame, n_cand=n, valid=int(o[0]), srcL=o[2], srcR=o[3], **{f'tl{i}': o[4 + i] for i in range(4)}, **{f'tr{i}': o[8 + i] for i in range(4)}, W=o[12])
        for k in range(8):
            for j in range(4): rec[f'p{k}_{j}'] = p[k * 4 + j]
            rec[f'xr{k}_min'] = xr[k * 2]; rec[f'xr{k}_max'] = xr[k * 2 + 1]; rec[f'conf{k}'] = cf[k]
        if o[0] > 0.5:
            q = np.zeros(31); tl = np.array(o[4:8]); tr = np.array(o[8:12])
            _post.c_post(float(frame), o[2], o[3], ptr(tl), ptr(tr), o[12], ptr(q))
            rec.update(dict(zip(POST_COLS, q)))
        else:
            rec.update({k: np.nan for k in POST_COLS})
        return rec

    def step(s, prob, frame):
        return s.step_cand(frame, *s.cand(prob, frame))


def to_tables(recs):
    """레코드 → (cand, state, post) DataFrame (features.build 입력 형식)."""
    df = pd.DataFrame(recs)
    import re
    cand = df[['frame', 'n_cand'] + [c for c in df.columns if re.fullmatch(r'p\d_\d|xr\d_(min|max)|conf\d', c)]].copy()
    post = df[['frame', 'valid'] + POST_COLS].copy()
    state = df[['frame', 'valid', 'srcL', 'srcR', 'tl0', 'tl1', 'tl2', 'tl3', 'tr0', 'tr1', 'tr2', 'tr3', 'W']].copy()
    return cand, state, post


def rgb(frame):
    return cv2.imread(os.path.join(RGB_DIR, f'{frame:06d}.png'))
