#!/usr/bin/env python3
"""조건별 RGB 프레임 보기(MATLAB lane_condition_viewer_ver02.m) 입력 만들기 + 상태별_조건_ver02 엑셀 (2026-12-03)
대상 실행 폴더: 결과/상태기_ver02/20261203_2200_전환기준_후보비교_RGB실차설정 (RUN 환경변수로 바꿀 수 있음)
만드는 것 (모두 그 실행 폴더 안):
  data/RGB_시나리오/<sid>/<frame>.jpg     시나리오 영상 (run_scenarios_ver02.py 와 같은 변형·같은 난수 순서로 다시 만듦, 162개 × 70장)
  data/조건목록_ver02.csv                  조건 번호(cond_id) · 상태 · 분류 · 조건 · 점수 · 프레임 수 · 틀림 %
  data/RGB시나리오_프레임별_ver02.csv      프레임마다 sid · 프레임 · 점수 · 상태 · 전환 · 점수를 정한 조건 번호 · 오차 e5 · 계수(T7·후처리·경로·원본 경로)
  상태별_조건_ver02.xlsx                   상태별_조건_ver02.csv 를 시트(전체 · 전환 · Good · Normal · Bad)로
실행: ~/Desktop/차선신뢰도_시뮬레이션_20261202 에서  PYTHONHASHSEED=0 <.venv python> state_machine_ver02/export_condition_view_ver02.py [--no-images]"""
import os, sys, time, numpy as np, pandas as pd, cv2, warnings; warnings.filterwarnings('ignore')
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); os.chdir(ROOT)
sys.path.insert(0, ROOT); sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(ROOT, 'state_machine'))
import pipeline as PL, lane_state_machine_ver02 as M2
RUN = os.path.join(ROOT, os.environ.get('RUN', '결과/상태기_ver02/20261203_2200_전환기준_후보비교_RGB실차설정'))
DATA = os.path.join(RUN, 'data'); IMG = os.path.join(DATA, 'RGB_시나리오')
NM = {0: 'X', 1: 'H', 2: 'L', 3: 'V_H', 4: 'V_L'}

# ---- 1. 조건 목록 (상태별_조건_ver02.csv 의 점수 조건 행에 번호)
C = pd.read_csv(os.path.join(RUN, '상태별_조건_ver02.csv'))
cond = C[C.구분.str.startswith('점수')].reset_index(drop=True).copy()
cond.insert(0, 'cond_id', np.arange(1, len(cond) + 1))
d = pd.read_pickle(os.path.join(DATA, 'RGB시나리오_점수_ver02.pkl')).sort_values(['sid', 'frame']).reset_index(drop=True)
st, tr = M2.run(d.신뢰도.values, d.valid.values == 1, d.sid.values, **M2.P02)
d['state'] = st; d['transition'] = [t for t in tr]
cid = dict(zip(cond.조건, cond.cond_id)); d['cond_id'] = d.정한.map(cid).fillna(0).astype(int)   # 0 = 감점 조건 없음(100점)
cnt = d.groupby('cond_id').size(); cnt_bad = d[d.ref_ok].groupby('cond_id').bad.mean() * 100
cond['frames_all'] = cond.cond_id.map(cnt).fillna(0).astype(int)
cond['state_good'] = cond.cond_id.map(d[d.state == 1].groupby('cond_id').size()).fillna(0).astype(int)
cond['state_normal'] = cond.cond_id.map(d[d.state == 2].groupby('cond_id').size()).fillna(0).astype(int)
cond['state_bad'] = cond.cond_id.map(d[d.state == 3].groupby('cond_id').size()).fillna(0).astype(int)
out_c = cond.rename(columns={'상태': 'level', '분류': 'category', '조건': 'condition', 'ver02점수': 'score', 'ver01점수': 'score_ver01', '바뀜': 'changed',
                             '실차설정RGB_점수를정한_프레임': 'frames_refok', '그중_틀림pct': 'wrong_pct'})
out_c = out_c[['cond_id', 'level', 'category', 'condition', 'score', 'score_ver01', 'changed', 'frames_all', 'frames_refok', 'wrong_pct', 'state_good', 'state_normal', 'state_bad']]
out_c.to_csv(os.path.join(DATA, '조건목록_ver02.csv'), index=False, encoding='utf-8')

# ---- 2. 프레임별 (원본 기준 REF 경로 계수 붙임)
rec = pd.read_pickle('scen_ver02/recs.pkl'); meta = pd.read_csv('scen_ver02/meta.csv')
ref = rec[rec.sid.str.startswith('REF_')].copy(); ref['w'] = ref.sid.str[4:].astype(int)
ref = ref[['w', 'frame', 'path0', 'path1', 'path2', 'path3']].rename(columns={f'path{i}': f'ref{i}' for i in range(4)})
d = d.merge(ref, on=['w', 'frame'], how='left')
SL = lambda s: [NM.get(int(a), 'X') if np.isfinite(a) else '-' for a in s]
F = pd.DataFrame(dict(sid=d.sid, expect=d.cls, name=d['name'], kind=d.kind, win=d.w, k=d.k, on=d.on, frame=d.frame, src=d.src,
                      score=d.신뢰도, state=d.state, transition=d.transition, cond_id=d.cond_id,
                      e5=np.where(np.isfinite(d.e5), d.e5, 99.0), ref_ok=d.ref_ok.astype(int), wrong=d.bad.astype(int),
                      lane_l=SL(d.status_l), lane_r=SL(d.status_r), path_state=d.path_state.fillna(0).astype(int)))
for p in ('tl', 'tr', 'left', 'right', 'path', 'ref'):
    for i in range(4): F[f'{p}{i}'] = d[f'{p}{i}'].values
