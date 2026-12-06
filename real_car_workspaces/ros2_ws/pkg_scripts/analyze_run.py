#!/usr/bin/env python3
"""analyze_run.py (2026-11-30): run_live 한 번(OUT 폴더)의 기록을 분석해서 OUT/분석/ 에 보고서·그래프·담당자별 CSV 를 만든다.
여러 OUT 을 주면 마지막에 모드 비교표(디버깅 vs 제어)를 찍고 첫 OUT 의 분석/모드비교.md 로 저장.
사용: python3 analyze_run.py OUT [OUT2 ...]
입력: OUT/chip.csv (카메라·칩 프레임), OUT/seg*/analysis/{topics,lane,can,aurix,gps}.csv (analysis_logger), OUT/seg*/params.txt, OUT/ros_arch.txt
판정 기준은 아래 CRIT (가정값, 보고 때 같이 표시)."""
import os, sys, glob, math, re, warnings
warnings.filterwarnings('ignore')
import numpy as np, pandas as pd
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager

for f in ('NanumGothic', 'Noto Sans CJK KR', 'Noto Sans KR', 'UnDotum', 'Noto Sans CJK JP'):   # 이 PC: NotoSansCJK.ttc 가 JP 이름으로 등록됨 (한글 글꼴 포함)
    if any(f in x.name for x in font_manager.fontManager.ttflist): plt.rcParams['font.family'] = f; break
plt.rcParams['axes.unicode_minus'] = False

CRIT = dict(post_hz_min=4.5,          # /lane/post 최소 주기 (카메라 5 fps 설정)
            gap_max_s=0.5,            # 데이터 끊김: 이 이상 새 값이 없으면 끊김
            e2e_p95_max_ms=400.0,     # 카메라 촬영 → 0x320 송신 지연 p95
            can_iv_max_ms=75.0)       # 0x320 송신 간격 (20 Hz = 50 ms) 최대 허용


def rd(p):
    try: return pd.read_csv(p, low_memory=False)
    except Exception: return None


def cat(out, name):
    fs = sorted(glob.glob(f'{out}/seg*/analysis/{name}'))
    ds = [d.assign(seg=os.path.basename(os.path.dirname(os.path.dirname(f)))) for f in fs if (d := rd(f)) is not None and len(d)]
    return pd.concat(ds, ignore_index=True) if ds else None


def q(x, p): x = np.asarray(x, float); x = x[np.isfinite(x)]; return float(np.percentile(x, p)) if x.size else float('nan')


def params(out):
    m = {}
    for f in sorted(glob.glob(f'{out}/seg*/params.txt')):
        for tok in open(f).read().split():
            if '=' in tok: k, v = tok.split('=', 1); m.setdefault(k, v)
    inf = f'{out}/infer.txt'
    if os.path.exists(inf): m.setdefault('INFER', open(inf).read().strip().split('=')[-1])
    return m


