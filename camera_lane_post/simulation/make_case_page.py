#!/usr/bin/env python3
"""결과/20261202_2348_케이스_페이지/케이스80/index.html : 케이스 카드 80장 + 한눈에 보는 표 (브라우저로 열기)"""
import html, pandas as pd, numpy as np
import case_rules as CR
T = pd.read_csv('결과/20261202_2348_케이스_페이지/케이스80/결과표.csv')
NOTE = {
 'N05': '설계는 "한쪽만 약해짐"이었지만 실제 영상(σ28 노이즈)에서는 양쪽 다 검출이 사라지고 T7 예측(L/L)만 남음 → Bad 가 맞는 판정. 기존은 계속 Good.',
 'N06': '설계는 Normal 이었지만 x2.2 과노출에서 양쪽 다 검출 없음(L/L) → Bad 가 맞음. 기존은 Good.',
 'N11': '±14 px 진동에도 양쪽 실측(H/H)이 유지되고 경로 오차 최대 0.04 m → Good 이 맞음 (Normal 로 둘 이유 없음).',
 'N12': '2° 기울어짐에도 H/H·오차 작음 → Good 이 맞음.',
 'N26': '3장마다 1장 지워도 1장 끊김은 Good 유지 규칙(G02)에 걸려 Good. 깜빡임 규칙(N41)이 걸릴 만큼 Normal 이 안 생김.',
 'B19': '격자 가짜 선: 첫 Bad 가 2.0 s (시한 1.2 s 넘김). 후보 4개 이상 규칙의 시한 1.0 s 가 늦게 걸림 → 후보 4개 이상은 0.6 s 로 줄이는 것을 제안.',
 'B21': '판정 표시는 Normal 이 많지만 1.0 s 에 Bad (유지 1.0 s 시한) → 시한 안.',
 'B22': '점수 5 가상 차선은 1.0 s 에 Bad (시한 안).',
 'B01': '기존: 화면이 꺼져도 T7 예측(L/L)을 Good 으로 셈 → 4 s 내내 Request 2. 직선이라 차는 덜 벗어났지만 곡선이었다면 그대로 틀린 방향.',
 'B24': '가장 위험한 경우: 양쪽 H 로 자신 있게 1.0 m 틀린 경로. 기존은 끝까지 Good (위험 15장, 최대 0.54 m). 새 규칙은 GPS 와 비교해 0.8 s 에 Bad → GPS 인계.',
 'B26': 'GPS 가 준비 안 됨 → 새 규칙은 GPS 로 넘기지 않고 정지.',
 'B27': 'GPS 경로에서 3.5 m → GPS 도 못 받음 → 정지.',
}
def cell(v, u=''):
    if isinstance(v, (float, np.floating)) and not np.isfinite(v): return '-'
    return f'{v:.2f}{u}' if isinstance(v, (float, np.floating)) else html.escape(str(v))
P = ['<!DOCTYPE html><html lang="ko"><head><meta charset="utf-8"><title>차선 판정 케이스 80</title><style>',
     'body{font-family:"Noto Sans CJK KR",sans-serif;margin:24px;color:#222;max-width:1250px}h1{font-size:22px}h2{margin-top:36px;border-bottom:2px solid #ddd}',
     'table{border-collapse:collapse;font-size:13px}td,th{border:1px solid #ddd;padding:3px 6px;text-align:center}th{background:#f4f4f4}',
     '.ok{color:#1a8a2e;font-weight:bold}.ng{color:#c62828;font-weight:bold}.card{margin:18px 0 28px}.note{background:#fff8e1;padding:6px 10px;font-size:13px;border-left:4px solid #f2a600}',
     '.G{background:#e6f4ea}.N{background:#fff4d6}.B{background:#fde4e4}a{color:#1565c0}</style></head><body>',
     '<h1>차선 Good · Normal · Bad 케이스 80개 — 실제 RGB → 실차 후처리 → AURIX·GPS 폐루프</h1>',
     '<p>각 케이스: 앞 5 s 정상 → <b>회색 구간</b> 동안 상황 → 뒤 3 s 정상. 차는 1.8~2.2 km/h · 조향 오차 ±1° (1 s 마다 바뀜) · 카메라→AURIX 지연 0.35 s. '
     '<b>기존</b> = 지금 후처리 status 로 Request. <b>새</b> = 케이스 규칙(case_rules.py). Bad 가 되면 GPS 준비 시 GPS 로 넘기고(보라 점), 안 되어 있으면 정지.</p>',
     '<p>색: L/R 줄 = 왼쪽(위)·오른쪽(아래) 차선 상태 <span style="color:#2e9e44">■H 실측</span> <span style="color:#f28c28">■L T7 예측</span> <span style="color:#9a9a9a">■V 가상</span> <span style="color:#e03b3b">■X 없음</span> · '
     '판정 줄 <span style="color:#2e9e44">■Good</span> <span style="color:#f2a600">■Normal</span> <span style="color:#e03b3b">■Bad</span></p>']
