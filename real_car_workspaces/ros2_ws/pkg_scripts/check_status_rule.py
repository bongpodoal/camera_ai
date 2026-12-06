#!/usr/bin/env python3
"""status 규칙 독립 검사: post.csv 의 status_l·status_r 순서만으로 status 를 따로 계산해 노드/MATLAB 출력 status 와 비교한다.
차선 상태 코드 0 X · 1 H · 2 L · 3 V_H · 4 V_L, status 1 Good · 2 Normal · 3 Bad. valid=0 행은 건너뜀 (연속 수도 그대로)
규칙 (--rule, 기본 orig = 지금 쓰는 후처리):
  orig   (2026-11-26, 실전_RGB_좌우차선_C차선_조향ref.avi 버전 · 2026-11-27 15:3x 다시 이것으로): 둘 다 H/L → Good · 한쪽이라도 V_H/V_L → Normal
         · X/X 3프레임 이상 연속 → Bad · 그 밖 Normal
  ll     : orig 앞에 'L/L → Bad' (2026-11-27 시험, 지금은 안 씀)
  ll+rec : ll + Bad 에서 나오기 = 판정 Good·Normal 3프레임 연속일 때 3번째부터 (2026-11-27 시험, 지금은 안 씀)
사용: python3 check_status_rule.py <post.csv> [--rule orig|ll|ll+rec]      (예전 옵션 --no-recover = --rule ll)
"""
import csv, sys, collections

def main():
    path = sys.argv[1]; rule = 'orig'
    if '--rule' in sys.argv: rule = sys.argv[sys.argv.index('--rule') + 1]
    if '--no-recover' in sys.argv: rule = 'll'
    ll = rule in ('ll', 'll+rec'); recover = rule == 'll+rec'
    rows = list(csv.DictReader(open(path)))
    n_both_x = 0; prev = 0; ok_run = 0; bad = []; cnt = collections.Counter(); n = 0
    for r in rows:
        if r['valid'] not in ('1', '1.0'):
            continue
        sl, sr = int(float(r['status_l'])), int(float(r['status_r'])); n += 1
        n_both_x = n_both_x + 1 if (sl == 0 and sr == 0) else 0
        if ll and sl == 2 and sr == 2: raw = 3
        elif sl in (1, 2) and sr in (1, 2): raw = 1
        elif sl in (3, 4) or sr in (3, 4): raw = 2
        elif n_both_x >= 3: raw = 3
        else: raw = 2
        st = raw
        if recover:
            if prev == 3 and raw != 3:
                ok_run += 1
                if ok_run >= 3: ok_run = 0
                else: st = 3
            else:
                ok_run = 0
        prev = st
        got = int(float(r['status'])); cnt[st] += 1
        if got != st: bad.append((r['frame'], sl, sr, st, got))
    print(f'{path}: 규칙 {rule} · valid {n}프레임 · 규칙으로 계산한 Good·Normal·Bad {cnt[1]}·{cnt[2]}·{cnt[3]} · 출력과 다름 {len(bad)}')
    for b in bad[:10]:
        print('  frame %s  L/R %d/%d  기대 %d  출력 %d' % b)
    sys.exit(1 if bad else 0)

if __name__ == '__main__':
    main()
