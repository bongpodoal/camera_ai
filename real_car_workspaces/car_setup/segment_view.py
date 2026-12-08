#!/usr/bin/env python3
"""차선 구간 보기 (2026-12-02): 실행 기록 OUT 에서 선회 · 직선 · 차선 없음 구간을 N개씩 골라
왼쪽(파랑)·오른쪽(주황) 차선을 그린 RGB 를 한 창(3행 x N열)에 동시에 재생하고, 입력·출력 값을 CSV 로 남긴다.

사용:  python3 ~/car_setup/segment_view.py OUT [--rgb-dir DIR] [--cam-h 1.1] [--n 3] [--len 25] [--no-show]
  OUT     : run_std_live/run_live/realtest 기록 폴더 (post.csv 필수, chip.csv·state.csv·cand.csv·can_tx.csv·candump*.log 있으면 씀)
            seg01/ 같은 구간 폴더면 그 폴더를 주거나, OUT 을 주면 post.csv 를 OUT 또는 OUT/seg*/ 에서 찾음
  --rgb-dir : 칩에 넣은 RGB 폴더 (기본 ~/Desktop/표준데이터_rgb_5fps_frames). 실시간 카메라 기록이면 OUT/cam 의 jpg 를 자동으로 씀
  --cam-h / --cam-pitch : 차선을 영상에 그릴 때 카메라 높이 m · 피치 deg (차선 노드가 계산에 쓴 값과 같아야 함, 기본 1.1 · 0.6 = 차선 노드 기본값)
  창: q/ESC 끝 · 스페이스 멈춤 · ←/→ 한 장씩 (멈춤 중)
결과 (기본 ~/Desktop/장연우/<OUT 이름>_구간보기/, --res 로 바꿈): 구간보기.avi · 구간보기.png · 구간_목록.csv · 전체_입출력.csv · 구간_입출력.csv (중앙·좌우 차선·신뢰도·0x320·AURIX 목표/실제 조향각)
  · 구간_프레임값.csv (단계별 전체 열) · 입출력_정의.csv
구간 고르는 기준 (Claude 가 정한 값, 바꿀 수 있음):
  차선 없음 = 좌우 모두 X(상태 0) 인 프레임이 구간의 80 % 이상, 많은 순
  선회 = 좌우 모두 H·L 인 프레임 60 % 이상 · X=3.5 m 에서 곡률 |κ| 평균이 큰 순
  직선 = 좌우 모두 H·L 인 프레임 80 % 이상 · |κ| 평균 + |기울기 c1|/10 이 작은 순
  고른 구간끼리는 겹치지 않고 구간 길이만큼 떨어짐
"""
import argparse, csv, glob, math, os, struct, sys
import numpy as np
import cv2

ST = {0: 'X', 1: 'H', 2: 'L', 3: 'V_H', 4: 'V_L'}
STATUS = {1: 'Good', 2: 'Normal', 3: 'Bad'}
CAM = dict(fx=516.9537, fy=516.8018, cx=331.5627, cy=191.5408, H=1.1, pitch=math.radians(0.6))  # 차선 노드·화면 노드와 같은 내부 파라미터 (2026-12-08 1.2 · 2.4 → 1.1 · 0.6)
COL_L, COL_R = (255, 140, 0), (0, 140, 255)   # BGR 파랑 · 주황
CATS = [('turn', '선회'), ('straight', '직선'), ('nolane', '차선 없음')]


def fnum(v):
    try: return float(v)
    except (TypeError, ValueError): return float('nan')


def read_csv(p):
    if not os.path.exists(p): return []
    with open(p, newline='') as f: return list(csv.DictReader(f))


def proj(X, Y):
    p = CAM['pitch']; den = X * math.cos(p) + CAM['H'] * math.sin(p)
    return CAM['cx'] + CAM['fx'] * (-Y / den), CAM['cy'] + CAM['fy'] * ((-X * math.sin(p) + CAM['H'] * math.cos(p)) / den)


def ev(c, x): return c[0] + c[1] * x + c[2] * x * x + c[3] * x ** 3


def kappa(c, x=3.5):
    d1 = c[1] + 2 * c[2] * x + 3 * c[3] * x * x; d2 = 2 * c[2] + 6 * c[3] * x
    return d2 / (1 + d1 * d1) ** 1.5


def draw_lane(img, c, st, col, sx, sy):
    if st == 0 or any(math.isnan(v) for v in c): return
    pts = []
    for X in np.linspace(1.5, 12.0, 60):
        u, v = proj(X, ev(c, X))
        if -50 < u < 722 and -50 < v < 434: pts.append((int(u * sx), int(v * sy)))
    if len(pts) < 2: return
    w = max(2, int(4 * sx))
    if st == 1: cv2.polylines(img, [np.array(pts, np.int32)], False, col, w, cv2.LINE_AA)
    else:                                                     # L·V_H·V_L 점선
        for i in range(0, len(pts) - 1, 3): cv2.line(img, pts[i], pts[min(i + 1, len(pts) - 1)], col, w, cv2.LINE_AA)


