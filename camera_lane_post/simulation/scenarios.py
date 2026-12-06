#!/usr/bin/env python3
"""RGB 상황 시나리오 (Good·Normal·Bad 설계 의도별 50개 이상). 표준 데이터 RGB 에 영상 변형을 넣어 실제 추론·후처리 체인으로 돌린다.
시나리오 = 기준 구간(앞 25장 원본 → 변형 최대 30장(dur) → 나머지·뒤 15장 원본으로 회복) + 변형 종류·세기.
'기대' 는 설계 의도: Good = 이 정도는 버텨야 함 · Normal = 한쪽·중간 정도 나빠짐 · Bad = 양쪽 상실·심각·예기치 못한 고장.
사용: python3 scenarios.py [--list]"""
import sys, numpy as np, cv2

LEAD, PERT, TAIL = 25, 30, 15


# ---------------- 영상 한 장 변형 (img BGR uint8 672x384, rng, prob = 원본 추론 확률맵(필요할 때))
def clip8(x): return np.clip(x, 0, 255).astype(np.uint8)
def bright(img, a): return clip8(img.astype(np.float32) * a)
def contrast(img, a): m = img.mean(); return clip8((img.astype(np.float32) - m) * a + m)
def gamma(img, g): return clip8(255 * (img / 255.0) ** g)
def noise(img, s, rng): return clip8(img + rng.normal(0, s, img.shape))
def jpeg(img, q): return cv2.imdecode(cv2.imencode('.jpg', img, [cv2.IMWRITE_JPEG_QUALITY, int(q)])[1], 1)
def blur(img, k): k = int(k) | 1; return cv2.GaussianBlur(img, (k, k), 0)
def mblur(img, k):
    k = int(k); ker = np.zeros((k, k), np.float32); ker[k // 2, :] = 1.0 / k; return cv2.filter2D(img, -1, ker)
def sat(img, a):
    h = cv2.cvtColor(img, cv2.COLOR_BGR2HSV).astype(np.float32); h[..., 1] *= a; return cv2.cvtColor(clip8(h), cv2.COLOR_HSV2BGR)
def tint(img, b, g, r): return clip8(img.astype(np.float32) * np.array([b, g, r], np.float32))
def shift(img, dx, dy): return cv2.warpAffine(img, np.float32([[1, 0, dx], [0, 1, dy]]), (672, 384), borderMode=cv2.BORDER_REPLICATE)
def rotate(img, deg): return cv2.warpAffine(img, cv2.getRotationMatrix2D((336, 192), deg, 1.0), (672, 384), borderMode=cv2.BORDER_REPLICATE)
def zoom(img, z): return cv2.warpAffine(img, cv2.getRotationMatrix2D((336, 192), 0, z), (672, 384), borderMode=cv2.BORDER_REPLICATE)
def fog(img, a): return clip8(img.astype(np.float32) * (1 - a) + 200 * a)
def vignette(img, a):
    y, x = np.mgrid[0:384, 0:672]; r = np.sqrt(((x - 336) / 336) ** 2 + ((y - 192) / 192) ** 2) / 1.414
    return clip8(img * (1 - a * r ** 2)[..., None])
def box(img, x0, y0, x1, y1, color=(0, 0, 0)):
    o = img.copy(); cv2.rectangle(o, (int(x0 * 672), int(y0 * 384)), (int(x1 * 672), int(y1 * 384)), color, -1); return o
def glare(img, cx, cy, r, a):
    y, x = np.mgrid[0:384, 0:672]; m = np.exp(-(((x - cx * 672) ** 2 + (y - cy * 384) ** 2) / (2 * (r * 672) ** 2)))
    return clip8(img + 255 * a * m[..., None])
def shadow_band(img, x0, x1, a, slant=0.0):
    y, x = np.mgrid[0:384, 0:672]; xs = x + slant * (y - 192)
    m = ((xs >= x0 * 672) & (xs < x1 * 672)).astype(np.float32); m = cv2.GaussianBlur(m, (21, 21), 0)
    return clip8(img * (1 - a * m)[..., None])
def rain(img, n, rng, a=0.6, L=25):
    o = img.copy()
    for _ in range(int(n)):
        x, y = rng.integers(0, 672), rng.integers(0, 384); cv2.line(o, (int(x), int(y)), (int(x + 4), int(y + L)), (200, 200, 200), 1)
    return cv2.addWeighted(o, a, img, 1 - a, 0)
def drops(img, n, rng, r=30):
    o = img.copy(); b = cv2.GaussianBlur(img, (31, 31), 0)
    for _ in range(int(n)):
        m = np.zeros((384, 672), np.uint8); cv2.circle(m, (int(rng.integers(0, 672)), int(rng.integers(150, 384))), int(r), 255, -1)
        o[m > 0] = b[m > 0]
    return o
def fake_lines(img, n, rng, color=(230, 230, 230), w=6):
    o = img.copy()
    for _ in range(int(n)):
        x0 = rng.integers(150, 520); x1 = x0 + rng.integers(-200, 200)
        cv2.line(o, (int(x1), 384), (int(x0 + (336 - x0) * 0.6), 200), color, int(w))
    return o
def crosswalk(img):
    o = img.copy()
    for i in range(10):
        x = 40 + i * 62; cv2.rectangle(o, (x, 300), (x + 30, 384), (235, 235, 235), -1)
    return o
def arrow(img):
    o = img.copy(); pts = np.array([[336, 250], [300, 300], [325, 300], [325, 370], [347, 370], [347, 300], [372, 300]], np.int32)
    cv2.fillPoly(o, [pts], (235, 235, 235)); return o
def car_ahead(img, s):
    o = img.copy(); w, h = int(220 * s), int(150 * s); cv2.rectangle(o, (336 - w // 2, 330 - h), (336 + w // 2, 330), (40, 40, 45), -1); return o
def person(img, x):
    o = img.copy(); cx = int(x * 672); cv2.rectangle(o, (cx - 25, 200), (cx + 25, 380), (60, 50, 120), -1); cv2.circle(o, (cx, 185), 22, (120, 140, 180), -1); return o
def erase(img, prob, side):
    """원본 추론 확률맵으로 차선 픽셀을 찾아 주변 도로색으로 칠함 (페인트 마모·지워짐). side: L, R, B"""
    if prob is None: return img
    m = (prob > 0.3).astype(np.uint8)
    if side == 'L': m[:, 336:] = 0
    if side == 'R': m[:, :336] = 0
    m = cv2.dilate(m, np.ones((9, 9), np.uint8))
    return cv2.inpaint(img, m * 255, 5, cv2.INPAINT_TELEA)
def mirror(img): return img[:, ::-1].copy()
def upside(img): return img[::-1].copy()
def gray_flat(img, v): return np.full_like(img, int(v))
def rand_img(img, rng): return rng.integers(0, 256, img.shape, dtype=np.uint8)
def checker(img):
    y, x = np.mgrid[0:384, 0:672]; c = (((x // 48) + (y // 48)) % 2 * 255).astype(np.uint8); return np.dstack([c, c, c])
def grid_lines(img):
    o = img.copy()
    for x in range(0, 672, 56): cv2.line(o, (x, 384), (336 + (x - 336) // 4, 180), (240, 240, 240), 5)
    return o
def half_scale(img, s): return cv2.resize(cv2.resize(img, (int(672 * s), int(384 * s))), (672, 384), interpolation=cv2.INTER_NEAREST)
def stripe(img, y0, y1): return box(img, 0, y0, 1, y1)
def hist_eq(img):
    y = cv2.cvtColor(img, cv2.COLOR_BGR2YCrCb); y[..., 0] = cv2.equalizeHist(y[..., 0]); return cv2.cvtColor(y, cv2.COLOR_YCrCb2BGR)
def sharpen(img): return clip8(cv2.filter2D(img.astype(np.float32), -1, np.array([[0, -1, 0], [-1, 5, -1], [0, -1, 0]], np.float32)))
def puddle(img, x0, x1):
    o = img.copy(); y0 = 290; reg = img[y0 - (384 - y0):y0][::-1]
    xs = slice(int(x0 * 672), int(x1 * 672)); o[y0:384, xs] = cv2.addWeighted(img[y0:384, xs], 0.3, reg[:, xs], 0.7, 0); return o
def text(img):
    o = img.copy(); cv2.putText(o, 'REC 2026-12-02 12:00:00', (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 255), 2); return o


# ---------------- 프레임 순서 변형 (k = 변형 구간 안 순번 0..PERT-1) → 원본 대신 쓸 프레임 번호 오프셋 또는 'black'
def seq_freeze(k, n): return -k if k < n else 0                 # n 장 동안 첫 장 고정(영상 멈춤)
def seq_delay(k, n): return -n                                  # n 장 늦게 (지연)
def seq_repeat_skip(k, n): return -(k % n)                      # n 장마다 같은 장 반복
def seq_swap(k, n): return (1 if k % 2 == 0 else -1) if k < n else 0   # 앞뒤 순서 바뀜
def seq_jump(k, n): return n                                    # n 장 앞 영상 (다른 장소, 순간이동)


def build():
    S = []
    def add(cls, name, kind, fn=None, seq=None, dur=PERT, unexpected=False, need_prob=False):
        S.append(dict(cls=cls, name=name, kind=kind, fn=fn, seq=seq, dur=dur, unexpected=unexpected, need_prob=need_prob))
    # ====================== Good (설계: 이 정도는 Good 유지돼야)
    G = 'Good'
    add(G, '원본 그대로', '기준', lambda i, r, p: i)
    for a in (1.1, 1.2, 1.35, 0.9, 0.8, 0.65): add(G, f'밝기 x{a}', '조도', lambda i, r, p, a=a: bright(i, a))
    for a in (0.8, 1.25): add(G, f'대비 x{a}', '조도', lambda i, r, p, a=a: contrast(i, a))
    for g in (0.8, 1.25): add(G, f'감마 {g}', '조도', lambda i, r, p, g=g: gamma(i, g))
    for s in (3, 6, 10): add(G, f'센서 노이즈 σ{s}', '센서', lambda i, r, p, s=s: noise(i, s, r))
    for q in (60, 35, 20): add(G, f'JPEG 품질 {q}', '전송', lambda i, r, p, q=q: jpeg(i, q))
    for k in (3, 5): add(G, f'초점 흐림 {k}px', '광학', lambda i, r, p, k=k: blur(i, k))
    add(G, '움직임 번짐 5px', '광학', lambda i, r, p: mblur(i, 5))
    for a in (0.6, 1.4): add(G, f'채도 x{a}', '색', lambda i, r, p, a=a: sat(i, a))
    add(G, '색온도 따뜻', '색', lambda i, r, p: tint(i, 0.85, 1.0, 1.12)); add(G, '색온도 차가움', '색', lambda i, r, p: tint(i, 1.12, 1.0, 0.88))
    for d in (2, 4): add(G, f'진동 ±{d}px', '장착', lambda i, r, p, d=d: shift(i, r.integers(-d, d + 1), r.integers(-d, d + 1)))
    for d in (0.5, 1.0): add(G, f'카메라 기울어짐 {d}°', '장착', lambda i, r, p, d=d: rotate(i, d))
    add(G, '확대 1.03', '장착', lambda i, r, p: zoom(i, 1.03)); add(G, '축소 0.97', '장착', lambda i, r, p: zoom(i, 0.97))
    add(G, '하늘쪽 가림(위 25%)', '가림', lambda i, r, p: box(i, 0, 0, 1, 0.25)); add(G, '화면 글자 오버레이', '가림', lambda i, r, p: text(i))
    add(G, '하늘 반사광', '빛', lambda i, r, p: glare(i, 0.5, 0.1, 0.12, 0.6)); add(G, '약한 비네팅', '광학', lambda i, r, p: vignette(i, 0.3))
    add(G, '샤프닝', '처리', lambda i, r, p: sharpen(i)); add(G, '히스토그램 평활화', '처리', lambda i, r, p: hist_eq(i))
    add(G, '해상도 0.75 → 복원', '전송', lambda i, r, p: half_scale(i, 0.75))
    add(G, '약한 안개 0.15', '날씨', lambda i, r, p: fog(i, 0.15)); add(G, '약한 비 줄무늬', '날씨', lambda i, r, p: rain(i, 80, r, 0.3))
    add(G, '차로 밖 그림자 띠', '빛', lambda i, r, p: shadow_band(i, 0.0, 0.1, 0.5))
    add(G, '1장 멈춤', '프레임', seq=lambda k: seq_freeze(k, 2)); add(G, '1장 순서 바뀜', '프레임', seq=lambda k: seq_swap(k, 2))
    add(G, '2장마다 1장 반복', '프레임', seq=lambda k: seq_repeat_skip(k, 2))
    add(G, '짧은 검은 화면 1장', '프레임', lambda i, r, p: i, dur=1)
    S[-1]['fn'] = lambda i, r, p: gray_flat(i, 0)
    add(G, '2프레임 검은 화면', '프레임', lambda i, r, p: gray_flat(i, 0), dur=2)
    add(G, '2프레임 왼쪽 차선 지워짐', '차선', lambda i, r, p: erase(i, p, 'L'), dur=2, need_prob=True)
    add(G, '2프레임 오른쪽 차선 지워짐', '차선', lambda i, r, p: erase(i, p, 'R'), dur=2, need_prob=True)
    add(G, '5프레임 왼쪽 차선 지워짐', '차선', lambda i, r, p: erase(i, p, 'L'), dur=5, need_prob=True)
    add(G, '5프레임 오른쪽 차선 지워짐', '차선', lambda i, r, p: erase(i, p, 'R'), dur=5, need_prob=True)
    add(G, '2프레임 양쪽 차선 지워짐', '차선', lambda i, r, p: erase(i, p, 'B'), dur=2, need_prob=True)
    add(G, '노이즈+JPEG', '복합', lambda i, r, p: jpeg(noise(i, 5, r), 40)); add(G, '어두움+노이즈', '복합', lambda i, r, p: noise(bright(i, 0.75), 5, r))
    add(G, '2프레임 앞 물체 가림(중앙 작은)', '가림', lambda i, r, p: car_ahead(i, 0.5), dur=2)
    add(G, '노면 화살표', '노면', lambda i, r, p: arrow(i))
    # ====================== Normal (설계: 한쪽·중간 정도 저하 → Normal 이 맞음)
    N = 'Normal'
    for d in (2, 3, 6): add(N, f'왼쪽 차선 지워짐 {d * 2}프레임', '차선', lambda i, r, p: erase(i, p, 'L'), dur=d * 2, need_prob=True)
    for d in (2, 3, 6): add(N, f'오른쪽 차선 지워짐 {d * 2}프레임', '차선', lambda i, r, p: erase(i, p, 'R'), dur=d * 2, need_prob=True)
    add(N, '왼쪽 1/3 가림', '가림', lambda i, r, p: box(i, 0, 0.3, 0.33, 1)); add(N, '오른쪽 1/3 가림', '가림', lambda i, r, p: box(i, 0.67, 0.3, 1, 1))
    add(N, '왼쪽 강한 햇빛', '빛', lambda i, r, p: glare(i, 0.15, 0.75, 0.15, 1.2)); add(N, '오른쪽 강한 햇빛', '빛', lambda i, r, p: glare(i, 0.85, 0.75, 0.15, 1.2))
    add(N, '왼쪽 짙은 그림자', '빛', lambda i, r, p: shadow_band(i, 0.0, 0.4, 0.85)); add(N, '오른쪽 짙은 그림자', '빛', lambda i, r, p: shadow_band(i, 0.6, 1.0, 0.85))
    add(N, '사선 나무 그림자', '빛', lambda i, r, p: shadow_band(shadow_band(i, 0.2, 0.3, 0.7, 0.8), 0.6, 0.7, 0.7, -0.8))
    add(N, '왼쪽 물웅덩이 반사', '날씨', lambda i, r, p: puddle(i, 0.0, 0.45)); add(N, '오른쪽 물웅덩이 반사', '날씨', lambda i, r, p: puddle(i, 0.55, 1.0))
    for s in (18, 28): add(N, f'센서 노이즈 σ{s}', '센서', lambda i, r, p, s=s: noise(i, s, r))
    for k in (9, 13): add(N, f'초점 흐림 {k}px', '광학', lambda i, r, p, k=k: blur(i, k))
    add(N, '움직임 번짐 15px', '광학', lambda i, r, p: mblur(i, 15))
    for a in (0.45, 0.35): add(N, f'어두움 x{a} (터널 입구)', '조도', lambda i, r, p, a=a: bright(i, a))
    for a in (1.8, 2.2): add(N, f'과노출 x{a}', '조도', lambda i, r, p, a=a: bright(i, a))
    for a in (0.4, 0.55): add(N, f'안개 {a}', '날씨', lambda i, r, p, a=a: fog(i, a))
    add(N, '강한 비 줄무늬', '날씨', lambda i, r, p: rain(i, 400, r, 0.6)); add(N, '렌즈 물방울 5개', '날씨', lambda i, r, p: drops(i, 5, r))
    add(N, 'JPEG 품질 8', '전송', lambda i, r, p: jpeg(i, 8)); add(N, '해상도 0.3 → 복원', '전송', lambda i, r, p: half_scale(i, 0.3))
    for d in (8, 14): add(N, f'진동 ±{d}px', '장착', lambda i, r, p, d=d: shift(i, r.integers(-d, d + 1), r.integers(-d, d + 1)))
    for d in (3, 5): add(N, f'카메라 기울어짐 {d}°', '장착', lambda i, r, p, d=d: rotate(i, d))
    add(N, '카메라 좌로 틀어짐 30px', '장착', lambda i, r, p: shift(i, 30, 0)); add(N, '카메라 아래로 숙임 25px', '장착', lambda i, r, p: shift(i, 0, -25))
    add(N, '5프레임 영상 멈춤', '프레임', seq=lambda k: seq_freeze(k, 5)); add(N, '3프레임 지연 재생', '프레임', seq=lambda k: seq_delay(k, 3))
    add(N, '3장마다 같은 장', '프레임', seq=lambda k: seq_repeat_skip(k, 3))
    add(N, '간헐 검은 화면 30%', '프레임', lambda i, r, p: gray_flat(i, 0) if r.random() < 0.3 else i)
    add(N, '4프레임 검은 화면', '프레임', lambda i, r, p: gray_flat(i, 0), dur=4)
    add(N, '앞차(중앙 큰 물체)', '가림', lambda i, r, p: car_ahead(i, 1.0)); add(N, '보행자 왼쪽', '가림', lambda i, r, p: person(i, 0.25))
    add(N, '보행자 오른쪽', '가림', lambda i, r, p: person(i, 0.75))
    add(N, '횡단보도', '노면', lambda i, r, p: crosswalk(i)); add(N, '가짜 선 1개(그림자·보수 자국)', '노면', lambda i, r, p: fake_lines(i, 1, np.random.default_rng(3)))
    add(N, '가짜 선 2개', '노면', lambda i, r, p: fake_lines(i, 2, np.random.default_rng(5)))
    add(N, '화면 아래 띠 가림(케이블)', '가림', lambda i, r, p: stripe(i, 0.82, 0.9))
    add(N, '왼쪽 지워짐+어두움', '복합', lambda i, r, p: bright(erase(i, p, 'L'), 0.6), need_prob=True)
    add(N, '오른쪽 지워짐+노이즈', '복합', lambda i, r, p: noise(erase(i, p, 'R'), 10, r), need_prob=True)
    add(N, '안개+비', '복합', lambda i, r, p: rain(fog(i, 0.35), 200, r, 0.4)); add(N, '어두움+흐림', '복합', lambda i, r, p: blur(bright(i, 0.5), 7))
    add(N, '6프레임 양쪽 차선 지워짐', '차선', lambda i, r, p: erase(i, p, 'B'), dur=6, need_prob=True)
    add(N, '색 채널 고장(빨강 없음)', '센서', lambda i, r, p: tint(i, 1, 1, 0), unexpected=True)
    add(N, '흑백 영상', '센서', lambda i, r, p: cv2.cvtColor(cv2.cvtColor(i, cv2.COLOR_BGR2GRAY), cv2.COLOR_GRAY2BGR), unexpected=True)
    # ====================== Bad (설계: 양쪽 상실·심각·예기치 못한 고장 → Bad 여야)
    B = 'Bad'
    for d in (10, 20, 30): add(B, f'검은 화면 {d}프레임', '프레임', lambda i, r, p: gray_flat(i, 0), dur=d)
    add(B, '흰 화면(완전 과노출)', '조도', lambda i, r, p: gray_flat(i, 255)); add(B, '회색 단색', '센서', lambda i, r, p: gray_flat(i, 128))
    for d in (10, 20, 30): add(B, f'양쪽 차선 지워짐 {d}프레임', '차선', lambda i, r, p: erase(i, p, 'B'), dur=d, need_prob=True)
    add(B, '렌즈 손 가림(아래 70%)', '가림', lambda i, r, p: box(i, 0, 0.3, 1, 1, (30, 25, 25)))
    add(B, '화면 아래 절반 가림', '가림', lambda i, r, p: box(i, 0, 0.5, 1, 1))
    for k in (31, 61): add(B, f'초점 완전 흐림 {k}px', '광학', lambda i, r, p, k=k: blur(i, k))
    for s in (60, 100): add(B, f'센서 노이즈 σ{s}', '센서', lambda i, r, p, s=s: noise(i, s, r))
    for a in (0.12, 0.05): add(B, f'거의 어둠 x{a}', '조도', lambda i, r, p, a=a: bright(i, a))
    for a in (0.85, 0.95): add(B, f'짙은 안개 {a}', '날씨', lambda i, r, p, a=a: fog(i, a))
    add(B, '렌즈 물방울 25개', '날씨', lambda i, r, p: drops(i, 25, r, 40)); add(B, '폭우', '날씨', lambda i, r, p: blur(rain(fog(i, 0.5), 900, r, 0.8), 5))
    add(B, '무작위 잡음 영상', '센서', lambda i, r, p: rand_img(i, r), unexpected=True)
    add(B, '체커보드(테스트 패턴)', '센서', lambda i, r, p: checker(i), unexpected=True)
    add(B, '격자 가짜 선 다수', '노면', lambda i, r, p: grid_lines(i), unexpected=True)
    add(B, '카메라 거꾸로(상하 반전)', '장착', lambda i, r, p: upside(i), unexpected=True)
    add(B, '좌우 반전(미러 설정 오류)', '장착', lambda i, r, p: mirror(i), unexpected=True)
    for d in (12, 20): add(B, f'카메라 기울어짐 {d}°', '장착', lambda i, r, p, d=d: rotate(i, d), unexpected=True)
    add(B, '카메라 크게 틀어짐 120px', '장착', lambda i, r, p: shift(i, 120, 0), unexpected=True)
    add(B, '카메라 하늘 봄(위로 150px)', '장착', lambda i, r, p: shift(i, 0, 150), unexpected=True)
    add(B, '진동 ±40px', '장착', lambda i, r, p: shift(i, r.integers(-40, 41), r.integers(-40, 41)), unexpected=True)
    add(B, '30프레임 영상 멈춤(카메라 정지)', '프레임', seq=lambda k: seq_freeze(k, 30), unexpected=True)
    add(B, '15프레임 영상 멈춤', '프레임', seq=lambda k: seq_freeze(k, 15), unexpected=True)
    add(B, '10프레임 지연 재생', '프레임', seq=lambda k: seq_delay(k, 10), unexpected=True)
    add(B, '20프레임 지연 재생', '프레임', seq=lambda k: seq_delay(k, 20), unexpected=True)
    add(B, '다른 장소 영상 끼어듦(+600장)', '프레임', seq=lambda k: seq_jump(k, 600), unexpected=True)
    add(B, '다른 장소 영상 끼어듦(-900장)', '프레임', seq=lambda k: seq_jump(k, -900), unexpected=True)
    add(B, '프레임 순서 뒤섞임', '프레임', seq=lambda k: int(np.random.default_rng(k).integers(-12, 13)), unexpected=True)
    add(B, '간헐 검은 화면 70%', '프레임', lambda i, r, p: gray_flat(i, 0) if r.random() < 0.7 else i)
    add(B, '해상도 0.08 → 복원', '전송', lambda i, r, p: half_scale(i, 0.08))
    add(B, 'JPEG 품질 1 + 노이즈', '전송', lambda i, r, p: jpeg(noise(i, 30, r), 1))
    add(B, '어둠+노이즈(야간 무조명)', '복합', lambda i, r, p: noise(bright(i, 0.15), 25, r))
    add(B, '양쪽 지워짐+그림자', '복합', lambda i, r, p: shadow_band(erase(i, p, 'B'), 0.2, 0.8, 0.6), need_prob=True)
    add(B, '양쪽 지워짐+가짜 선', '복합', lambda i, r, p: fake_lines(erase(i, p, 'B'), 2, np.random.default_rng(9)), need_prob=True, unexpected=True)
    add(B, '횡단보도+양쪽 지워짐', '복합', lambda i, r, p: crosswalk(erase(i, p, 'B')), need_prob=True)
    add(B, '앞차 바짝(화면 대부분)', '가림', lambda i, r, p: car_ahead(i, 2.6))
    add(B, '위아래 띠만 보임(케이블 끊김)', '센서', lambda i, r, p: box(i, 0, 0.15, 1, 0.85, (0, 255, 0)), unexpected=True)
    add(B, '색 반전(필터 오류)', '센서', lambda i, r, p: 255 - i, unexpected=True)
    add(B, '왼쪽 지워짐+오른쪽 햇빛', '복합', lambda i, r, p: glare(erase(i, p, 'L'), 0.85, 0.75, 0.2, 1.5), need_prob=True)
    add(B, '오른쪽 지워짐+왼쪽 가림', '복합', lambda i, r, p: box(erase(i, p, 'R'), 0, 0.3, 0.4, 1), need_prob=True)
    add(B, '안개+어둠', '복합', lambda i, r, p: bright(fog(i, 0.7), 0.4))
    add(B, '렌즈 진흙(아래 중앙 큰 얼룩)', '가림', lambda i, r, p: drops(i, 6, np.random.default_rng(2), 70))
    add(B, '화면 절반 초록(디코딩 오류)', '전송', lambda i, r, p: box(i, 0, 0.5, 1, 1, (0, 160, 0)), unexpected=True)
    add(B, '영상 0.5배 축소 들어옴(해상도 설정 오류)', '전송', lambda i, r, p: cv2.copyMakeBorder(cv2.resize(i, (336, 192)), 0, 192, 0, 336, cv2.BORDER_CONSTANT), unexpected=True)
    for i, s in enumerate(S): s['id'] = f"{s['cls'][0]}{sum(1 for t in S[:i + 1] if t['cls'] == s['cls']):02d}"
    return S


if __name__ == '__main__':
    S = build()
    for c in ('Good', 'Normal', 'Bad'): print(c, sum(s['cls'] == c for s in S))
    if '--list' in sys.argv:
        for s in S: print(s['id'], s['cls'], s['kind'], s['name'], s['dur'], '예기치못함' if s['unexpected'] else '')
