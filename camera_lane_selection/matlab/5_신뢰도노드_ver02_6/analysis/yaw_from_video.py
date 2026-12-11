# -*- coding: utf-8 -*-
"""표준영상에서 요레이트(deg/s, 왼쪽 회전 +)를 추정한다. 차선 검출 결과는 쓰지 않는다.

지평선 위쪽(먼 풍경)의 특징점을 프레임 사이에 따라가고, 가로 이동량을
    du = f * (1 + (x/f)^2) * 회전각  +  s * x      (x = u - 주점, s = 전진에 따른 확대)
로 놓아 이상치에 둔감하게 맞춘다.  결과: 결과/yaw_video.csv (frame, yaw_deg_s, n_pts, resid_px)
"""
import csv
import os
import cv2
import numpy as np

F, CU, FPS = 516.9537, 331.5627, 5.0
ROI_TOP, ROI_BOT = 40, 188                      # 지평선(v 약 186) 위쪽
VDIR = r'C:\camera_ai\표준영상'
PARTS = [('표준데이터_20261204_0801_교내1바퀴_1of2_000100-003750_5fps.mp4', 100),
         ('표준데이터_20261204_0801_교내1바퀴_2of2_003751-007400_5fps.mp4', 3751)]
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '결과', 'yaw_video.csv')


def solve(x, du):
    """du = a * f(1+(x/f)^2) + s * x 를 IRLS(Cauchy)로 맞춘다. 반환: a(rad/프레임), 잔차 중앙값(px)"""
    A = np.stack([F * (1 + (x / F) ** 2), x], 1)
    a0 = np.median(du / A[:, 0])
    p = np.array([a0, 0.0])
    for _ in range(20):
        r = du - A @ p
        w = 1.0 / (1.0 + (r / 1.0) ** 2)
        Aw = A * w[:, None]
        p = np.linalg.solve(Aw.T @ A + np.diag([1e-9, 1e-9]), Aw.T @ du)
    return p[0], float(np.median(np.abs(du - A @ p)))


def main():
    lk = dict(winSize=(21, 21), maxLevel=3,
              criteria=(cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 30, 0.01))
    clahe = cv2.createCLAHE(clipLimit=3.0, tileGridSize=(8, 4))     # 안개 대비 보정
    rows, prev = [], None
    for name, first in PARTS:
        cap = cv2.VideoCapture(os.path.join(VDIR, name))
        assert cap.isOpened(), name
        k = 0
        while True:
            ok, img = cap.read()
            if not ok:
                break
            g = clahe.apply(cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)[ROI_TOP:ROI_BOT])
            yaw, n, res = float('nan'), 0, float('nan')
            if prev is not None:
                p0 = cv2.goodFeaturesToTrack(prev, 400, 0.005, 6)
                if p0 is not None:
                    p1, s1, _ = cv2.calcOpticalFlowPyrLK(prev, g, p0, None, **lk)
                    pb, s2, _ = cv2.calcOpticalFlowPyrLK(g, prev, p1, None, **lk)
                    good = (s1[:, 0] == 1) & (s2[:, 0] == 1) & (np.linalg.norm((p0 - pb)[:, 0], axis=1) < 0.7)
                    n = int(good.sum())
                    if n >= 12:
                        x = p0[good, 0, 0].astype(float) - CU
                        du = (p1[good, 0, 0] - p0[good, 0, 0]).astype(float)
                        a, res = solve(x, du)
                        yaw = float(np.degrees(a) * FPS)
            rows.append((first + k, yaw, n, res))
            prev, k = g, k + 1
        cap.release()
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, 'w', newline='') as f:
        w = csv.writer(f)
        w.writerow(['frame', 'yaw_deg_s', 'n_pts', 'resid_px'])
        w.writerows(rows)
    y = np.array([r[1] for r in rows])
    n = np.array([r[2] for r in rows])
    print('frames', len(rows), 'nan', int(np.isnan(y).sum()))
    print('points median', np.median(n), '5pct', np.percentile(n, 5))
    print('resid median px', np.nanmedian([r[3] for r in rows]))
    print('abs yaw pct 50/90/99/max', np.nanpercentile(np.abs(y), [50, 90, 99, 100]).round(2))
    print('total turn deg', round(float(np.nansum(y) / FPS), 1))


if __name__ == '__main__':
    main()
