#!/usr/bin/env python3
"""AURIX(1113_fix) CAN 가드 판정: candump -L 기록의 0x320(카메라)·0x321(GPS) 프레임을 AURIX 코드와 같은 규칙으로 판정한다.
규칙 출처: 1113_fix/1024/0_Src/AppSw/Tricore/Can_AdasRx.c (PollChannel · CanAdasRx_ValidatePayload) + Can_AdasValidate.c
  프레임: DLC 32 · CRC-8 (0x1D, 초기 0xFF, 최종 xor 0xFF) over [CAN ID 빅엔디안] + Byte 0~30 · 직전과 같은 Sequence 면 중복(거부)
  헤더 Byte0: bit6 enable · bit5 atomic(카메라·GPS 0) · bit4 lateral · bit3 long · bit2..0 기능ID (0x320 = 1 카메라, 0x321 = 6 GPS)
             enable 이면 lateral·long 모두 1
  상태 Byte2: enable 이면 2 ActiveGood / 3 ActiveDegraded, 아니면 0 Inactive / 1 Ready / 4 Completed / 5 Aborted
  계수 C0~C3 (float32): 유한 · |C0|≤3 · |C1|≤2 · |C2|≤5 · |C3|≤5
  속도 Byte20~23 (s16 km/h×100): 최소 ≥ −100 · 최대 ≤ 1300 · 최소 ≤ 최대 · enable 아니면 둘 다 0
  유효길이 Byte24~25 (u16 cm): enable 이면 50~1200, 아니면 ≤ 1200 · 신뢰도 Byte26: ≤ 100, enable 이면 ≥ 1
  GPS: enable 이면 구간 Byte3 ≤ 9
결과: OK-ACTIVE (AURIX 가 액티브 명령으로 받음) · OK-INACTIVE (비활성 하트비트로 받음) · 그 밖 = 거부 이유
사용: python3 check_aurix_guard.py <candump.log> [--fail-if-not-active]     (0x320 활성 통과가 0 이면 종료 코드 1)
"""
import collections, struct, sys

LIM = (3.0, 2.0, 5.0, 5.0)


def crc8(cid, d):
    c = 0xFF
    for b in bytes(((cid >> 8) & 0xFF, cid & 0xFF)) + d[:31]:
        c ^= b
        for _ in range(8):
            c = ((c << 1) ^ 0x1D) & 0xFF if c & 0x80 else (c << 1) & 0xFF
    return c ^ 0xFF


def judge(cid, d, last_seq=None):
    """한 프레임 → 판정 문자열 (AURIX 규칙 순서대로 첫 거부 이유)."""
    fid_exp = 1 if cid == 0x320 else 6
    if len(d) != 32: return 'Dlc'
    if crc8(cid, d) != d[31]: return 'Crc'
    if last_seq is not None and d[1] == last_seq: return 'DuplicateSequence'
    h = d[0]; en = bool(h & 0x40); at = bool(h & 0x20); lat = bool(h & 0x10); lon = bool(h & 0x08); fid = h & 7
    st, seg = d[2], d[3]
    c = struct.unpack('<4f', d[4:20]); vmin, vmax = struct.unpack('<hh', d[20:24]); vlen = struct.unpack('<H', d[24:26])[0]; conf = d[26]
    if fid != fid_exp or at or (en and (not lat or not lon)): return 'Header'
    if (en and st not in (2, 3)) or ((not en) and st not in (0, 1, 4, 5)): return 'Status'
    if not all(x == x and abs(x) < 3.4e38 for x in c): return 'NonFinite'
    if any(abs(x) > m for x, m in zip(c, LIM)): return 'CoefficientRange'
    if vmin < -100 or vmax > 1300 or vmin > vmax or ((not en) and (vmin or vmax)): return 'SpeedEnvelope'
    if (en and not 50 <= vlen <= 1200) or ((not en) and vlen > 1200): return 'ValidLength'
    if conf > 100 or (en and conf == 0): return 'Confidence'
    if fid_exp == 6 and en and seg > 9: return 'Header(segment)'
    return 'OK-ACTIVE' if en else 'OK-INACTIVE'


def main():
    path = sys.argv[1]
    cnt = {0x320: collections.Counter(), 0x321: collections.Counter()}; last = {}; ex = {}
    for line in open(path):
        p = line.split()
        if len(p) < 3 or '##' not in p[2]: continue
        cid_s, rest = p[2].split('##'); cid = int(cid_s, 16)
        if cid not in cnt: continue
        d = bytes.fromhex(rest[1:])
        k = judge(cid, d, last.get(cid)); last[cid] = d[1]; cnt[cid][k] += 1; ex.setdefault((cid, k), d)
    for cid, c in cnt.items():
        if not c: continue
        tot = sum(c.values()); s = ' · '.join(f'{k} {v}' for k, v in c.most_common())
        print(f'  AURIX 가드 0x{cid:03X} ({"카메라" if cid == 0x320 else "GPS"}): {tot}프레임 → {s}')
    for (cid, k), d in ex.items():
        if k.startswith('OK'): continue
        vmin, vmax = struct.unpack('<hh', d[20:24]); vlen = struct.unpack('<H', d[24:26])[0]
        print(f'    거부 예 0x{cid:03X} {k}: 헤더 {d[0]:02X} 상태 {d[2]} 속도 {vmin}/{vmax} 유효길이 {vlen} 신뢰도 {d[26]} C {struct.unpack("<4f", d[4:20])}')
    if '--fail-if-not-active' in sys.argv and cnt[0x320]['OK-ACTIVE'] == 0:
        sys.exit(1)


if __name__ == '__main__':
    main()
