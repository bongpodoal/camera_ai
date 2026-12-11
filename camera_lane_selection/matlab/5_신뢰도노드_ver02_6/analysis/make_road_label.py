# -*- coding: utf-8 -*-
"""영상 5초 간격 292장을 도로 모양만 보고 표시한 정답지 (2026-12-11, 요레이트·C1 값을 보지 않고 장면별로 표시).
S 직선 · C 곡선 · X 애매(평가에서 제외). 표시에 없는 번호는 S.  결과: road_label.csv (idx, frame, label)"""
import csv, os
C = [(30, 39), (54, 67), (120, 129), (146, 153), (202, 218), (265, 273), (280, 283)]
X = [(28, 29), (40, 42), (52, 53), (68, 70), (117, 119), (130, 131), (143, 145), (200, 201), (219, 219),
     (262, 264), (274, 274), (279, 279), (284, 284)]
HERE = os.path.dirname(os.path.abspath(__file__))
with open(os.path.join(HERE, 'road_label.csv'), 'w', newline='') as f:
    w = csv.writer(f); w.writerow(['idx', 'frame', 'label'])
    for i in range(292):
        lab = 'C' if any(a <= i <= b for a, b in C) else 'X' if any(a <= i <= b for a, b in X) else 'S'
        w.writerow([i, 112 + 25 * i, lab])
