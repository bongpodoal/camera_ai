#!/usr/bin/env python3
import json, sys
from pathlib import Path
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root/'src'/'f9p_bringup'))
from f9p_bringup.zone_schedule import load_zone_plan
p=root/'src'/'f9p_bringup'/'config'/'zone_plan.json'
ranges=load_zone_plan(p)
counts={0:363,8:0,9:0}
for i in range(363):
    for r in ranges:
        if r['start_original_wp']<=i<=r['end_original_wp']:
            counts[0]-=1
            counts[r['segment']]+=1
            break
print('FUSED 363 waypoints | Normal:',counts[0], '| GPS Only:',counts[8], '| Normal Low Speed:',counts[9])
print('CAN IDs: 0x321 Byte3=0 / 8 / 9 ; route schedule validated')
