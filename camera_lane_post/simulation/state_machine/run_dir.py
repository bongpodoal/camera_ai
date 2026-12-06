"""결과 폴더를 날짜·시간별로 나누기.  new_run('결과/상태기_ver01', '표준데이터전체_카메라1.1m')
→ ~/Desktop/차선신뢰도_시뮬레이션_20261202/결과/상태기_ver01/20261203_2105_표준데이터전체_카메라1.1m/  (data · 결과_python · 결과_matlab 하위 폴더 같이 만듦)
같은 분에 같은 이름이 있으면 뒤에 _2, _3 을 붙임."""
import os, datetime
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def new_run(base, name, subs=('data', '결과_python', '결과_matlab')):
    stamp = datetime.datetime.now().strftime('%Y%m%d_%H%M')
    d = os.path.join(ROOT, base, f'{stamp}_{name}'); k = 2
    while os.path.exists(d): d = os.path.join(ROOT, base, f'{stamp}_{name}_{k}'); k += 1
    for s in subs: os.makedirs(os.path.join(d, s), exist_ok=True)
    return d
