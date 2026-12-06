#!/usr/bin/env python3
"""프레임별 수신·제어 확인 (2026-12-02): RGB 투입(화면 송신 프레임, 5 fps) → 칩 → 후보 → 상태기 → 후처리 → 0x320 송신 → CAN 수신(화면 노드)
각 프레임이 끝까지 처리돼 제어 명령(0x320)으로 나갔는지 · 단계별 지연 · 간격(끊김)을 CSV 로 남긴다.

사용: python3 ~/car_setup/frame_timing.py OUT [--res 폴더] [--period-ms 200]
  OUT = run_std_live / run_live / sim_vcan 기록 폴더 (chip.csv · cand/state/post.csv · can_tx.csv · rx_320.csv · candump.log)
결과 (기본 ~/Desktop/장연우/<OUT 이름>_수신제어/):
  프레임별_수신제어.csv · 요약_수신제어.csv · 열_정의.csv
기준 시각 = 메시지 header.stamp = RGB 를 칩에 넣은(카메라면 촬영) 순간의 시계 시각. 모든 단계가 같은 stamp 를 이어받으므로 단계별 지연 = 각 노드 수신 시각 - stamp.
조향각 = 그 프레임으로 처음 보낸 0x320 의 C0~C3 로 Pure Pursuit δ = atan(2·L·y(xla) / (xla² + y²)), 축거 L·주시 xla 는 화면 노드(viewer.log) 값 (기본 0.44 m · 2 m). Request 2 일 때만.
"""
import argparse, csv, glob, math, os, re, struct, statistics as stt
import numpy as np


def fnum(v):
    try: return float(v)
    except (TypeError, ValueError): return float('nan')


def rd(p): return list(csv.DictReader(open(p))) if os.path.exists(p) else []


