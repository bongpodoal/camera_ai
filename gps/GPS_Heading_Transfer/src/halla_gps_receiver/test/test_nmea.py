from halla_gps_receiver.nmea import parse_gga

def with_checksum(payload):
    checksum = 0
    for c in payload: checksum ^= ord(c)
    return '$' + payload + f'*{checksum:02X}'

def test_fix():
    msg = with_checksum('GNGGA,123519,3723.2475,N,12701.1234,E,4,15,0.7,50.0,M,20.0,M,,')
    obj = parse_gga(msg)
    assert obj.fix_quality == 4 and obj.satellites == 15
    assert abs(obj.altitude_wgs84 - 70) < 1e-6
    assert abs(obj.latitude - 37.3874583333) < 1e-6
    assert parse_gga(msg[:-2] + '00') is None

def test_no_fix():
    msg = with_checksum('GPGGA,123519,,,,,0,00,99.9,,,,,,')
    obj = parse_gga(msg)
    assert obj.fix_quality == 0 and obj.latitude is None
