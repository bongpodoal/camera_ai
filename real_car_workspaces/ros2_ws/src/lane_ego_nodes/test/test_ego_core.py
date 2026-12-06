import sys, os, math
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'scripts'))
from ego_core import YawChain, navpvt_left_deg, quat_left_deg, wrap180
c = YawChain(gap_s=0.6)
# 북쪽(0) 지나며 왼쪽으로 20° 회전: NavPVT 시계 + 라 10 → 350
for i, h in enumerate([10, 5, 0, 355, 350]):
    y = c.feed(i * 0.1, navpvt_left_deg(h * 1e5, 2e5, 600, 0.3, 15), 'navpvt')
assert abs(y - 20) < 1e-9, y                          # 왼쪽 +20
# 1.5 s 끊긴 뒤 다른 값으로 돌아옴 → 튀지 않음
y = c.feed(2.0, navpvt_left_deg(300e5, 2e5, 600, 0.3, 15), 'navpvt'); assert abs(y - 20) < 1e-9, y
y = c.feed(2.1, navpvt_left_deg(298e5, 2e5, 600, 0.3, 15), 'navpvt'); assert abs(y - 22) < 1e-9, y
# 출처 바뀜 → 기준만 다시
y = c.feed(2.2, quat_left_deg(0, 0, math.sin(math.radians(170) / 2), math.cos(math.radians(170) / 2)), 'pose'); assert abs(y - 22) < 1e-9
y = c.feed(2.3, quat_left_deg(0, 0, math.sin(math.radians(-180) / 2), math.cos(math.radians(-180) / 2)), 'pose'); assert abs(y - 32) < 1e-6, y   # 170 → 180 = 왼쪽 +10 (±180 넘어감)
# 이상값(0.1 s 에 90°) 버림
y = c.feed(2.4, quat_left_deg(0, 0, math.sin(math.radians(95) / 2), math.cos(math.radians(95) / 2)), 'pose'); assert abs(y - 32) < 1e-6 and c.n_reject == 1
# 느림·부정확 → None
assert navpvt_left_deg(10e5, 2e5, 200, 0.3, 15) is None and navpvt_left_deg(10e5, 20e5, 600, 0.3, 15) is None
print('ego_core 시험 통과')
