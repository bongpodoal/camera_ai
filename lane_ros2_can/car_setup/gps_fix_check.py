#!/usr/bin/env python3
"""GPS fix 확인 (2026-11-29): /gps1/fix 가 WAIT 초 안에 유효(status>=0, 위경도 숫자)로 들어오는지. 통과 0 / 실패 1.
사용: python3 gps_fix_check.py [WAIT초=15] [토픽=/gps1/fix]   (run_live.sh 와 같은 ROS_DOMAIN_ID·ROS_LOCALHOST_ONLY 로)"""
import math, sys, time
import rclpy
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import NavSatFix
NAME = {-1: '없음(NO_FIX)', 0: 'GPS', 1: 'SBAS', 2: 'RTK(GBAS)'}
wait = float(sys.argv[1]) if len(sys.argv) > 1 else 15.0
topic = sys.argv[2] if len(sys.argv) > 2 else '/gps1/fix'
rclpy.init(args=[]); n = rclpy.create_node('gps_fix_check')
st = {'rx': 0, 'ok': 0, 'last': None}
def cb(m):
    st['rx'] += 1; st['last'] = m.status.status
    if m.status.status >= 0 and math.isfinite(m.latitude) and math.isfinite(m.longitude): st['ok'] += 1
n.create_subscription(NavSatFix, topic, cb, qos_profile_sensor_data)
end = time.time() + wait
while time.time() < end and st['ok'] < 3: rclpy.spin_once(n, timeout_sec=0.1)
if st['ok'] >= 3:
    print(f"  fix 확인: {topic} 유효 {st['ok']}개 · 종류 {NAME.get(st['last'], st['last'])}"); code = 0
elif st['rx']:
    print(f"  !! fix 없음: {topic} {st['rx']}개 받았지만 유효 fix {st['ok']}개 (마지막 상태 {NAME.get(st['last'], st['last'])}) — 하늘이 트인 곳인지 확인"); code = 1
else:
    print(f"  !! {topic} 를 {wait:.0f} s 동안 하나도 못 받음 (포트·baudrate·GGA 출력 확인)"); code = 1
n.destroy_node(); rclpy.shutdown(); sys.exit(code)
