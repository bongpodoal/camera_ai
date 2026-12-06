# 이미지(2).png (L1·R1 C0 제어 모드) 의 선 픽셀에서 C0 값 추출
# 축 보정: x 100 s = 609 px, 50 s = 194.5 px / y 0 m = 722.5 px, 1 m = 187.5 px (눈금 위치에서 측정)
import sys, numpy as np
from PIL import Image
src = sys.argv[1]; dst = sys.argv[2]
im = np.array(Image.open(src).convert('RGB')).astype(int)
X0, X1, YB = 328, 2282, 1431          # 축 안쪽 (2282 px = 530 s, 오른쪽 범례 제외)
def t_of(x): return 100 + (x - 609) / 3.89
def c0_of(y): return (722.5 - y) / 187.5
rows = []
for x in range(X0, X1 + 1):
    out = [t_of(x)]
    for c in [(29, 63, 209), (215, 121, 48)]:
        d = np.abs(im[60:YB, x] - np.array(c)).sum(1)
        ys = np.nonzero(d < 60)[0] + 60
        out.append(c0_of(np.median(ys)) if len(ys) else np.nan)
    rows.append(out)
a = np.array(rows)
np.savetxt(dst, a, delimiter=',', header='t_s,L1_c0,R1_c0', comments='', fmt='%.4f')
print('저장', dst, len(a), '열 · L1 값', np.isfinite(a[:,1]).sum(), '· R1 값', np.isfinite(a[:,2]).sum())
