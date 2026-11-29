"""debug 화면용 v18 주행 가능 영역 표시 (옵션 --v18-region on 일 때만 쓰인다).

차선 확률맵 P(384x672, sigmoid(lane[1]-lane[0])) → LaneExtractor → RegionPipeline → render 로 debug 프레임에 영역·박스·거리 눈금·탑뷰 창을 그린다.
v18 포팅 코드(T7 20261103_주행가능영역_v18_ReLU_실테스트용/python_port)는 --v18-dir 로 받은 폴더에서 불러온다 (저장소에 복사하지 않음).
카메라 값: fx, fy, cx, cy 는 장치 교정에서 읽고, 설치 높이·피치는 반드시 CLI 로 받는다 (기본값 없음, iPhone 가정값을 조용히 쓰지 않는다).
단계별 시간(추출·영역·그리기·표시)은 v18_log.csv 로 따로 남기며 post_ms 에는 섞지 않는다.

RegionPipeline(cam) 에 Cam 을 넘긴다 (T7 python_port/region_v18.py 2026-11-03 확인). Cam 의 CX·CY 는 MATLAB 식 1기준 픽셀이라 장치의 0기준 값과 약 1 px 차이가 날 수 있다.
"""
import csv
import sys
import time
from pathlib import Path

import numpy as np

COLS = ["seq", "depth_seq", "depth_seq_diff", "depth_used", "extract_ms", "region_ms", "render_ms", "show_ms", "total_ms", "status", "n_boxes", "p_save_ms"]


def lane_probability(lane_logits):
    """lane 출력 (1,2,H,W) 로짓 → P = sigmoid(lane[1]-lane[0]) (H,W) float32."""
    a = np.asarray(lane_logits, np.float32)[0]
    return (1.0 / (1.0 + np.exp(-(a[1] - a[0])))).astype(np.float32)


def read_intrinsics(device, dai, w, h):
    """깊이에 쓰는 보정(공장 보정 우선)에서 CAM_A 내부 파라미터를 읽는다. 반환: (fx, fy, cx, cy, 출처)."""
    last = None
    for name in ("readFactoryCalibration", "readCalibration"):
        try:
            m = getattr(device, name)().getCameraIntrinsics(dai.CameraBoardSocket.CAM_A, w, h)
            return float(m[0][0]), float(m[1][1]), float(m[0][2]), float(m[1][2]), name
        except Exception as e:      # noqa: BLE001
            last = e
    raise RuntimeError(f"카메라 내부 파라미터를 읽지 못했다: {last}")


class V18Overlay:
    def __init__(self, v18_dir, out_dir, w, h, intr, cam_height_m, pitch_deg, window=True):
        d = Path(v18_dir).expanduser().resolve()
        for sub in (d, d / "lane_deps"):
            if str(sub) not in sys.path:
                sys.path.insert(0, str(sub))
        sys.dont_write_bytecode = True       # T7 폴더에 __pycache__ 를 만들지 않는다
        from region_v18 import RegionPipeline, render, Cam          # noqa: E402
        from lane_extract_v18 import LaneExtractor                  # noqa: E402
        self._render = render
        self.w, self.h = w, h
        fx, fy, cx, cy, src = intr
        self.cam_note = f"fx={fx:.1f} fy={fy:.1f} cx={cx:.1f} cy={cy:.1f} ({src}) 높이 {cam_height_m} m 피치 {pitch_deg}°"
        cam = Cam(w, h, fx=fx, fy=fy, CX=cx, CY=cy, camH=cam_height_m, pitch_deg=pitch_deg)
        self.pipe = self._build_pipe(RegionPipeline, cam)
        self.ext = LaneExtractor(None)
        self.window = window
        self.last_depth, self.last_depth_seq = None, None
        self.p_dir = Path(out_dir) / "lane_conf"     # 프레임별 P (float16 비압축 npy, r6 lane_conf 와 같은 형식)
        self.p_dir.mkdir(parents=True, exist_ok=True)
        self._f = open(Path(out_dir) / "v18_log.csv", "w", newline="")
        self._w = csv.writer(self._f)
        self._w.writerow(COLS)

    @staticmethod
    def _build_pipe(RegionPipeline, cam):
        return RegionPipeline(cam)

    def process(self, seq, P, frame_bgr, dets, depth_msgs):
        """frame_bgr: 672x384 BGR. dets: [(cls, conf, x1, y1, x2, y2)] 0~1 정규화. 반환: 그려진 프레임."""
        import cv2
        import postprocess as base
        t_p = time.perf_counter()       # P 저장은 t0 앞: extract_ms·total_ms 에 섞지 않는다
        np.save(self.p_dir / f"seq{seq:06d}.npy", P.astype(np.float16))
        p_save_ms = (time.perf_counter() - t_p) * 1000
        t0 = time.perf_counter()
        if depth_msgs:
            self.last_depth, self.last_depth_seq = depth_msgs[-1].getFrame(), depth_msgs[-1].getSequenceNum()
        depth = self.last_depth
        dl = [(base.NAMES[c], cf, x1 * self.w, y1 * self.h, x2 * self.w, y2 * self.h) for c, cf, x1, y1, x2, y2 in dets]
        rows, _yh = self.ext.step(P, frame_bgr)
        t1 = time.perf_counter()
        res = self.pipe.step(rows, dl, depth)
        t2 = time.perf_counter()
        out = self._render(frame_bgr, res, self.pipe, t_sec=seq / 5.0, dets_all=dl)
        t3 = time.perf_counter()
        show = 0.0
        if self.window:
            try:
                cv2.imshow("v18 region", out)
                cv2.waitKey(1)
            except cv2.error as e:
                print("경고: debug 창을 못 띄워 표시를 끈다 (--no-window 와 같음):", str(e)[:80])
                self.window = False
            show = (time.perf_counter() - t3) * 1000
        dseq = "" if self.last_depth_seq is None else self.last_depth_seq
        self._w.writerow([seq, dseq, "" if dseq == "" else seq - dseq, int(depth is not None), round((t1 - t0) * 1000, 2), round((t2 - t1) * 1000, 2),
                          round((t3 - t2) * 1000, 2), round(show, 2), round((time.perf_counter() - t0) * 1000, 2), res.get("status", ""), len(res.get("boxes", [])), round(p_save_ms, 2)])
        return out

    def close(self):
        self._f.close()
        if self.window:
            import cv2
            cv2.destroyAllWindows()
