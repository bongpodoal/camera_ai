#!/usr/bin/env python3
"""두 시험 기록 폴더(run_realtest*.sh · run_rgb_live.sh · run_live.sh 의 out/<이름>)를 프레임 번호로 맞춰 비교한다.
다른 PC 에서 같은 시험을 했을 때 결과가 이 PC(작업 PC) 기록과 같은지 확인하는 용도. numpy 불필요 (표준 라이브러리만).
- 비교 파일: state.csv (T7 출력 = 칩 추론 → lane_cand → lane_state) · post.csv (나의 후처리 출력). 두 폴더 모두 없는 파일은 건너뜀 (MIL 기록 = post.csv 만)
- 시각 열 (sec, nsec, proc_ms, t_recv) 은 빼고 나머지 열 전부를 값으로 비교 (NaN = NaN 같음으로 봄, 부동소수 그대로 비교)
- 반복 재생(LOOP=1) 기록은 프레임 번호가 'RGB 번호 + 바퀴 × 장수' 라서, 그 폴더의 chip.csv 에 rgb 열이 있으면 RGB 번호로 바꿔 첫 바퀴만 비교
사용: python3 compare_runs.py <기준 폴더> <새 폴더> [--start 2502 --end 7007]
  예: python3 compare_runs.py out/realtest_full_20261127 out/rgb_live_새PC_20261201
결과: 파일마다 '공통 프레임 · 같은 프레임 · 다른 프레임' 과 다른 프레임 앞 10개. 모두 같으면 종료 코드 0."""
import csv, math, os, sys

SKIP = {'sec', 'nsec', 'proc_ms', 't_recv'}


def rgb_map(d):
    """chip.csv 에 rgb 열이 있으면 {프레임: RGB 번호} (반복 재생 기록), 없으면 None."""
    p = os.path.join(d, 'chip.csv')
    if not os.path.exists(p): return None
    rows = list(csv.DictReader(open(p)))
    if not rows or 'rgb' not in rows[0]: return None
    return {int(r['frame']): int(r['rgb']) for r in rows if r.get('rgb')}


def load(d, name, lo, hi):
    p = os.path.join(d, name)
    if not os.path.exists(p): return None, None
    m = rgb_map(d); out = {}
    rd = csv.DictReader(open(p)); cols = [c for c in rd.fieldnames if c not in SKIP]
    for r in rd:
        if r.get('frame') in (None, ''): continue
        f = int(float(r['frame']))
        if m is not None: f = m.get(f, f)
        if not (lo <= f <= hi) or f in out: continue            # 첫 바퀴(처음 나온 것)만
        out[f] = r
    return out, cols


def same(a, b):
    if a == b: return True
    try:
        x, y = float(a), float(b)
    except ValueError:
        return False
    return (math.isnan(x) and math.isnan(y)) or x == y


def main():
    if len(sys.argv) < 3: print(__doc__); sys.exit(2)
    ref, new = sys.argv[1], sys.argv[2]
    lo = int(sys.argv[sys.argv.index('--start') + 1]) if '--start' in sys.argv else 0
    hi = int(sys.argv[sys.argv.index('--end') + 1]) if '--end' in sys.argv else 10 ** 9
    all_ok = True; n_cmp = 0
    for name in ('state.csv', 'post.csv'):
        A, ca = load(ref, name, lo, hi); B, cb = load(new, name, lo, hi)
        if A is None and B is None: continue                   # 둘 다 없음 (MIL 기록은 post.csv 만) → 건너뜀
        n_cmp += 1
        if A is None or B is None:
            print(f'{name}: 없음 (기준 {"있음" if A is not None else "없음"} · 새 기록 {"있음" if B is not None else "없음"})'); all_ok = False; continue
        cols = [c for c in ca if c in cb and c != 'frame']
        common = sorted(set(A) & set(B)); diff = []
        for f in common:
            bad = [c for c in cols if not same(A[f][c], B[f][c])]
            if bad: diff.append((f, bad))
        print(f'{name}: 기준 {len(A)}프레임 · 새 기록 {len(B)}프레임 · 공통 {len(common)} · 같은 프레임 {len(common) - len(diff)} · 다른 프레임 {len(diff)}  (비교 열 {len(cols)}개, 시각 열 제외)')
        for f, bad in diff[:10]:
            print(f'  프레임 {f}: 다른 열 {", ".join(bad[:6])}{" …" if len(bad) > 6 else ""}  예) {bad[0]} 기준 {A[f][bad[0]]} / 새 {B[f][bad[0]]}')
        if diff or not common: all_ok = False
    if n_cmp == 0: print('state.csv · post.csv 가 두 폴더 모두 없음'); all_ok = False
    print('판정:', '기준 기록과 같음' if all_ok else '다른 곳 있음 (위 확인)')
    sys.exit(0 if all_ok else 1)


if __name__ == '__main__':
    main()
