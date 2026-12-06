#!/usr/bin/env bash
# Kvaser Leaf v3 (0bfd:0117) → can0 켜기 (CAN FD 500k/2M, 샘플 포인트 80%/80%, restart-ms 100, txqueuelen 1000)
# 사용: sudo bash ~/car_setup/can0_up.sh        (재부팅·USB 다시 꽂을 때마다 1번)
# 이 PC 커널(6.8.0-149)의 kvaser_usb 는 0117 을 목록에 갖고 있지 않아 자동으로 붙지 않는다.
# → 같은 계열(hydra) 장치 0bfd:0111 의 드라이버 정보를 빌려 0117 을 붙인다 (new_id, 재부팅하면 사라짐).
set -e
[ "$(id -u)" = 0 ] || { echo "sudo 로 실행하세요: sudo bash $0"; exit 1; }
lsusb | grep -q '0bfd:0117' || { echo "!! Kvaser Leaf v3 (0bfd:0117) 가 USB 에 없음"; exit 1; }

modprobe can_dev; modprobe kvaser_usb
if ! ip link show can0 >/dev/null 2>&1; then
  echo "0bfd 0117 0 0bfd 0111" > /sys/bus/usb/drivers/kvaser_usb/new_id 2>/dev/null || true
  for i in $(seq 1 20); do ip link show can0 >/dev/null 2>&1 && break; sleep 0.5; done
fi
ip link show can0 >/dev/null 2>&1 || { echo "!! can0 가 안 생김 → dmesg | tail -20 확인"; dmesg | grep -iE 'kvaser|0bfd' | tail -10; exit 1; }

ip link set can0 down 2>/dev/null || true
ip link set can0 type can bitrate 500000 sample-point 0.8 dbitrate 2000000 dsample-point 0.8 fd on restart-ms 100
ip link set can0 txqueuelen 1000
ip link set up can0
echo "== can0 상태"
ip -details link show can0 | grep -E 'can0|state|bitrate'
echo "== 버스 수신 3초 (보내지 않음)"
N=$(timeout 3 candump -n 2000 can0 2>/dev/null | wc -l || true)
echo "  3초 동안 받은 프레임 ${N}개 (0 이면 AURIX 꺼짐·배선·종단저항 확인)"