ok = T.통과.sum(); P.append(f'<p><b>통과 {ok} / {len(T)}</b> · 기존 판정이 기대와 맞은 것 {(T.기존_판정 == T.기대).sum()} / {len(T)} · 새 규칙이 기대와 맞은 것 {(T.새_판정 == T.기대).sum()} / {len(T)} '
         f'· 위험 장 합계 (Request 2 인데 경로가 0.3 m 넘게 틀림) 기존 {T.기존_위험장.sum()} → 새 {T.새_위험장.sum()}</p>')
P.append('<table><tr><th>ID</th><th>상황</th><th>기대</th><th>기존 판정</th><th>기존 Bad까지</th><th>새 판정</th><th>새 Bad까지</th><th>주된 이유(규칙)</th><th>위험 장 기존→새</th><th>최대 횡오차 기존→새</th><th>끝 동작</th><th>결과</th></tr>')
for _, r in T.iterrows():
    P.append(f'<tr class="{r.기대[0]}"><td><a href="#{r.ID}">{r.ID}</a></td><td style="text-align:left">{html.escape(r.상황)}</td><td>{r.기대}</td><td>{r.기존_판정}</td><td>{cell(r.기존_Bad까지_s, " s")}</td>'
             f'<td>{r.새_판정}</td><td>{cell(r.새_Bad까지_s, " s")}</td><td>{cell(r.새_이유) if isinstance(r.새_이유, str) else "-"}</td><td>{r.기존_위험장}→{r.새_위험장}</td>'
             f'<td>{r.기존_최대횡오차_m:.2f}→{r.새_최대횡오차_m:.2f} m</td><td>{r.새_끝}</td><td class="{"ok" if r.통과 else "ng"}">{"통과" if r.통과 else "불통과"}</td></tr>')
P.append('</table>')
for cls, name in (('G', 'Good 25'), ('N', 'Normal 27'), ('B', 'Bad 28')):
    P.append(f'<h2>{name}</h2>')
    for _, r in T[T.ID.str[0] == cls].iterrows():
        P.append(f'<div class="card" id="{r.ID}"><b>{r.ID}</b> · {html.escape(r.상황)} · <span class="{"ok" if r.통과 else "ng"}">{"통과" if r.통과 else "불통과"}</span>')
        if r.ID in NOTE: P.append(f'<div class="note">{html.escape(NOTE[r.ID])}</div>')
        P.append(f'<br><img src="카드/{r.ID}.png" width="1100"></div>')
P.append('<h2>규칙 문턱 (case_rules.py TH, 모두 제안값)</h2><table><tr><th>이름</th><th>값</th></tr>' + ''.join(f'<tr><td>{k}</td><td>{v}</td></tr>' for k, v in CR.TH.items()) + '</table></body></html>')
open('결과/20261202_2348_케이스_페이지/케이스80/index.html', 'w').write('\n'.join(P)); print('결과/20261202_2348_케이스_페이지/케이스80/index.html')