def put(img, txt, org, scale, col=(255, 255, 255), bg=(0, 0, 0)):
    """한글 출력: PIL 이 있으면 PIL, 없으면 OpenCV (한글 깨짐)."""
    try:
        from PIL import Image, ImageDraw, ImageFont
        font = put.font if hasattr(put, 'font') else None
        if font is None or put.size != scale:
            for fp in ['/usr/share/fonts/truetype/nanum/NanumGothicBold.ttf', '/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc',
                       '/usr/share/fonts/truetype/noto/NotoSansCJK-Bold.ttc', '/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc']:
                if os.path.exists(fp): font = ImageFont.truetype(fp, int(scale)); break
            put.font, put.size = font, scale
        if font is None: raise ImportError
        pil = Image.fromarray(cv2.cvtColor(img, cv2.COLOR_BGR2RGB)); d = ImageDraw.Draw(pil)
        x0, y0, x1, y1 = d.textbbox(org, txt, font=font); d.rectangle((x0 - 3, y0 - 2, x1 + 3, y1 + 2), fill=bg[::-1])
        d.text(org, txt, font=font, fill=col[::-1]); img[:] = cv2.cvtColor(np.array(pil), cv2.COLOR_RGB2BGR)
    except ImportError:
        cv2.putText(img, txt, (org[0], org[1] + int(scale)), cv2.FONT_HERSHEY_SIMPLEX, scale / 30, col, 1, cv2.LINE_AA)


def find_post(out):
    if os.path.exists(os.path.join(out, 'post.csv')): return [out]
    segs = sorted(d for d in glob.glob(os.path.join(out, 'seg*')) if os.path.exists(os.path.join(d, 'post.csv')))
    if not segs: sys.exit(f'post.csv 없음: {out} (또는 {out}/seg*/)')
    return segs


def parse_candump(out):
    """candump -L → 0x320 [(t, seq, bytes)] · AURIX {id: (t 배열, bytes 목록)} (0x121 조향 목표/측정 · 0x127 조향 센서 · 0x131 VM 상태)"""
    p = next((os.path.join(out, f) for f in ('candump.log', 'candump_320.log') if os.path.exists(os.path.join(out, f))), None)
    rows, aur = [], {0x121: ([], []), 0x127: ([], []), 0x131: ([], [])}
    if not p: return rows, aur
    with open(p) as f:
        for line in f:
            a = line.split()
            if len(a) < 3: continue
            cid, _, h = a[2].partition('#')
            try:
                if cid == '320' and h.startswith('#'):
                    d = bytes.fromhex(h[2:])
                    if len(d) >= 32: rows.append((float(a[0].strip('()')), d[1], d))
                elif cid in ('121', '127', '131'):
                    k = int(cid, 16); aur[k][0].append(float(a[0].strip('()'))); aur[k][1].append(bytes.fromhex(h))
            except ValueError: continue
    return rows, {k: (np.array(v[0]), v[1]) for k, v in aur.items()}


def aurix_at(aur, t):
    """시각 t 직전(같거나 이전)의 AURIX 값: 목표·실제 조향각 deg (0x121 B0~1·B2~3 s16 LE x0.1), 조향 ADC (0x127 B2~3), VM 상태·소유자 (0x131 B0·B1)"""
    o = {}
    if math.isnan(t): return o
    def last(k):
        ts, ds = aur.get(k, (np.array([]), []))
        if not len(ts): return None, None
        i = int(np.searchsorted(ts, t, side='right')) - 1
        return (ds[i], t - ts[i]) if i >= 0 and t - ts[i] < 0.5 else (None, None)
    d, age = last(0x121)
    if d is not None and len(d) >= 4:
        o['aurix_target_deg'] = struct.unpack('<h', d[0:2])[0] / 10; o['aurix_steer_deg'] = struct.unpack('<h', d[2:4])[0] / 10
    d, _ = last(0x127)
    if d is not None and len(d) >= 4: o['aurix_steer_adc'] = struct.unpack('<H', d[2:4])[0]
    d, _ = last(0x131)
    if d is not None and len(d) >= 2: o['aurix_vm_state'] = VM_STATE.get(d[0], d[0]); o['aurix_owner'] = OWNER.get(d[1], d[1])
    return o


VM_STATE = {2: '센터링', 3: '수동 PS2', 4: '자동 CAN', 6: '고장 토크끔', 7: '비상정지'}
OWNER = {0: '없음', 1: 'PS2', 2: 'CAN'}