F.to_csv(os.path.join(DATA, 'RGB시나리오_프레임별_ver02.csv'), index=False, encoding='utf-8')
print('조건', len(out_c), '· 프레임', len(F), '· 감점 없음(100점) 프레임', int((F.cond_id == 0).sum()))

# ---- 3. 엑셀
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter
FILL = {'Good': 'CFECCF', 'Normal': 'FDE3B0', 'Bad': 'F6C9C9'}
wb = Workbook(); wb.remove(wb.active)
def sheet(name, df, widths):
    ws = wb.create_sheet(name); ws.append(list(df.columns))
    for r in df.itertuples(index=False): ws.append([None if (isinstance(v, float) and np.isnan(v)) else v for v in r])
    thin = Side(style='thin', color='BBBBBB')
    for c in ws[1]: c.font = Font(bold=True, color='FFFFFF'); c.fill = PatternFill('solid', fgColor='444444'); c.alignment = Alignment(horizontal='center', vertical='center', wrap_text=True)
    sc = list(df.columns).index('상태') + 1 if '상태' in df.columns else None
    for row in ws.iter_rows(min_row=2):
        for c in row: c.alignment = Alignment(vertical='center', wrap_text=True); c.border = Border(bottom=thin)
        if sc and row[sc - 1].value in FILL: row[sc - 1].fill = PatternFill('solid', fgColor=FILL[row[sc - 1].value])
    for i, w in enumerate(widths, 1): ws.column_dimensions[get_column_letter(i)].width = w
    ws.freeze_panes = 'A2'; ws.auto_filter.ref = ws.dimensions
cols = ['상태', '구분', '전환', '분류', '조건', 'ver02점수', 'ver01점수', '바뀜', '실차설정RGB_점수를정한_프레임', '그중_틀림pct', '실차설정RGB_일어난_횟수']
W = [9, 14, 20, 18, 70, 9, 9, 12, 14, 10, 12]
sheet('전체', C[cols], W)
sheet('전환', C[~C.구분.str.startswith('점수')][['상태', '구분', '전환', '조건', '실차설정RGB_일어난_횟수']], [9, 10, 22, 80, 14])
for s in ('Good', 'Normal', 'Bad'):
    x = cond[cond.상태 == s].copy(); x = x.rename(columns={'cond_id': '조건번호(MATLAB)', 'frames_all': '전체_프레임', 'state_good': '그때_Good', 'state_normal': '그때_Normal', 'state_bad': '그때_Bad'})
    sheet(s, x[['조건번호(MATLAB)', '상태', '분류', '조건', 'ver02점수', 'ver01점수', '바뀜', '실차설정RGB_점수를정한_프레임', '그중_틀림pct', '전체_프레임', '그때_Good', '그때_Normal', '그때_Bad']],
          [10, 9, 18, 70, 9, 9, 12, 14, 10, 10, 9, 9, 9])
ws = wb.create_sheet('설명', 0)
for line in ['상태별 조건 ver02 — RGB 시나리오 162개 실차 설정(카메라 1.1 m · 후보정 판정 + C0 튐 거절 3프레임) · 2026-12-03',
             '점수 조건: 프레임 점수 = 걸린 조건 점수 중 가장 낮은 값. 85점 이상 = Good 수준 · 60~84 = Normal 수준 · 60 미만 = Bad 수준',
             '실제 상태는 점수만이 아니라 전환 규칙(전환 시트)으로 정해짐 → Good·Normal·Bad 시트의 그때_Good/Normal/Bad = 그 조건이 점수를 정한 프레임의 실제 상태',
             '실차설정RGB_점수를정한_프레임 · 그중_틀림pct = 원본 기준에서 양쪽 차선이 보이는 프레임(11,078장)만. 틀림 = 경로가 5 m 앞에서 원본 경로와 0.3 m 넘게 다르거나 없음',
             '조건번호(MATLAB) = lane_condition_viewer_ver02(번호) 로 그 조건의 RGB 프레임을 봄']:
    ws.append([line])
ws.column_dimensions['A'].width = 150
wb.save(os.path.join(RUN, '상태별_조건_ver02.xlsx')); print('엑셀', os.path.join(RUN, '상태별_조건_ver02.xlsx'))

# ---- 4. 시나리오 영상 (run_scenarios_ver02.py 와 같은 순서·난수)
if '--no-images' in sys.argv: raise SystemExit
import scenarios as SC
PL.set_camera(1.1, 2.4); WIN = [3357, 3897, 4287, 4767, 6777]; S = SC.build(); inf = None; t0 = time.time()
for i, sc in enumerate(S):
    sid = sc['id']; w = WIN[i % len(WIN)]; od = os.path.join(IMG, sid); os.makedirs(od, exist_ok=True)
    rng = np.random.default_rng(abs(hash(sid)) % 2**32)
    for f in range(w - SC.LEAD, w + SC.PERT + SC.TAIL):
        k = f - w; on = 0 <= k < sc['dur']
        src = f + (int(sc['seq'](k)) if on and sc['seq'] else 0)
        src = min(max(src, 2502), 7007); img = PL.rgb(src)
        if on and sc['fn']:
            pc = None
            if sc['need_prob']:
                if inf is None: inf = PL.Infer()
                pc = inf(PL.rgb(f))
            img = sc['fn'](img, rng, pc)
        if img.shape[:2] != (384, 672): img = cv2.resize(img, (672, 384))
        cv2.imwrite(os.path.join(od, f'{f:06d}.jpg'), img, [cv2.IMWRITE_JPEG_QUALITY, 90])
    if i % 20 == 0: print(i, sid, '%.0f s' % (time.time() - t0), flush=True)
print('영상 끝 %.0f s' % (time.time() - t0))