def analyze(out):
    out = os.path.abspath(out); R = os.path.join(out, '분석'); os.makedirs(R, exist_ok=True)
    P = params(out); mode = {'1': '디버깅(RGB 기록)', '0': '제어(기록 최소)'}.get(P.get('DEBUG', ''), '모름(예전 기록)')
    S = dict(run=os.path.basename(out), mode=mode, infer=P.get('INFER', '?'))
    md = [f'# 실차 시험 분석: {S["run"]}', '', f'- 모드: **{mode}** · 추론: {S["infer"]} · 파라미터: ' + ' '.join(f'{k}={v}' for k, v in P.items() if k not in ('start',)), '']

    # ---- 1. 카메라 프레임 (chip.csv)
    ch = rd(f'{out}/chip.csv')
    md += ['## 1. 카메라 프레임', '']
    if ch is not None and len(ch):
        ok = ch[ch.dropped == 0]; dur = ch.t_capture_s.max() - ch.t_capture_s.min()
        cs = ch.cam_seq.dropna().astype(int).sort_values().diff().dropna()
        S.update(cam_frames=len(ch), cam_pub=len(ok), cam_fps=len(ok) / dur if dur > 0 else np.nan, cam_drop=int((ch.dropped == 1).sum()),
                 cam_nocam=int((ch.dropped == 2).sum()), cam_skip=int((cs[cs > 1] - 1).sum()), chip_lat_med=q(ok.latency_ms, 50), chip_lat_p95=q(ok.latency_ms, 95), chip_lat_max=q(ok.latency_ms, 100))
        md += [f'| 항목 | 값 |', '|---|---|', f'| 기록 시간 | {dur:.0f} s |', f'| 처리·발행 프레임 | {S["cam_pub"]} / {S["cam_frames"]} (**{S["cam_fps"]:.2f} fps**) |',
               f'| 칩 밀려 버림 / 카메라 프레임 없음 | {S["cam_drop"]} / {S["cam_nocam"]} |', f'| 처리 못 하고 지나간 카메라 장 | {S["cam_skip"]} |',
               f'| 촬영→확률맵 발행 지연 중앙/p95/최대 | {S["chip_lat_med"]:.0f} / {S["chip_lat_p95"]:.0f} / {S["chip_lat_max"]:.0f} ms |', '']
    else: md += ['chip.csv 없음 (예전 제어 모드 기록에는 없음).', '']

    top, lane, can, aur, gps = (cat(out, n) for n in ('topics.csv', 'lane.csv', 'can.csv', 'aurix.csv', 'gps.csv'))
    if top is None and lane is None:
        md += ['analysis_logger 기록 없음 (2026-11-30 이전 실행).']; open(f'{R}/보고서.md', 'w').write('\n'.join(md)); return S
    t0 = min(x for x in [top.t_recv.min() if top is not None else np.inf, lane.t_post_recv.min() if lane is not None else np.inf] if np.isfinite(x))

    # ---- 2. 노드 수행 주기 (topics.csv)
    md += ['## 2. ROS 노드 수행 주기 (받은 시각 기준)', '', '| 토픽 | 발행 노드 | 개수 | 주기 Hz | 간격 중앙/p95/최대 ms | 끊김(>' + f'{CRIT["gap_max_s"]:g} s) | 발행→수신 지연 중앙 ms |', '|---|---|---|---|---|---|---|']
    owner = {'/lane/candidates': 'lane_cand_node', '/lane/state': 'lane_state_node', '/lane/post': 'lane_post_node', '/lane/can_tx': 'lane_can_tx_node (0x320 송신 20 Hz)',
             '/gps1/fix': 'F9P 드라이버', '/gps_tracker/pp_debug': 'gps_waypoint_tracker', '/filtered_steering_angle1': 'gps_waypoint_tracker',
             '/heading/gps_only_pose': 'hfi_a9_gps_ros2_node', '/navpvt': 'F9P 드라이버'}
    rates = {}
    if top is not None:
        for tp, g in top.groupby('topic'):
            iv = []
            for _, gg in g.groupby('seg'): iv += list(np.diff(np.sort(gg.t_recv.values)) * 1000)
            iv = np.array(iv); span = sum(gg.t_recv.max() - gg.t_recv.min() for _, gg in g.groupby('seg'))
            hz = (len(g) - g.seg.nunique()) / span if span > 0 else np.nan
            lat = (g.t_recv - g.stamp_s) * 1000 if g.stamp_s.notna().any() else pd.Series(dtype=float)
            rates[tp] = dict(hz=hz, med=q(iv, 50), p95=q(iv, 95), mx=q(iv, 100), gaps=int((iv > CRIT['gap_max_s'] * 1000).sum()))
            md.append(f'| {tp} | {owner.get(tp, "?")} | {len(g)} | {hz:.2f} | {q(iv, 50):.0f} / {q(iv, 95):.0f} / {q(iv, 100):.0f} | {rates[tp]["gaps"]} | {q(lat, 50):.0f} |')
    md.append('')

    # ---- 3. 데이터 끊김·지연·제어 적정성
    md += ['## 3. 데이터 끊김 · 지연 · 제어 적정성', '']
    if lane is not None:
        fr = lane.frame.sort_values().diff().dropna(); v = lane[lane.valid == 1]
        S.update(post_n=len(lane), post_valid=len(v), post_frame_skip=int((fr[fr > 1] - 1).sum()), cam2post_med=q(lane.cam_to_post_ms, 50), cam2post_p95=q(lane.cam_to_post_ms, 95),
                 post_hz=rates.get('/lane/post', {}).get('hz', np.nan), post_gaps=rates.get('/lane/post', {}).get('gaps', 0), post_maxgap_ms=rates.get('/lane/post', {}).get('mx', np.nan),
                 good=int((v.status == 1).sum()), normal=int((v.status == 2).sum()), bad=int((v.status == 3).sum()))
        md += [f'- /lane/post {S["post_n"]}장 (유효 {S["post_valid"]}) · 빠진 프레임 번호 {S["post_frame_skip"]} · Good/Normal/Bad = {S["good"]}/{S["normal"]}/{S["bad"]}',
               f'- 촬영 → 후처리 결과 지연 중앙 {S["cam2post_med"]:.0f} ms · p95 {S["cam2post_p95"]:.0f} ms']
        tx = top[top.topic == '/lane/can_tx'] if top is not None else None
        if tx is not None and len(tx):
            st = lane.set_index('frame').stamp_s; st = st[~st.index.duplicated()]
            e2e = (tx.t_recv.values - st.reindex(pd.to_numeric(tx.frame, errors='coerce').values).values) * 1000
            S.update(e2e_med=q(e2e, 50), e2e_p95=q(e2e, 95), e2e_max=q(e2e, 100))
            md.append(f'- 촬영 → 0x320 송신(그 프레임 값이 실려 나간 시각) 지연 중앙 {S["e2e_med"]:.0f} · p95 {S["e2e_p95"]:.0f} · 최대 {S["e2e_max"]:.0f} ms (0x320 은 20 Hz 라 같은 프레임 값을 여러 번 보냄)')
    if can is not None:
        c0 = can[can.id.astype(str) == '320'].sort_values('t_bus'); iv = np.diff(c0.t_bus.values) * 1000
        S.update(c320_n=len(c0), c320_req2=float((c0.req == 2).mean() * 100) if len(c0) else np.nan, c320_iv_med=q(iv, 50), c320_iv_max=q(iv, 100), c320_crc_bad=int((c0.crc_ok == 0).sum()),
                 c320_seq_brk=int(((c0.seq.diff() % 256) != 1).sum() - 1) if len(c0) else 0)
        md.append(f'- 0x320 {S["c320_n"]}개 · Request 2 비율 {S["c320_req2"]:.1f}% · 간격 중앙 {S["c320_iv_med"]:.1f} / 최대 {S["c320_iv_max"]:.0f} ms · CRC 틀림 {S["c320_crc_bad"]} · Seq 끊김 {S["c320_seq_brk"]}')
    spd = np.nan
    if aur is not None:
        a = aur[aur.id.astype(str) == '130']; spd = q(a.speed_kph[a.speed_kph > 0.3], 50) if len(a) else np.nan
    S['speed_med_kph'] = spd
    chk = []
    if 'post_hz' in S: chk.append(('후처리 주기', f'{S["post_hz"]:.2f} Hz', f'≥ {CRIT["post_hz_min"]} Hz', S['post_hz'] >= CRIT['post_hz_min']))
    if 'post_maxgap_ms' in S: chk.append(('후처리 최대 끊김', f'{S["post_maxgap_ms"]:.0f} ms', f'< {CRIT["gap_max_s"] * 1000:.0f} ms', S['post_maxgap_ms'] < CRIT['gap_max_s'] * 1000))
    if 'e2e_p95' in S: chk.append(('촬영→0x320 지연 p95', f'{S["e2e_p95"]:.0f} ms', f'< {CRIT["e2e_p95_max_ms"]:.0f} ms', S['e2e_p95'] < CRIT['e2e_p95_max_ms']))
    if 'c320_iv_max' in S: chk.append(('0x320 최대 간격', f'{S["c320_iv_max"]:.0f} ms', f'< {CRIT["can_iv_max_ms"]:.0f} ms', S['c320_iv_max'] < CRIT['can_iv_max_ms']))
    if chk:
        md += ['', '| 판정 항목 | 측정 | 기준(가정) | 결과 |', '|---|---|---|---|'] + [f'| {a} | {b} | {c} | {"적정" if d else "**미달**"} |' for a, b, c, d in chk]
        S['verdict'] = '적정' if all(d for *_, d in chk) else '미달 있음'
    if math.isfinite(spd) and 'e2e_med' in S:
        md.append(f'\n- 주행 속도 중앙 {spd:.1f} km/h 에서 촬영→송신 지연 중앙 {S["e2e_med"]:.0f} ms 동안 이동 거리 {spd / 3.6 * S["e2e_med"] / 1000:.2f} m (주시 거리와 비교)')
    md.append('')

    # ---- 4. 카메라 vs GPS 부호
    if can is not None:
        a = can[(can.id.astype(str) == '320') & (can.req == 2)].sort_values('t_bus'); b = can[(can.id.astype(str) == '321') & (can.req == 2)].sort_values('t_bus')
        if len(a) > 20 and len(b) > 20:
            m = pd.merge_asof(a[['t_bus', 'y_la']], b[['t_bus', 'y_la']], on='t_bus', tolerance=0.1, direction='nearest', suffixes=('_cam', '_gps')).dropna()
            m = m[(m.y_la_cam.abs() > 0.05) & (m.y_la_gps.abs() > 0.05)]
            if len(m) > 10:
                S['sign_agree'] = float((np.sign(m.y_la_cam) == np.sign(m.y_la_gps)).mean() * 100)
                md += ['## 4. 카메라(0x320) · GPS(0x321) 부호', '', f'- 둘 다 활성인 {len(m)}개: 주시점 횡위치 부호 일치 **{S["sign_agree"]:.1f}%** · 상관 {np.corrcoef(m.y_la_cam, m.y_la_gps)[0, 1]:+.2f}', '']

    # ---- 담당자별 CSV·그래프
    T = lambda s: s - t0
    if lane is not None:
        L = lane.sort_values('t_post_recv').copy(); L['t'] = T(L.t_post_recv)
        if aur is not None:
            a = aur[aur.id.astype(str) == '130'][['t_bus', 'steer_deg', 'speed_kph']].sort_values('t_bus').rename(columns={'t_bus': 't_post_recv', 'steer_deg': 'aurix_steer_deg'})
            L = pd.merge_asof(L.sort_values('t_post_recv'), a, on='t_post_recv', direction='backward', tolerance=0.2)
        if gps is not None:
            g = gps[gps.src == 'pp'][['t_recv', 'heading_enu_deg', 'hpe_alpha_deg', 'pp_raw_deg', 'la_x', 'la_y']].sort_values('t_recv').rename(columns={'t_recv': 't_post_recv'})
            g = g.rename(columns={'heading_enu_deg': 'gps_heading_enu_deg', 'hpe_alpha_deg': 'gps_hpe_deg', 'pp_raw_deg': 'gps_pp_deg', 'la_x': 'gps_la_x', 'la_y': 'gps_la_y'})
            L = pd.merge_asof(L, g, on='t_post_recv', direction='backward', tolerance=0.5)
        if can is not None:
            b = can[can.id.astype(str) == '321'][['t_bus', 'req', 'c0', 'c1', 'y_la', 'hpe_deg', 'pp_deg']].sort_values('t_bus')
            b = b.rename(columns={'t_bus': 't_post_recv', 'req': 'gps321_req', 'c0': 'gps321_c0', 'c1': 'gps321_c1', 'y_la': 'gps321_y_la', 'hpe_deg': 'gps321_hpe_deg', 'pp_deg': 'gps321_pp_deg'})
            L = pd.merge_asof(L, b, on='t_post_recv', direction='backward', tolerance=0.2)
        for c in ('aurix_steer_deg', 'speed_kph', 'gps_heading_enu_deg', 'gps_hpe_deg', 'gps_pp_deg', 'gps_la_x', 'gps_la_y', 'gps321_req', 'gps321_c0', 'gps321_c1', 'gps321_y_la', 'gps321_hpe_deg', 'gps321_pp_deg'):
            if c not in L: L[c] = np.nan
        base = ['t', 'frame', 'valid', 'status', 'confidence_pct', 'center_score']
        L[base + ['center_c0', 'center_c1', 'center_c2', 'center_c3', 'left_c0', 'left_c1', 'left_c2', 'left_c3', 'right_c0', 'right_c1', 'right_c2', 'right_c3', 'cmd_pp_deg', 'aurix_steer_deg', 'speed_kph']].to_csv(f'{R}/장연우_중앙좌우차선_조향_신뢰도.csv', index=False)
        L[base + ['center_c0', 'center_c1', 'cmd_pp_deg', 'cmd_y_la', 'cmd_hpe_deg', 'gps_heading_enu_deg', 'gps_hpe_deg', 'gps_la_x', 'gps_la_y', 'gps_pp_deg', 'gps321_req', 'gps321_c0', 'gps321_c1', 'gps321_y_la', 'gps321_hpe_deg', 'gps321_pp_deg', 'aurix_steer_deg']].to_csv(f'{R}/손보민_신뢰도_헤딩_HPE_GPS주시점.csv', index=False)
        L[base + ['n_cand', 'L1_c0', 'L1_c1', 'L1_conf', 'R1_c0', 'R1_c1', 'R1_conf', 'sel_srcL', 'sel_srcR', 'selL_c0', 'selL_c1', 'selR_c0', 'selR_c1', 'left_c0', 'left_c1', 'right_c0', 'right_c1']].to_csv(f'{R}/kbc8905_L1R1_선택전후_C0C1.csv', index=False)

        def fig(name, panels):
            f, ax = plt.subplots(len(panels), 1, figsize=(14, 2.6 * len(panels)), sharex=True)
            for a_, (title, cols) in zip(np.atleast_1d(ax), panels):
                for c, lab in cols:
                    if c in L and L[c].notna().any(): a_.plot(L.t.to_numpy(float), L[c].to_numpy(float), '.-', ms=2, lw=0.8, label=lab)
                a_.set_title(title, fontsize=10, loc='left'); a_.grid(alpha=0.3); a_.legend(fontsize=8, loc='upper right')
            np.atleast_1d(ax)[-1].set_xlabel('시간 (s, 기록 시작 기준)'); f.suptitle(f'{S["run"]} · {mode}', fontsize=11); f.tight_layout(); f.savefig(f'{R}/{name}', dpi=110); plt.close(f)
        fig('장연우_시간역.png', [('차선 C0 (m, 왼쪽 +)', [('center_c0', '중앙선'), ('left_c0', '왼쪽 차선'), ('right_c0', '오른쪽 차선')]),
                               ('조향각 (deg, 왼쪽 +)', [('cmd_pp_deg', '카메라 명령 (PP, 0x320 경로)'), ('aurix_steer_deg', 'AURIX 실제 (0x130)')]),
                               ('신뢰도', [('confidence_pct', '0x320 Confidence (center_score×10)')])])
        fig('손보민_시간역.png', [('신뢰도', [('confidence_pct', '0x320 Confidence')]), ('중앙선 C0 (m) · C1', [('center_c0', 'C0'), ('center_c1', 'C1')]),
                               ('조향각 (deg, 왼쪽 +)', [('cmd_pp_deg', '카메라 PP'), ('gps321_pp_deg', 'GPS 0x321 PP'), ('gps_pp_deg', 'GPS 추종기 PP raw'), ('aurix_steer_deg', 'AURIX 실제')]),
                               ('차체 헤딩 (deg, ENU 동 0·반시계 +)', [('gps_heading_enu_deg', 'GPS 추종기 헤딩')]),
                               ('Heading point error (deg, 왼쪽 +)', [('cmd_hpe_deg', '카메라 주시점'), ('gps321_hpe_deg', 'GPS 0x321 주시점'), ('gps_hpe_deg', 'GPS 추종기 alpha')]),
                               ('GPS 0x321 C0 (m) · C1', [('gps321_c0', 'C0'), ('gps321_c1', 'C1')])])
        fig('kbc8905_시간역.png', [('왼쪽 C0 (m): 선택 전 L1 vs 선택 후', [('L1_c0', 'L1 후보'), ('selL_c0', '선택 후 (state)'), ('left_c0', '후처리 최종')]),
                                 ('왼쪽 C1', [('L1_c1', 'L1 후보'), ('selL_c1', '선택 후'), ('left_c1', '후처리 최종')]),
                                 ('오른쪽 C0 (m): 선택 전 R1 vs 선택 후', [('R1_c0', 'R1 후보'), ('selR_c0', '선택 후 (state)'), ('right_c0', '후처리 최종')]),
                                 ('오른쪽 C1', [('R1_c1', 'R1 후보'), ('selR_c1', '선택 후'), ('right_c1', '후처리 최종')])])
        md += ['## 5. 담당자별 자료 (이 폴더)', '', '- 장연우: `장연우_중앙좌우차선_조향_신뢰도.csv` · `장연우_시간역.png`',
               '- 손보민: `손보민_신뢰도_헤딩_HPE_GPS주시점.csv` · `손보민_시간역.png`', '- kbc8905: `kbc8905_L1R1_선택전후_C0C1.csv` · `kbc8905_시간역.png`', '- 타이밍: `타이밍.png`', '']
    # 타이밍 그래프
    f, ax = plt.subplots(3, 1, figsize=(14, 7.5))
    if ch is not None and len(ch): ax[0].hist(ch[ch.dropped == 0].latency_ms.to_numpy(float), 60); ax[0].set_title('촬영→확률맵 발행 지연 (ms)', loc='left', fontsize=10)
    if top is not None:
        for tp in ('/lane/post', '/gps1/fix', '/gps_tracker/pp_debug'):
            g = top[top.topic == tp].sort_values('t_recv')
            if len(g) > 2: ax[1].plot(T(g.t_recv.values[1:]), np.diff(g.t_recv.values) * 1000, '.', ms=2, label=tp)
        ax[1].set_title('토픽 간격 (ms)', loc='left', fontsize=10); ax[1].legend(fontsize=8); ax[1].set_yscale('log')
    if can is not None:
        for i in ('320', '321'):
            g = can[can.id.astype(str) == i].sort_values('t_bus')
            if len(g) > 2: ax[2].plot(T(g.t_bus.values[1:]), np.diff(g.t_bus.values) * 1000, '.', ms=2, label=f'0x{i}')
        ax[2].set_title('CAN 간격 (ms)', loc='left', fontsize=10); ax[2].legend(fontsize=8)
    for a_ in ax: a_.grid(alpha=0.3)
    f.tight_layout(); f.savefig(f'{R}/타이밍.png', dpi=110); plt.close(f)

    # ---- ROS 아키텍처
    arch = f'{out}/ros_arch.txt'
    if os.path.exists(arch):
        md += ['## 6. ROS 아키텍처 (실행 중 스냅샷 + 측정 주기)', '', '| 노드 | 발행 (측정 Hz) | 구독 |', '|---|---|---|']
        node = None; sec = None; pubs, subs = {}, {}
        for ln in open(arch):
            s_ = ln.rstrip()
            if s_.startswith('/') and not s_.startswith('  '): node = s_.strip(); pubs[node], subs[node] = [], []; sec = None
            elif s_.strip() in ('Publishers:', 'Subscribers:'): sec = s_.strip()
            elif s_.strip().endswith(':'): sec = None
            elif node and sec and ':' in s_:
                tp = s_.strip().split(':')[0]
                if tp in ('/rosout', '/parameter_events'): continue
                (pubs if sec == 'Publishers:' else subs)[node].append(tp)
        for n_ in pubs:
            pp = ', '.join(f'{t} ({rates[t]["hz"]:.1f})' if t in rates else t for t in pubs[n_]); md.append(f'| {n_} | {pp} | {", ".join(subs[n_])} |')
        md.append('')
    open(f'{R}/보고서.md', 'w').write('\n'.join(md))
    print(f'  분석 → {R}/보고서.md (+ 그래프·담당자별 CSV)')
    return S