def decode320(d):
    c = struct.unpack('<4f', d[4:20])
    return dict(hdr=d[0], seq=d[1], req=d[2], c0=c[0], c1=c[1], c2=c[2], c3=c[3],
                min_speed=struct.unpack('<H', d[20:22])[0], max_speed=struct.unpack('<H', d[22:24])[0],
                valid_len=struct.unpack('<H', d[24:26])[0], conf=d[26])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('out'); ap.add_argument('--rgb-dir', default=os.path.expanduser('~/Desktop/표준데이터_rgb_5fps_frames'))
    ap.add_argument('--cam-h', type=float, default=None); ap.add_argument('--cam-pitch', type=float, default=None)
    ap.add_argument('--n', type=int, default=3); ap.add_argument('--len', type=int, default=25)
    ap.add_argument('--fps', type=float, default=5.0); ap.add_argument('--no-show', action='store_true')
    ap.add_argument('--res', default=None, help='결과 폴더 (기본 ~/Desktop/장연우/<OUT 이름>_구간보기)')
    a = ap.parse_args()
    out = os.path.abspath(a.out)
    # 카메라 높이: 인자 > 구간 params.txt CAM_HEIGHT > 기본 1.1 (2026-12-08 이전 1.2 · 2.4)
    h, pit = 1.1, 0.6
    for pf in glob.glob(os.path.join(out, 'seg*/params.txt')) + glob.glob(os.path.join(out, 'params.txt')):
        for tok in open(pf).read().split():
            if tok.startswith('CAM_HEIGHT='): h = float(tok.split('=')[1])
            if tok.startswith('CAM_PITCH='): pit = float(tok.split('=')[1])
    CAM['H'] = a.cam_h if a.cam_h is not None else h
    CAM['pitch'] = math.radians(a.cam_pitch if a.cam_pitch is not None else pit)

    # ---- 읽기 (구간 폴더가 여러 개면 이어 붙임)
    post, state, cand, cantx = [], [], [], []
    for d in find_post(out):
        post += read_csv(os.path.join(d, 'post.csv')); state += read_csv(os.path.join(d, 'state.csv'))
        cand += read_csv(os.path.join(d, 'cand.csv')); cantx += read_csv(os.path.join(d, 'can_tx.csv'))
    chip = read_csv(os.path.join(out, 'chip.csv'))
    post = [r for r in post if r.get('valid') in ('1', 'True', 'true')]
    if not post: sys.exit('유효한 post 행 없음')
    S = {int(r['frame']): r for r in state if r.get('frame') not in (None, '', '-1')}
    C = {int(r['frame']): r for r in cand if r.get('frame')}
    K = {int(r['frame']): r for r in chip if r.get('frame')}
    cam_dir = os.path.join(out, 'cam')
    use_cam = os.path.isdir(cam_dir) and not any('rgb' in r for r in chip[:1])
    cd, aur = parse_candump(out); cd_t = np.array([x[0] for x in cd]) if cd else np.array([])
    first_tx = {}
    for r in cantx:
        f = int(fnum(r.get('frame')) if r.get('frame') not in (None, '') else -1)
        if f >= 0 and f not in first_tx: first_tx[f] = (fnum(r['t_s']), int(r['count']))

    def can_for(pr):
        """이 프레임 후처리 결과로 처음 나간 0x320 (can_tx.csv count·시각 → candump 같은 seq) · 없으면 후처리 수신 뒤 첫 0x320"""
        if not cd: return None
        f = int(pr['frame'])
        if f in first_tx:
            t, cnt = first_tx[f]; i = int(np.searchsorted(cd_t, t - 0.2))
            for j in range(i, min(i + 40, len(cd))):
                if cd[j][1] == cnt % 256 and abs(cd[j][0] - t) < 0.3: return dict(decode320(cd[j][2]), t=cd[j][0])
        t = fnum(pr.get('t_recv')); i = int(np.searchsorted(cd_t, t))
        return dict(decode320(cd[i][2]), t=cd[i][0]) if not math.isnan(t) and i < len(cd) else None

    def rgb_path(f):
        if use_cam:
            g = glob.glob(os.path.join(cam_dir, f'*{f:06d}*')) or glob.glob(os.path.join(cam_dir, f'{f}.*'))
            return g[0] if g else None
        n = int(fnum(K[f]['rgb'])) if f in K and 'rgb' in K[f] and K[f]['rgb'] not in ('', None) else f
        for nm in (f'{n:06d}.png', f'{n:06d}.jpg', f'{n}.png'):
            p = os.path.join(a.rgb_dir, nm)
            if os.path.exists(p): return p
        return None

    # ---- 프레임 특성
    feats = []
    for r in post:
        sl, sr = int(fnum(r['status_l'])), int(fnum(r['status_r']))
        ks = []
        for side, st in (('left', sl), ('right', sr)):
            c = [fnum(r[f'{side}{k}']) for k in range(4)]
            if st in (1, 2) and not any(math.isnan(v) for v in c): ks.append(kappa(c))
        k = float(np.mean(ks)) if ks else float('nan')
        c1 = np.nanmean([fnum(r['left1']) if sl in (1, 2) else np.nan, fnum(r['right1']) if sr in (1, 2) else np.nan]) if (sl in (1, 2) or sr in (1, 2)) else float('nan')
        cp = [fnum(r[f'path{k}']) for k in range(4)]
        kp = kappa(cp) if int(fnum(r.get('path_state'))) in (1, 2, 4) and not any(math.isnan(v) for v in cp) else float('nan')
        feats.append(dict(lost=(sl == 0 and sr == 0), both=(sl in (1, 2) and sr in (1, 2)), k=k, c1=c1, kp=kp))
    # 2026-12-02: 상태기(T7)가 11-27 낮 이후 좌우 차선을 직선(C2=C3=0)으로만 냄 → 차선 곡률이 전부 0 이면 진행 경로 곡률로 구간을 고름
    lane_k = [f['k'] for f in feats]; KSRC = '차선'
    if not any(abs(f['k']) > 1e-6 for f in feats if not math.isnan(f['k'])):
        KSRC = '경로'
        for f in feats: f['k'] = f['kp'] if f['both'] else float('nan')
        print('  좌우 차선 곡률이 전부 0 (상태기가 직선만 냄) → 선회·직선 구간은 진행 경로(path) 곡률로 고름')

    L = a.len; n = len(post)
    if n < L: sys.exit(f'프레임 {n} < 구간 길이 {L}')
    frames = [int(r['frame']) for r in post]

    def windows():
        for s in range(0, n - L + 1):
            if frames[s + L - 1] - frames[s] > 2 * L: continue          # 끊긴 곳(재시작) 걸친 창은 뺌
            w = feats[s:s + L]
            lost = sum(x['lost'] for x in w) / L; both = sum(x['both'] for x in w) / L
            ks = [x['k'] for x in w if not math.isnan(x['k'])]; c1s = [abs(x['c1']) for x in w if not math.isnan(x['c1'])]
            yield s, lost, both, (float(np.mean(np.abs(ks))) if ks else float('nan')), (float(np.mean(ks)) if ks else float('nan')), (float(np.mean(c1s)) if c1s else float('nan'))

    W = list(windows())
    cand_w = {
        'nolane': sorted([w for w in W if w[1] >= 0.8], key=lambda w: -w[1]),
        'turn': sorted([w for w in W if w[2] >= 0.6 and not math.isnan(w[3])], key=lambda w: -w[3]),
        'straight': sorted([w for w in W if w[2] >= 0.8 and not math.isnan(w[3])], key=lambda w: w[3] + (0 if math.isnan(w[5]) else w[5] / 10)),
    }
    picked, used = {}, []
    for key, _ in CATS:
        sel = []
        for w in cand_w[key]:
            if all(abs(w[0] - u) >= 2 * L for u in used):
                sel.append(w); used.append(w[0])
            if len(sel) == a.n: break
        picked[key] = sorted(sel, key=lambda w: w[0])

    res = a.res or os.path.join(os.path.expanduser('~/Desktop/장연우'), os.path.basename(out) + '_구간보기'); os.makedirs(res, exist_ok=True)
    # ---- 구간 목록 CSV
    with open(os.path.join(res, '구간_목록.csv'), 'w', newline='', encoding='utf-8-sig') as f:
        wr = csv.writer(f)
        wr.writerow(['구분', '번호', '시작_frame', '끝_frame', 'RGB_시작', 'RGB_끝', '프레임수', '좌우_X_비율', '좌우_HL_비율', '곡률_평균_abs_1pm', '곡률_평균_부호_1pm', '회전_방향', '반경_m', '기울기_c1_평균_abs'])
        for key, nm in CATS:
            for i, w in enumerate(picked[key], 1):
                s = w[0]; f0, f1 = frames[s], frames[s + L - 1]
                r0, r1 = (os.path.basename(rgb_path(f0) or ''), os.path.basename(rgb_path(f1) or ''))
                turn = '' if math.isnan(w[4]) else ('좌' if w[4] > 0 else '우') if key == 'turn' else ''
                wr.writerow([nm, i, f0, f1, r0, r1, L, f'{w[1]:.2f}', f'{w[2]:.2f}', f'{w[3]:.5f}', f'{w[4]:.5f}', turn,
                             f'{1 / w[3]:.1f}' if w[3] and not math.isnan(w[3]) and w[3] > 1e-6 else 'inf', f'{w[5]:.4f}'])
        for key, nm in CATS:
            if len(picked[key]) < a.n: print(f'  주의: {nm} 구간 {len(picked[key])}개만 찾음 (기준을 만족하는 구간 부족)')

    # ---- 핵심 입출력 CSV: 중앙 차선 · 좌우 차선 · 신뢰도 · 0x320 · 실제 조향각 (전체 프레임 + 고른 구간)
    def g(r, k, n=6):
        v = fnum(r.get(k)); return '' if math.isnan(v) else f'{v:.{n}g}'
    core_cols = ['frame', 'rgb_file', '칩지연_ms', '후보수',
                 '왼쪽_상태', '왼쪽_점수', '왼쪽_C0', '왼쪽_C1', '왼쪽_C2', '왼쪽_C3',
                 '오른쪽_상태', '오른쪽_점수', '오른쪽_C0', '오른쪽_C1', '오른쪽_C2', '오른쪽_C3',
                 '중앙_상태', '중앙_점수', '중앙_C0', '중앙_C1', '중앙_C2', '중앙_C3',
                 '경로_상태', '경로_C0', '경로_C1', '경로_C2', '경로_C3', '종합_status', '차선곡률_1pm', '경로곡률_1pm',
                 'CAN_req', 'CAN_신뢰도', 'CAN_C0', 'CAN_C1', 'CAN_C2', 'CAN_C3', 'CAN_최대속도_kmh',
                 'AURIX_목표조향_deg', 'AURIX_실제조향_deg', '조향센서_ADC', 'AURIX_상태', 'AURIX_제어권', '송신시각_s']
    CST = {0: '없음', 1: '양쪽', 2: '왼쪽만', 3: '오른쪽만'}; PST = {0: '없음', 1: '유효', 2: '유지', 3: '직진 보정', 4: 'H 확정'}

    def core_row(idx):
        r = post[idx]; fr = int(r['frame']); k_ = K.get(fr, {}); c_ = C.get(fr, {}); cn = can_for(r) or {}
        t = cn.get('t', fnum(r.get('t_recv'))); au = aurix_at(aur, t) if cd or aur else {}
        stt = STATUS.get(int(fnum(r['status'])), r['status']) if r.get('status', '').isdigit() else r.get('status', '')
        return [fr, os.path.basename(rgb_path(fr) or ''), g(k_, 'latency_ms', 5), c_.get('n_cand', ''),
                ST.get(int(fnum(r['status_l'])), ''), g(r, 'score_l', 3)] + [g(r, f'left{k}') for k in range(4)] + \
               [ST.get(int(fnum(r['status_r'])), ''), g(r, 'score_r', 3)] + [g(r, f'right{k}') for k in range(4)] + \
               [CST.get(int(fnum(r['center_state'])), r['center_state']), g(r, 'center_score', 3)] + [g(r, f'center{k}') for k in range(4)] + \
               [PST.get(int(fnum(r['path_state'])), r['path_state'])] + [g(r, f'path{k}') for k in range(4)] + \
               [stt, '' if math.isnan(lane_k[idx]) else f"{lane_k[idx]:.5f}", '' if math.isnan(feats[idx]['kp']) else f"{feats[idx]['kp']:.5f}",
                cn.get('req', ''), cn.get('conf', '')] + [f"{cn[f'c{k}']:.6g}" if cn else '' for k in range(4)] + \
               [cn['max_speed'] / 100 if cn else '', au.get('aurix_target_deg', ''), au.get('aurix_steer_deg', ''), au.get('aurix_steer_adc', ''),
                au.get('aurix_vm_state', ''), au.get('aurix_owner', ''), f'{t:.3f}' if not math.isnan(t) else '']

    with open(os.path.join(res, '전체_입출력.csv'), 'w', newline='', encoding='utf-8-sig') as f:
        wr = csv.writer(f); wr.writerow(core_cols)
        for idx in range(n): wr.writerow(core_row(idx))
    with open(os.path.join(res, '구간_입출력.csv'), 'w', newline='', encoding='utf-8-sig') as f:
        wr = csv.writer(f); wr.writerow(['구분', '번호', '순번'] + core_cols)
        for key, nm in CATS:
            for i, w in enumerate(picked[key], 1):
                for j in range(L): wr.writerow([nm, i, j + 1] + core_row(w[0] + j))

    # ---- 구간 프레임값 CSV (입력 → 출력 단계별)
    cols = (['구분', '번호', '순번', 'frame', 'rgb_file', 'chip_latency_ms', 'chip_dropped', 'cand_n_cand',
             'state_srcL', 'state_srcR'] + [f'state_tl{k}' for k in range(4)] + [f'state_tr{k}' for k in range(4)] + ['state_W',
             'post_status', 'post_status_l', 'post_status_r', 'post_score_l', 'post_score_r'] +
            [f'post_left{k}' for k in range(4)] + [f'post_right{k}' for k in range(4)] + [f'post_center{k}' for k in range(4)] +
            ['post_center_state'] + [f'post_path{k}' for k in range(4)] + ['post_path_state', 'post_path_cat', 'calc_kappa_1pm',
             'can_hdr', 'can_req', 'can_conf'] + [f'can_c{k}' for k in range(4)] + ['can_max_speed', 'can_valid_len'])
    with open(os.path.join(res, '구간_프레임값.csv'), 'w', newline='', encoding='utf-8-sig') as f:
        wr = csv.writer(f); wr.writerow(cols)
        for key, nm in CATS:
            for i, w in enumerate(picked[key], 1):
                for j in range(L):
                    r = post[w[0] + j]; fr = int(r['frame']); s_ = S.get(fr, {}); c_ = C.get(fr, {}); k_ = K.get(fr, {}); cn = can_for(r) or {}
                    row = [nm, i, j + 1, fr, os.path.basename(rgb_path(fr) or ''), k_.get('latency_ms', ''), k_.get('dropped', ''), c_.get('n_cand', ''),
                           s_.get('srcL', ''), s_.get('srcR', '')] + [s_.get(f'tl{k}', '') for k in range(4)] + [s_.get(f'tr{k}', '') for k in range(4)] + [s_.get('W', ''),
                           STATUS.get(int(fnum(r['status'])), r['status']) if r.get('status', '').isdigit() else r.get('status', ''),
                           ST.get(int(fnum(r['status_l'])), ''), ST.get(int(fnum(r['status_r'])), ''), r['score_l'], r['score_r']] + \
                          [r[f'left{k}'] for k in range(4)] + [r[f'right{k}'] for k in range(4)] + [r[f'center{k}'] for k in range(4)] + \
                          [r['center_state']] + [r[f'path{k}'] for k in range(4)] + [r['path_state'], r['path_cat'], f"{feats[w[0] + j]['k']:.5f}",
                           cn.get('hdr', ''), cn.get('req', ''), cn.get('conf', '')] + [f"{cn[f'c{k}']:.6g}" if cn else '' for k in range(4)] + [cn.get('max_speed', ''), cn.get('valid_len', '')]
                    wr.writerow(row)
    write_defs(os.path.join(res, '입출력_정의.csv'))

    # ---- 한 창 (3행 x N열)
    tw, th = 448, 256; sx, sy = tw / 672, th / 384; head = 34; lab = 26
    Wd, Hd = a.n * tw, len(CATS) * (th + lab) + head
    cache = {}

    def tile(key, i, j):
        img = np.full((th, tw, 3), 40, np.uint8)
        if i >= len(picked[key]): put(img, '구간 없음', (10, 10), 18); return img
        r = post[picked[key][i][0] + j]; fr = int(r['frame']); p = rgb_path(fr)
        if p:
            im = cache.get(p)
            if im is None: im = cache[p] = cv2.resize(cv2.imread(p), (tw, th))
            img = im.copy()
        else: put(img, f'RGB 없음 (frame {fr})', (10, 100), 16)
        sl, sr = int(fnum(r['status_l'])), int(fnum(r['status_r']))
        draw_lane(img, [fnum(r[f'left{k}']) for k in range(4)], sl, COL_L, sx, sy)
        draw_lane(img, [fnum(r[f'right{k}']) for k in range(4)], sr, COL_R, sx, sy)
        if int(fnum(r['center_state'])) > 0: draw_lane(img, [fnum(r[f'center{k}']) for k in range(4)], 1, (60, 220, 60), sx * 0.5, sy)  # 중앙선 초록 가는 선
        stt = STATUS.get(int(fnum(r['status'])), r['status']) if r['status'].isdigit() else r['status']
        put(img, f'L {ST.get(sl)} {abs(fnum(r["score_l"])):.0f}', (6, th - 26), 15, (255, 255, 255), COL_L)
        put(img, f'R {ST.get(sr)} {abs(fnum(r["score_r"])):.0f}', (tw - 80, th - 26), 15, (255, 255, 255), COL_R)
        k = feats[picked[key][i][0] + j]['k']
        put(img, f'{stt} · κ({KSRC}) {k:+.4f}' if not math.isnan(k) else stt, (tw // 2 - 60, th - 26), 15)
        return img

    def compose(j):
        can = np.full((Hd, Wd, 3), 25, np.uint8)
        put(can, f'차선 구간 보기  {os.path.basename(out)}  ·  {j + 1}/{L} ({(j) / a.fps:.1f} s)  ·  왼쪽=파랑 오른쪽=주황 중앙=초록 · 실선 H(실측) · 점선 L/V(유지·가상)  ·  카메라 {CAM["H"]:.2f} m',
            (8, 6), 17)
        for ri, (key, nm) in enumerate(CATS):
            y = head + ri * (th + lab)
            for ci in range(a.n):
                x = ci * tw
                if ci < len(picked[key]):
                    w = picked[key][ci]; f0 = frames[w[0]]; fr = frames[w[0] + j]
                    extra = (f' · {"좌" if w[4] > 0 else "우"}회전 R≈{1 / w[3]:.0f} m' if key == 'turn' and w[3] > 1e-6 else '')
                    put(can, f'{nm} {ci + 1}  frame {fr} (구간 {f0}~{frames[w[0] + L - 1]}){extra}', (x + 6, y + 3), 15)
                else: put(can, f'{nm} {ci + 1}  -', (x + 6, y + 3), 15)
                can[y + lab:y + lab + th, x:x + tw] = tile(key, ci, j)
            cv2.line(can, (0, y), (Wd, y), (90, 90, 90), 1)
        for ci in range(1, a.n): cv2.line(can, (ci * tw, head), (ci * tw, Hd), (90, 90, 90), 1)
        return can

    print('  그리는 중 ...')
    frames_img = [compose(j) for j in range(L)]
    cv2.imwrite(os.path.join(res, '구간보기.png'), frames_img[L // 2])
    vw = cv2.VideoWriter(os.path.join(res, '구간보기.avi'), cv2.VideoWriter_fourcc(*'MJPG'), a.fps, (Wd, Hd))
    for im in frames_img: vw.write(im)
    vw.release()
    print(f'결과: {res}/  (구간보기.avi · 구간보기.png · 구간_목록.csv · 전체_입출력.csv · 구간_입출력.csv · 구간_프레임값.csv · 입출력_정의.csv)')
    for key, nm in CATS:
        print(f'  {nm}: ' + ', '.join(f'{frames[w[0]]}~{frames[w[0] + L - 1]}' for w in picked[key]))

    if a.no_show: return
    if not os.environ.get('DISPLAY'):
        xs = sorted(glob.glob('/tmp/.X11-unix/X*'))
        if not xs: print('화면 없음 → 창 생략 (avi·png 를 여세요)'); return
        os.environ['DISPLAY'] = ':' + xs[0].split('X')[-1]
    cv2.namedWindow('차선 구간 보기', cv2.WINDOW_NORMAL); cv2.resizeWindow('차선 구간 보기', Wd, Hd)
    j, pause = 0, False
    while True:
        cv2.imshow('차선 구간 보기', frames_img[j])
        k = cv2.waitKey(int(1000 / a.fps)) & 0xFF
        if k in (ord('q'), 27) or cv2.getWindowProperty('차선 구간 보기', cv2.WND_PROP_VISIBLE) < 1: break
        if k == ord(' '): pause = not pause
        elif k in (81, ord('a')): j = (j - 1) % L
        elif k in (83, ord('d')): j = (j + 1) % L
        elif not pause: j = (j + 1) % L
    cv2.destroyAllWindows()


DEFS = [
    # 단계, 노드/파일, 입력/출력, 열(구간_프레임값.csv), 단위, 뜻
    ('0 입력', '저장 RGB 폴더', '입력', 'rgb_file', '-', '칩에 넣은 RGB 사진 (672x384 BGR, 5 fps 로 촬영하듯 넣음). 실시간 카메라 기록이면 OUT/cam 의 jpg'),
    ('0 입력', 'chip.csv', '-', 'frame', '-', '프레임 번호 (모든 단계를 잇는 키). 저장 RGB 반복(LOOP=1)이면 RGB 번호 + 바퀴 x 장수'),
    ('1 칩 추론', 'lane_chip_node / lane_cam_node → /lane/prob', '출력', 'chip_latency_ms', 'ms', 'RGB 를 칩에 넣은 시각 → 차선 확률맵(384x672, 0~1) 발행까지'),
    ('1 칩 추론', '〃', '출력', 'chip_dropped', '개', '이 프레임 전에 버린 프레임 수 (0 이 정상)'),
    ('2 후보', 'lane_cand_node (/lane/prob → /lane/cand)', '입력', '(확률맵)', '0~1', '칩 출력 차선 확률맵 (CSV 에는 없음, 크기 때문에)'),
    ('2 후보', '〃', '출력', 'cand_n_cand', '개', '확률맵에서 찾은 차선 후보 수 0~8 (각 후보 = 차량 좌표 3차 다항식 Y=a0+a1X+a2X²+a3X³, cand.csv 에 계수)'),
    ('3 상태기', 'lane_state_node (/lane/cand → /lane/state)', '출력', 'state_srcL / state_srcR', '코드', '왼쪽·오른쪽 차선 출처: 1 측정/융합 · 2 예측 · 0 그 외(없음)'),
    ('3 상태기', '〃', '출력', 'state_tl0~3 / state_tr0~3', 'm, -, 1/m, 1/m²', '왼쪽·오른쪽 차선 다항식 [a0 a1 a2 a3]: Y = a0 + a1·X + a2·X² + a3·X³ (X 전방, Y 왼쪽 +). a0 = 차 중심에서 차선까지 옆 거리'),
    ('3 상태기', '〃', '출력', 'state_W', 'm', '차선 폭'),
    ('4 후처리', 'lane_post_node (/lane/state → /lane/post)', '출력', 'post_status', '-', '종합 상태 Good(좌우 모두 H·L) · Normal(한쪽 가상 등) · Bad(좌우 X 3프레임 이상)'),
    ('4 후처리', '〃', '출력', 'post_status_l / post_status_r', '-', '차선 상태 X 없음 · H 실측 · L 유지 · V_H 가상(반대쪽 H 기준) · V_L 가상(반대쪽 L 기준). 창에서 H = 실선, L·V = 점선, X = 안 그림'),
    ('4 후처리', '〃', '출력', 'post_score_l / post_score_r', '0~10', '차선 점수 (0 = 없음)'),
    ('4 후처리', '〃', '출력', 'post_left0~3 / post_right0~3', 'm, -, 1/m, 1/m²', '최종 왼쪽·오른쪽 차선 [c0 c1 c2 c3] (창에 그리는 값). X 면 NaN'),
    ('4 후처리', '〃', '출력', 'post_center0~3', '〃', '중앙선 = 좌우 평균'),
    ('4 후처리', '〃', '출력', 'post_center_state', '코드', '0 없음 · 1 양쪽 · 2 왼쪽만 · 3 오른쪽만'),
    ('4 후처리', '〃', '출력', 'post_path0~3', '〃', '최종 진행 경로 (0x320 C0~C3 로 나가는 값, 없으면 중앙선)'),
    ('4 후처리', '〃', '출력', 'post_path_state', '코드', '0 없음 · 1 유효 · 2 유지 · 3 직진 보정 · 4 H 차선 확정'),
    ('4 후처리', '〃', '출력', 'post_path_cat', '코드', '1 H/H · 2 V_H · 3 V_L · 4 L · 5 H 확정 · 0 유효 아님'),
    ('계산', 'segment_view.py', '-', '차선곡률_1pm / 경로곡률_1pm', '1/m', 'X=3.5 m 에서 좌우 H·L 차선 곡률 평균 / 진행 경로 곡률 (+ 왼쪽). 상태기가 차선을 직선으로만 내면 차선곡률 = 0 → 선회·직선 구간은 경로곡률로 고름'),
    ('계산', 'segment_view.py', '-', 'calc_kappa_1pm', '1/m', 'X=3.5 m 에서 H·L 차선 곡률 평균 (+ 왼쪽으로 굽음). 반경 ≈ 1/|κ|. 선회·직선 구간 고르는 데 씀'),
    ('5 CAN 송신', 'lane_can_tx_node (/lane/post → can0 0x320)', '출력', 'can_hdr', '-', 'Byte0 헤더: 0xD9 = 활성(주행 요청) · 0x81 = 비활성'),
    ('5 CAN 송신', '〃', '출력', 'can_req', '코드', 'Byte2 Request: 2 = 주행 요청(status Good·Normal, 점수>0) · 0 = 명령 없음'),
    ('5 CAN 송신', '〃', '출력', 'can_conf', '-', 'Byte26 신뢰도'),
    ('5 CAN 송신', '〃', '출력', 'can_c0~c3', 'm, -, 1/m, 1/m²', 'Byte4~19 C0~C3 (float32 LE, 왼쪽 +, coef_scale 곱하고 가드 한계 |C0|≤3 |C1|≤2 |C2|,|C3|≤5 로 자름) — AURIX 가 조향에 쓰는 값'),
    ('5 CAN 송신', '〃', '출력', 'can_max_speed', 'km/h×100', 'Byte22~23 최대속도 (200 = 2 km/h)'),
    ('5 CAN 송신', '〃', '출력', 'can_valid_len', 'cm', 'Byte24~25 경로 유효 길이 (700 = 7 m)'),
    ('6 차량(AURIX)', 'candump 0x121 (AURIX → 버스)', '출력', 'AURIX_목표조향_deg', 'deg', 'AURIX 가 계산한 목표 조향각 (B0~1 s16 x0.1, 받은 C0~C3 와 자체 주시거리로 계산). 그 프레임 0x320 송신 시각 직전 값'),
    ('6 차량(AURIX)', 'candump 0x121', '출력', 'AURIX_실제조향_deg', 'deg', '조향 포텐셔미터로 잰 실제 조향각 (B2~3 s16 x0.1). 주의: 11-29 이후 센서가 약 -19.5° 에 고정된 적 있음 → ADC 가 안 움직이면 무의미'),
    ('6 차량(AURIX)', 'candump 0x127', '출력', '조향센서_ADC', '-', '조향 포텐셔미터 ADC 원값 (가운데 2797 · 오른쪽 -27° 1512 · 왼쪽 +27° 3896)'),
    ('6 차량(AURIX)', 'candump 0x131', '출력', 'AURIX_상태 / AURIX_제어권', '-', 'VM 상태 (자동 CAN · 수동 PS2 · 센터링 · 비상정지 · 고장) · 소유자 (CAN · PS2 · 없음). 자동 CAN 일 때만 0x320 으로 조향'),
    ('신뢰도', 'post · 0x320', '출력', '왼쪽_점수 / 오른쪽_점수 / 중앙_점수 / CAN_신뢰도', '0~10 / 0~100', '차선 점수 (0 = 없음, 10 = 최고), 중앙 점수 = min(좌, 우), CAN_신뢰도 = 0x320 Byte26'),
    ('전체_입출력.csv 열', '-', '-', '왼쪽_* 오른쪽_* 중앙_* 경로_*', '-', '= post_left / post_right / post_center / post_path (위 4 후처리 항목). C0 m(옆 거리) · C1 기울기 · C2 1/m · C3 1/m², Y 왼쪽 +'),
]


def write_defs(p):
    with open(p, 'w', newline='', encoding='utf-8-sig') as f:
        wr = csv.writer(f); wr.writerow(['단계', '노드 / 파일', '입력·출력', '열 이름 (구간_프레임값.csv)', '단위', '뜻'])
        wr.writerows(DEFS)


if __name__ == '__main__':
    main()
