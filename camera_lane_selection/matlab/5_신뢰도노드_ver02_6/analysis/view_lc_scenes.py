"""x0 에 따라 차선 변경 판정이 갈리는 장면을 표준영상으로 보는 화면 (실제 차선 변경이 있었는지 눈으로 확인용).

x0_sweep.m 을 먼저 실행해야 함 (결과/x0_sweep_cache).
조작: 스페이스 재생/정지 · ←→ (또는 a d) 1프레임 · ↑↓ (또는 w s) 이전/다음 장면 · 1~9 장면 선택 · q 닫기
"""
import os
import sys

import cv2
import numpy as np
import scipy.io as sio
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
VDIR = r'C:\camera_ai\표준영상'
VIDEOS = [(100, '표준데이터_20261204_0801_교내1바퀴_1of2_000100-003750_5fps.mp4'),
          (3751, '표준데이터_20261204_0801_교내1바퀴_2of2_003751-007400_5fps.mp4')]
# (이름, 첫 프레임, 끝 프레임)
SCENES = [('742 부근', 717, 767), ('779 부근', 755, 810), ('1029 부근', 1004, 1055),
          ('4244 부근', 4219, 4275), ('5065 부근', 5040, 5090),
          ('301 부근', 274, 328), ('4718 부근', 4691, 4745), ('4929 부근', 4902, 4956),
          ('5689 부근', 5662, 5716), ('5863 부근', 5836, 5890), ('6173 부근', 6146, 6200)]
X0 = [1.0, 3.5, 4.2]
STATE = {1: ('Good', (60, 220, 60)), 2: ('Normal', (255, 190, 0)), 3: ('Bad', (255, 80, 80))}
ZOOM = 2


def load_results():
    frame = np.genfromtxt(os.path.join(HERE, '..', 'out', 'inputs.csv'), delimiter=',', names=True,
                          encoding='utf-8-sig')['frame'].astype(int)
    out = {}
    for x in X0:
        r = sio.loadmat(os.path.join(HERE, '결과', 'x0_sweep_cache', 'x0_%03d.mat' % round(x * 10)))['R'].ravel()
        state = np.asarray(r[5]).ravel().astype(int)
        lc = frame[np.asarray(r[8]).ravel() == 8]          # 전이 8 = G1 (차선 변경)
        out[x] = (dict(zip(frame, state)), [int(f) for f in lc])
    return out


def read_scene(first, last):
    start, name = [v for v in VIDEOS if v[0] <= first][-1]
    cap = cv2.VideoCapture(os.path.join(VDIR, name))
    if not cap.isOpened():          # 한글 경로를 못 여는 빌드 대비
        sys.exit('영상을 열 수 없음: ' + name)
    cap.set(cv2.CAP_PROP_POS_FRAMES, first - start)
    frames = []
    for _ in range(first, last + 1):
        ok, img = cap.read()
        if not ok:
            break
        frames.append(cv2.resize(img, None, fx=ZOOM, fy=ZOOM, interpolation=cv2.INTER_LINEAR))
    cap.release()
    return frames


def font(size, bold=False):
    return ImageFont.truetype(r'C:\Windows\Fonts\%s' % ('malgunbd.ttf' if bold else 'malgun.ttf'), size)


def draw(img, res, scene, i, playing):
    name, first, last = SCENES[scene]
    no = first + i
    h, w = img.shape[:2]
    canvas = np.zeros((h + 170, w, 3), np.uint8)
    canvas[:h] = img
    pic = Image.fromarray(cv2.cvtColor(canvas, cv2.COLOR_BGR2RGB))
    d = ImageDraw.Draw(pic)
    d.text((12, h + 8), '장면 %d/%d  %s     프레임 %d  (%d~%d)   %s' % (
        scene + 1, len(SCENES), name, no, first, last, '재생 중' if playing else '정지'),
        font=font(22, True), fill=(255, 255, 255))
    for k, x in enumerate(X0):
        state, lc = res[x]
        y = h + 44 + 30 * k
        label, color = STATE.get(state.get(no, 0), ('-', (160, 160, 160)))
        d.text((12, y), 'x0 %.1f m%s' % (x, ' (지금)' if x == 3.5 else ''), font=font(20), fill=(220, 220, 220))
        d.text((190, y), label, font=font(20, True), fill=color)
        inside = [f for f in lc if first <= f <= last]
        done = [f for f in inside if f <= no]
        if done:
            d.text((300, y), '차선 변경 판정 (프레임 %s)' % ', '.join(map(str, done)), font=font(20, True),
                   fill=(255, 255, 0))
        elif not inside:
            d.text((300, y), '이 장면에서 차선 변경 판정 없음', font=font(18), fill=(130, 130, 130))
    d.text((12, h + 140), '스페이스 재생/정지 · ←→ 1프레임 · ↑↓ 장면 이동 · 1~9 장면 선택 · q 닫기',
           font=font(16), fill=(150, 150, 150))
    return cv2.cvtColor(np.asarray(pic), cv2.COLOR_RGB2BGR)


def main():
    res = load_results()
    if len(sys.argv) > 2 and sys.argv[1] == '--shot':          # 화면 한 장만 저장 (확인용)
        frames = read_scene(*SCENES[3][1:])
        ok, buf = cv2.imencode('.png', draw(frames[29], res, 3, 29, False))
        buf.tofile(sys.argv[2])
        return
    win = 'lane change scenes'
    cv2.namedWindow(win, cv2.WINDOW_NORMAL | cv2.WINDOW_KEEPRATIO)
    cv2.resizeWindow(win, 1120, 782)
    cv2.moveWindow(win, 40, 20)
    cv2.setWindowProperty(win, cv2.WND_PROP_TOPMOST, 1)
    scene = int(sys.argv[1]) - 1 if len(sys.argv) > 1 else 0      # 인자: 처음 보여 줄 장면 번호
    i, playing, cache = 0, True, {}
    while True:
        if scene not in cache:
            cache[scene] = read_scene(*SCENES[scene][1:])
        frames = cache[scene]
        cv2.imshow(win, draw(frames[i], res, scene, i, playing))
        key = cv2.waitKeyEx(200 if playing else 50)            # 5 fps = 실제 속도
        if key in (ord('q'), 27) or cv2.getWindowProperty(win, cv2.WND_PROP_VISIBLE) < 1:
            break
        if key == ord(' '):
            playing = not playing
        elif key in (2424832, ord('a')):
            playing, i = False, max(i - 1, 0)
        elif key in (2555904, ord('d')):
            playing, i = False, min(i + 1, len(frames) - 1)
        elif key in (2490368, ord('w')):
            scene, i = (scene - 1) % len(SCENES), 0
        elif key in (2621440, ord('s')):
            scene, i = (scene + 1) % len(SCENES), 0
        elif ord('1') <= key <= ord('9'):
            scene, i = key - ord('1'), 0
        elif playing:
            i = (i + 1) % len(frames)                          # 장면 안에서 반복
    cv2.destroyAllWindows()


if __name__ == '__main__':
    main()
