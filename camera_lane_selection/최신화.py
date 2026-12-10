#!/usr/bin/env python3
"""최신화 표시: 파일 맨 위에 '최신화: YYYY-MM-DD HH:MM — 내용' 한 줄을 넣거나 바꾼다 (2026-12-10).

  python3 최신화.py <파일>... -m "바꾼 내용"            # 지금 시각으로
  python3 최신화.py <파일> -m "내용" -t "2026-12-08 16:56"   # 시각 지정

위치:  .md  = 첫 '# 제목' 줄 바로 아래 '> 최신화: …'
       .m   = function 줄(과 %#codegen) 바로 아래, 스크립트면 맨 위 '% 최신화: …'
       .py·.sh·.command = #! 줄 바로 아래 '# 최신화: …'
이미 있으면 그 줄만 바꾼다. .m 의 이 줄은 캐시 키(MD5)에서 빠지므로 날짜만 바꿔도 캐시가 유지된다
(make_applied_video · show_results · run_pipeline_ver02_6 의 키 함수).
"""
import argparse, datetime, pathlib, re, sys

PAT = re.compile(r'^(> |% |# )최신화: .*$')


def stamp(path, text, when):
    p = pathlib.Path(path); lines = p.read_text(encoding='utf-8').split('\n'); ext = p.suffix
    pre = {'.md': '> ', '.m': '% '}.get(ext, '# ')
    new = f'{pre}최신화: {when} — {text}'
    for i, l in enumerate(lines[:15]):                       # 있으면 바꾸기
        if PAT.match(l):
            lines[i] = new; p.write_text('\n'.join(lines), encoding='utf-8'); return 'bumped'
    if ext == '.md':
        i = next((k + 1 for k, l in enumerate(lines) if l.startswith('# ')), 0)
    elif ext == '.m':
        i = 1 if lines and lines[0].startswith('function') else 0
        if i and len(lines) > 1 and lines[1].strip() == '%#codegen': i = 2
    else:
        i = 1 if lines and lines[0].startswith('#!') else 0
    lines.insert(i, new); p.write_text('\n'.join(lines), encoding='utf-8'); return 'added'


if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('files', nargs='+'); ap.add_argument('-m', required=True, help='바꾼 내용 (짧게)')
    ap.add_argument('-t', default=None, help='시각 "YYYY-MM-DD HH:MM" (기본 지금)'); a = ap.parse_args()
    when = a.t or datetime.datetime.now().strftime('%Y-%m-%d %H:%M')
    for f in a.files: print(f'{stamp(f, a.m, when):6s} {when}  {f}')
