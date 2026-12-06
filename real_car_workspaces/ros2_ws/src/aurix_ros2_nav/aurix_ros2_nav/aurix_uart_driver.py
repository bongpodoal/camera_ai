#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
AURIX TC275 UART 드라이버 (ROS2 버전)
joy.py와 동일한 12바이트 패킷 형식 사용
"""
import struct
import time
import threading

import serial
from serial import SerialException

SOF1 = 0xAA
SOF2 = 0x55

FLAG_ENABLE = 0x01
FLAG_ESTOP = 0x02
FLAG_MANUAL = 0x04
FLAG_PRECISION = 0x08
FLAG_MECANUM = 0x10
FLAG_BOOSTER = 0x20
FLAG_DIRECT_AB = 0x40

AXIS_SCALE = 10000
UPPER_STEERING_MAX_DEG_X10 = 300


def xor_checksum(data: bytes) -> int:
    checksum = 0
    for value in data:
        checksum ^= value
    return checksum & 0xFF


class AurixUartDriver:
    def __init__(self, port="/dev/ttyUSB2", baudrate=115200):
        self.port = port
        self.baudrate = baudrate
        self.ser = None
        self.is_connected = False
        self._seq = 0
        self._lock = threading.Lock()

    def _next_seq(self):
        with self._lock:
            seq = self._seq
            self._seq = (self._seq + 1) & 0xFF
        return seq

    def connect(self):
        try:
            self.ser = serial.Serial(
                port=self.port,
                baudrate=self.baudrate,
                bytesize=serial.EIGHTBITS,
                parity=serial.PARITY_NONE,
                stopbits=serial.STOPBITS_ONE,
                timeout=0.1,
                write_timeout=0.1,
                xonxoff=False,
                rtscts=False,
                dsrdtr=False,
            )
            self.ser.reset_input_buffer()
            self.ser.reset_output_buffer()
            self.is_connected = True
            print(f"[AURIX] 연결됨: {self.port} @ {self.baudrate}bps")
            return True
        except SerialException as exc:
            print(f"[AURIX] 포트 열기 실패 {self.port}: {exc}")
            self.is_connected = False
            return False

    def disconnect(self):
        if self.ser and self.ser.is_open:
            self.ser.close()
        self.is_connected = False
        print("[AURIX] 포트 닫힘")

    def _build_packet(self, vx, vy, wz, flags, speed_level):
        seq = self._next_seq()
        vx = max(-AXIS_SCALE, min(AXIS_SCALE, int(vx)))
        vy = max(-AXIS_SCALE, min(AXIS_SCALE, int(vy)))
        wz = max(-AXIS_SCALE, min(AXIS_SCALE, int(wz)))
        body = struct.pack(
            "<BBBBBhhh",
            SOF1, SOF2,
            seq & 0xFF,
            flags & 0xFF,
            speed_level & 0xFF,
            vx, vy, wz,
        )
        return body + bytes([xor_checksum(body)])

    def send_command(self, vx=0, vy=0, wz=0, flags=FLAG_ENABLE, speed_level=1):
        pkt = self._build_packet(vx, vy, wz, flags, speed_level)
        return self._send(pkt)

    def send_stop(self, estop=False):
        flags = FLAG_ENABLE | FLAG_MANUAL
        if estop:
            flags |= FLAG_ESTOP
        pkt = self._build_packet(0, 0, 0, flags, 0)
        return self._send(pkt)

    def send_enable(self):
        return self.send_stop(estop=False)

    def _send(self, pkt):
        if not self.is_connected or self.ser is None:
            return False
        try:
            self.ser.write(pkt)
            return True
        except SerialException:
            self.is_connected = False
            return False