if __name__ == '__main__':
    outs = [a for a in sys.argv[1:] if os.path.isdir(a)]
    if not outs: sys.exit('사용: analyze_run.py OUT [OUT2 ...]')
    rows = [analyze(o) for o in outs]
    keys = [('mode', '모드'), ('infer', '추론'), ('cam_fps', '카메라 처리 fps'), ('cam_drop', '칩 밀려 버림'), ('cam_skip', '지나간 카메라 장'), ('chip_lat_med', '촬영→확률맵 중앙 ms'),
            ('post_hz', '후처리 Hz'), ('post_maxgap_ms', '후처리 최대 끊김 ms'), ('post_gaps', '끊김 횟수'), ('cam2post_med', '촬영→후처리 중앙 ms'), ('e2e_med', '촬영→0x320 중앙 ms'),
            ('e2e_p95', '촬영→0x320 p95 ms'), ('c320_req2', '0x320 Request2 %'), ('c320_iv_max', '0x320 최대 간격 ms'), ('verdict', '판정')]
    tab = ['| 항목 | ' + ' | '.join(r['run'] for r in rows) + ' |', '|---|' + '---|' * len(rows)]
    for k, lab in keys:
        tab.append(f'| {lab} | ' + ' | '.join((f'{r[k]:.1f}' if isinstance(r.get(k), float) else str(r.get(k, '-'))) for r in rows) + ' |')
    print('\n'.join(tab))
    if len(rows) > 1: open(os.path.join(os.path.abspath(outs[0]), '분석', '모드비교.md'), 'w').write('# 모드 비교\n\n' + '\n'.join(tab) + '\n')
