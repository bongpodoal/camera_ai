"""NMEA 0183 GGA parser. Pure Python so it can be tested without ROS."""
from dataclasses import dataclass
from typing import Optional

@dataclass(frozen=True)
class GgaFix:
    latitude: Optional[float]
    longitude: Optional[float]
    altitude_wgs84: Optional[float]
    fix_quality: int
    satellites: int
    hdop: float

def _coordinate(raw: str, hemisphere: str, latitude: bool) -> float:
    if not raw or hemisphere not in ('N','S','E','W'):
        raise ValueError('Invalid coordinate')
    if latitude and hemisphere not in ('N','S') or not latitude and hemisphere not in ('E','W'):
        raise ValueError('Invalid hemisphere')
    value = float(raw)
    degrees = int(value // 100)
    minutes = value - degrees * 100
    if not (0 <= minutes < 60) or degrees > (90 if latitude else 180):
        raise ValueError('Invalid degrees/minutes')
    position = degrees + minutes / 60.0
    if position > (90 if latitude else 180):
        raise ValueError('Coordinate out of range')
    return -position if hemisphere in ('S','W') else position

def parse_gga(sentence: str) -> Optional[GgaFix]:
    sentence = sentence.strip()
    if not sentence.startswith('$') or '*' not in sentence:
        return None
    payload, checksum = sentence[1:].split('*', 1)
    if len(checksum) != 2:
        return None
    try:
        expected = int(checksum, 16)
    except ValueError:
        return None
    actual = 0
    for char in payload:
        actual ^= ord(char)
    if actual != expected:
        return None
    fields = payload.split(',')
    if len(fields) < 12 or fields[0][-3:] != 'GGA':
        return None
    try:
        quality = int(fields[6] or '0')
        sats = max(0, min(255, int(fields[7] or '0')))
        hdop = float(fields[8]) if fields[8] else float('nan')
        if not 0 <= quality <= 255:
            return None
        if quality == 0:
            return GgaFix(None,None,None,quality,sats,hdop)
        lat = _coordinate(fields[2], fields[3], True)
        lon = _coordinate(fields[4], fields[5], False)
        # GGA field 9 is height above mean sea level; field 11 is geoid separation.
        # NavSatFix altitude is WGS84 ellipsoidal height, so add separation.
        altitude = (float(fields[9]) + float(fields[11])
                    if fields[9] and fields[11] else None)
        return GgaFix(lat,lon,altitude,quality,sats,hdop)
    except (ValueError,OverflowError):
        return None
