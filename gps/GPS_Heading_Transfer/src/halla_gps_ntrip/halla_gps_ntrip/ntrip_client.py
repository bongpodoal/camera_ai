"""NTRIP v1/v2 caster network transport; never opens the GNSS serial port."""
import base64
import socket
import ssl
import threading
import time


def make_request(host, mountpoint, user='', password='', gga=None):
    mount = mountpoint.strip().lstrip('/')
    if not mount or '\r' in mount or '\n' in mount or ' ' in mount:
        raise ValueError('Invalid NTRIP mountpoint')
    if any(c in host for c in '\r\n'):
        raise ValueError('Invalid caster host')
    lines = [f'GET /{mount} HTTP/1.1', f'Host: {host}', 'User-Agent: NTRIP halla-ros2/1.0',
             'Ntrip-Version: Ntrip/2.0', 'Accept: */*', 'Connection: close']
    if user:
        auth = base64.b64encode(f'{user}:{password}'.encode()).decode()
        lines.append(f'Authorization: Basic {auth}')
    if gga:
        lines.append('Ntrip-GGA: ' + gga.rstrip('\r\n'))
    return ('\r\n'.join(lines) + '\r\n\r\n').encode('ascii')


def read_caster_response(sock):
    """Return payload remainder; support ICY v1 and HTTP v1/v2 streaming headers."""
    data = bytearray()
    while b'\n' not in data:
        chunk = sock.recv(4096)
        if not chunk:
            raise ConnectionError('Caster disconnected before status line')
        data.extend(chunk)
        if len(data) > 16384:
            raise ConnectionError('Caster response too large')
    first, _, tail = bytes(data).partition(b'\n')
    status = first.strip().decode('ascii', 'replace')
    if not (status.startswith('ICY 200') or
            (status.startswith('HTTP/') and len(status.split()) >= 2 and status.split()[1] == '200')):
        raise ConnectionError('Caster rejected request: ' + status[:160])
    if status.startswith('ICY'):
        # NTRIP v1 returns a single status line; stream can begin immediately.
        return tail
    remaining = bytearray(tail)
    while b'\r\n\r\n' not in remaining and b'\n\n' not in remaining:
        if len(remaining) > 16384:
            raise ConnectionError('Caster headers too large')
        chunk = sock.recv(4096)
        if not chunk:
            raise ConnectionError('Caster disconnected in headers')
        remaining.extend(chunk)
    if b'\r\n\r\n' in remaining:
        return bytes(remaining).partition(b'\r\n\r\n')[2]
    return bytes(remaining).partition(b'\n\n')[2]


class NtripWorker:
    def __init__(self, host, port, mountpoint, username, password, tls,
                 get_gga, write_rtcm, log, publish_status, gga_interval=5.0):
        self.host, self.port, self.mount = host, port, mountpoint
        self.username, self.password, self.tls = username, password, tls
        self.get_gga, self.write_rtcm = get_gga, write_rtcm
        self.log, self.publish_status = log, publish_status
        self.gga_interval = max(1.0, gga_interval)
        self.stop_event = threading.Event()
        self.thread = threading.Thread(target=self._loop, daemon=True)
        self.bytes_received = 0
        self.bytes_written = 0
        self._sock = None

    def start(self):
        self.thread.start()

    def stop(self):
        self.stop_event.set()
        if self._sock:
            try:
                self._sock.shutdown(socket.SHUT_RDWR)
            except OSError:
                pass
            try:
                self._sock.close()
            except OSError:
                pass
        self.thread.join(timeout=3.0)

    def _loop(self):
        while not self.stop_event.is_set():
            try:
                self.publish_status('connecting')
                with socket.create_connection((self.host, self.port), timeout=5) as base:
                    if self.tls:
                        sock = ssl.create_default_context().wrap_socket(base, server_hostname=self.host)
                    else:
                        sock = base
                    with sock:
                        self._sock = sock
                        sock.settimeout(1.0)
                        # Some casters require current GGA in the HTTP request.
                        sock.sendall(make_request(self.host, self.mount, self.username,
                                                  self.password, self.get_gga()))
                        pending = read_caster_response(sock)
                        self.publish_status('connected')
                        self.log('NTRIP connected (RTCM stream established)')
                        last_gga = 0.0
                        if pending:
                            self.bytes_received += len(pending)
                            self.bytes_written += self.write_rtcm(pending)
                        while not self.stop_event.is_set():
                            if time.monotonic() - last_gga >= self.gga_interval:
                                gga = self.get_gga()
                                if gga:
                                    sock.sendall(gga.encode('ascii') + b'\r\n')
                                last_gga = time.monotonic()
                            try:
                                data = sock.recv(4096)
                            except socket.timeout:
                                continue
                            if not data:
                                raise ConnectionError('Caster closed connection')
                            self.bytes_received += len(data)
                            self.bytes_written += self.write_rtcm(data)
            except (OSError, ConnectionError, ValueError, ssl.SSLError) as exc:
                if not self.stop_event.is_set():
                    self.log(f'NTRIP connection problem: {exc}', warning=True)
                    self.publish_status('disconnected')
            finally:
                self._sock = None
            self.stop_event.wait(3.0)