def pct(v, q):
    v = sorted(x for x in v if not math.isnan(x))
    return v[min(len(v) - 1, int(round(q * (len(v) - 1))))] if v else float('nan')


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('out'); ap.add_argument('--res'); ap.add_argument('--period-ms', type=float, default=200.0)
    a = ap.parse_args(); out = os.path.abspath(a.out)
    res = a.res or os.path.join(os.path.expanduser('~/Desktop/장연우'), os.path.basename(out) + '_수신제어'); os.makedirs(res, exist_ok=True)
    segs = [out] if os.path.exists(os.path.join(out, 'post.csv')) else sorted(d for d in glob.glob(os.path.join(out, 'seg*')) if os.path.exists(os.path.join(d, 'post.csv')))
    post, state, cand, cantx, rx = [], [], [], [], []
    for d in segs:
        post += rd(f'{d}/post.csv'); state += rd(f'{d}/state.csv'); cand += rd(f'{d}/cand.csv'); cantx += rd(f'{d}/can_tx.csv'); rx += rd(f'{d}/rx_320.csv')
    if not rx: rx = rd(f'{out}/rx_320.csv')
    chip = rd(f'{out}/chip.csv')
    L, XLA = 0.44, 2.0
    for vl in glob.glob(f'{out}/viewer.log') + glob.glob(f'{out}/seg*/viewer.log'):
        m = re.search(r'축거 ([\d.]+) m · 주시 ([\d.]+) m', open(vl, errors='ignore').read())
        if m: L, XLA = float(m.group(1)), float(m.group(2)); break

    def by_frame(rows, key='frame'):
        d = {}
        for r in rows:
            f = r.get(key)
            if f not in (None, '', '-1') and int(fnum(f)) not in d: d[int(fnum(f))] = r
        return d
    P, S, C, K = by_frame([r for r in post if r.get('valid') in ('1', 'True', 'true')]), by_frame(state), by_frame(cand), by_frame(chip)
    TX = {}
    for r in cantx:
        f = int(fnum(r.get('frame', -1)))
        if f >= 0 and f not in TX: TX[f] = r
    rx_t = np.array([fnum(r['t']) for r in rx]); rx_seq = [int(fnum(r['seq'])) for r in rx]
    tx_all = sorted(fnum(r['t_s']) for r in cantx)

    def stamp(r): return int(r['sec']) + int(r['nsec']) * 1e-9 if r and r.get('sec') not in (None, '') else float('nan')

    frames = sorted(set(K) | set(P))
    rows, prev = [], {}
    for f in frames:
        k, c, s, p, tx = K.get(f, {}), C.get(f), S.get(f), P.get(f), TX.get(f)
        t0 = stamp(p) if p else (stamp(c) if c else float('nan'))
        dropped = k.get('dropped') == '1'
        lat_chip = fnum(k.get('latency_ms'))
        ms = lambda t: (t - t0) * 1000 if not (math.isnan(t) or math.isnan(t0)) else float('nan')
        t_c = fnum(c['t_recv']) if c else float('nan'); t_s = fnum(s['t_recv']) if s else float('nan'); t_p = fnum(p['t_recv']) if p else float('nan')
        t_tx = fnum(tx['t_s']) if tx else float('nan'); req = int(fnum(tx['req'])) if tx else None
        rxr = None
        if tx and len(rx_t):
            cnt = int(fnum(tx['count'])) % 256; i = int(np.searchsorted(rx_t, t_tx - 0.05))
            for j in range(i, min(i + 30, len(rx))):
                if rx_seq[j] == cnt and abs(rx_t[j] - t_tx) < 0.5: rxr = rx[j]; break
        t_rx = fnum(rxr['t']) if rxr else float('nan')
        cc = [fnum(rxr[f'c{i}']) for i in range(4)] if rxr else [float('nan')] * 4
        delta = float('nan')
        if rxr and int(fnum(rxr['req'])) == 2 and not any(math.isnan(v) for v in cc):
            y = cc[0] + cc[1] * XLA + cc[2] * XLA ** 2 + cc[3] * XLA ** 3; delta = math.degrees(math.atan(2 * L * y / (XLA ** 2 + y * y)))
        # 판정
        if dropped: verdict = '칩에서 버림'
        elif not p: verdict = '후처리 없음'
        elif not tx: verdict = '0x320 송신 없음'
        elif rx and not rxr: verdict = 'CAN 수신 못 찾음'
        elif req == 2: verdict = '수신·제어 (Request 2)'
        else: verdict = '수신·명령 없음 (Request 0)'
        gap = lambda key, t: ((t - prev[key]) * 1000 if key in prev and not math.isnan(t) else float('nan'))
        g_in, g_post, g_tx = gap('in', t0), gap('post', t_p), gap('tx', t_tx)
        for key, t in (('in', t0), ('post', t_p), ('tx', t_tx)):
            if not math.isnan(t): prev[key] = t
        stl = p.get('status') if p else ''
        rows.append(dict(frame=f, rgb_file=f"{int(fnum(k['rgb'])):06d}.png" if k.get('rgb') not in (None, '') else '',
                         RGB투입_시각_s=f'{t0:.3f}' if not math.isnan(t0) else '',
                         칩발행_ms=lat_chip, 후보수신_ms=ms(t_c), 상태기수신_ms=ms(t_s), 후처리수신_ms=ms(t_p), CAN첫송신_ms=ms(t_tx), CAN수신_ms=ms(t_rx),
                         후처리_to_송신_ms=(t_tx - t_p) * 1000 if not (math.isnan(t_tx) or math.isnan(t_p)) else float('nan'),
                         입력간격_ms=g_in, 후처리간격_ms=g_post, 송신간격_ms=g_tx,
                         status={'1': 'Good', '2': 'Normal', '3': 'Bad'}.get(stl, stl),
                         CAN_req='' if req is None else req, CAN_신뢰도=rxr['conf'] if rxr else '',
                         CAN_C0=cc[0], CAN_C1=cc[1], CAN_C2=cc[2], CAN_C3=cc[3], 조향각_deg=delta,
                         CRC_정상=rxr['crc_ok'] if rxr else '', 판정=verdict))

    cols = list(rows[0].keys())
    fmt = lambda v: '' if isinstance(v, float) and math.isnan(v) else (f'{v:.6g}' if isinstance(v, float) else v)
    with open(f'{res}/프레임별_수신제어.csv', 'w', newline='', encoding='utf-8-sig') as fh:
        w = csv.DictWriter(fh, cols); w.writeheader(); [w.writerow({k: fmt(v) for k, v in r.items()}) for r in rows]

    # 요약
    n = len(rows); col = lambda k: [r[k] for r in rows if isinstance(r[k], float) and not math.isnan(r[k])]
    from collections import Counter
    vc = Counter(r['판정'] for r in rows)
    t_in = [fnum(r['RGB투입_시각_s']) for r in rows if r['RGB투입_시각_s']]
    dur = (max(t_in) - min(t_in)) if t_in else float('nan')
    tx_iv = np.diff(tx_all) * 1000 if len(tx_all) > 1 else np.array([])
    S_ = []
    add = lambda k, v, u='', note='': S_.append([k, fmt(v) if isinstance(v, float) else v, u, note])
    add('기록 폴더', out); add('프레임 수 (RGB 투입)', n, '장'); add('기록 길이', dur, 's')
    add('입력 fps', (n - 1) / dur if dur else float('nan'), 'fps', f'목표 {1000 / a.period_ms:g} fps (화면 송신 프레임)')
    for k in ['수신·제어 (Request 2)', '수신·명령 없음 (Request 0)', '칩에서 버림', '후처리 없음', '0x320 송신 없음', 'CAN 수신 못 찾음']:
        add(f'판정: {k}', vc.get(k, 0), '프레임', f'{vc.get(k, 0) / n * 100:.1f} %')
    add('끝까지 처리돼 0x320 으로 나간 프레임', vc.get('수신·제어 (Request 2)', 0) + vc.get('수신·명령 없음 (Request 0)', 0), '프레임', '누락 = 프레임 수 - 이 값')
    for k, nm in [('칩발행_ms', 'RGB 투입 → 칩 발행'), ('후처리수신_ms', 'RGB 투입 → 후처리 완료'), ('CAN첫송신_ms', 'RGB 투입 → 0x320 첫 송신'),
                  ('CAN수신_ms', 'RGB 투입 → CAN 수신(화면 노드)'), ('후처리_to_송신_ms', '후처리 완료 → 0x320 송신')]:
        v = col(k); add(f'지연 {nm} 중앙 / p95 / 최대', f'{pct(v, .5):.0f} / {pct(v, .95):.0f} / {max(v) if v else float("nan"):.0f}', 'ms', f'{len(v)} 프레임')
    for k, nm in [('입력간격_ms', 'RGB 투입'), ('후처리간격_ms', '후처리 결과'), ('송신간격_ms', '새 프레임 0x320')]:
        v = col(k); add(f'간격 {nm} 중앙 / 최대', f'{pct(v, .5):.0f} / {max(v) if v else float("nan"):.0f}', 'ms',
                       f'{a.period_ms * 1.5:.0f} ms 넘음 {sum(x > a.period_ms * 1.5 for x in v)}회 · 500 ms 넘음 {sum(x > 500 for x in v)}회')
    if len(tx_iv): add('0x320 전체 송신 간격 중앙 / 최대 · 빈도', f'{np.median(tx_iv):.1f} / {tx_iv.max():.1f} · {len(tx_all) / ((tx_all[-1] - tx_all[0]) or 1):.1f} Hz', 'ms', f'0x320 총 {len(tx_all)}프레임 (반복 송신 포함)')
    crc = [r['CRC_정상'] for r in rows if r['CRC_정상'] != '']
    add('CAN 수신 CRC 틀림', sum(c != '1' for c in crc), '프레임', f'수신 확인 {len(crc)} 프레임 중')
    d = col('조향각_deg'); add('조향각 (Request 2) 중앙 / 최소 / 최대', f'{pct(d, .5):.2f} / {min(d) if d else float("nan"):.2f} / {max(d) if d else float("nan"):.2f}', 'deg', f'축거 {L} m · 주시 {XLA} m, + = 왼쪽')
    ok = vc.get('칩에서 버림', 0) + vc.get('후처리 없음', 0) + vc.get('0x320 송신 없음', 0) + vc.get('CAN 수신 못 찾음', 0) == 0
    add('결론', ('모든 프레임이 화면 송신 프레임 속도로 수신·후처리돼 0x320 으로 나감' if ok else '누락 프레임 있음 → 프레임별 판정 열 참고'))
    with open(f'{res}/요약_수신제어.csv', 'w', newline='', encoding='utf-8-sig') as fh:
        w = csv.writer(fh); w.writerow(['항목', '값', '단위', '비고']); w.writerows(S_)
    D = [('frame', '프레임 번호 (모든 단계를 잇는 키)'), ('rgb_file', '칩에 넣은 RGB 파일'),
         ('RGB투입_시각_s', 'RGB 를 칩에 넣은 시계 시각 (카메라면 촬영·수신 시각) = 기준 0 ms'),
         ('칩발행_ms', '기준 → 칩이 차선 확률맵 발행 (chip.csv latency)'), ('후보수신_ms', '기준 → lane_cand_node 처리 끝 (후보 발행) 시각'),
         ('상태기수신_ms', '기준 → lane_state_node 출력 수신'), ('후처리수신_ms', '기준 → lane_post_node 출력(/lane/post) 수신 = 후처리 완료'),
         ('CAN첫송신_ms', '기준 → 이 프레임 결과로 처음 보낸 0x320 (can_tx.csv)'), ('CAN수신_ms', '기준 → 화면 노드가 CAN(vcan0/can0) 에서 그 0x320 을 받은 시각 (rx_320.csv, 같은 seq)'),
         ('후처리_to_송신_ms', '후처리 완료 → 0x320 송신 (SEND_ON_NEW=1 이면 거의 0, 예전 20 Hz 주기면 0~50)'),
         ('입력간격_ms / 후처리간격_ms / 송신간격_ms', '앞 프레임과의 간격. 5 fps 면 200 ms 근처가 정상, 크면 끊김'),
         ('status', '후처리 종합 상태 Good / Normal / Bad'), ('CAN_req', '0x320 Request: 2 = 주행 요청(제어) · 0 = 명령 없음'),
         ('CAN_신뢰도', '0x320 Byte26'), ('CAN_C0~C3', '받은 0x320 의 경로 계수 (Y = C0 + C1·X + C2·X² + C3·X³, 왼쪽 +)'),
         ('조향각_deg', f'받은 C0~C3 로 계산한 조향 명령 (Pure Pursuit, 축거 {L} m · 주시 {XLA} m, + 왼쪽). Request 2 일 때만. AURIX 실제 계산은 펌웨어 주시거리(속도×0.6 s) 사용'),
         ('CRC_정상', '받은 0x320 CRC 맞음 1'), ('판정', '수신·제어 (Request 2) / 수신·명령 없음 (Request 0) / 칩에서 버림 / 후처리 없음 / 0x320 송신 없음 / CAN 수신 못 찾음')]
    with open(f'{res}/열_정의.csv', 'w', newline='', encoding='utf-8-sig') as fh:
        w = csv.writer(fh); w.writerow(['열', '뜻']); w.writerows(D)
    print(f'결과: {res}/ (프레임별_수신제어.csv · 요약_수신제어.csv · 열_정의.csv)')
    for r in S_: print('  ' + ' · '.join(str(x) for x in r if x != ''))


if __name__ == '__main__':
    main()
