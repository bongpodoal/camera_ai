#!/usr/bin/env python3
"""ROS2 Humble GPS dummy for isolated, drive-disabled AURIX bench testing."""
import struct

CAN_ID = 0x321


def crc8(data):
    crc = 0xFF
    for b in data:
        crc ^= b
        for _ in range(8):
            crc = ((crc << 1) ^ (0x1D if crc & 0x80 else 0)) & 0xFF
    return crc ^ 0xFF


def payload(seq):
    p = bytearray(32)
    p[:4] = bytes((0xDE, seq & 255, 2, 0))
    struct.pack_into('<H', p, 24, 100)
    p[26] = 100
    p[31] = crc8(CAN_ID.to_bytes(2, 'big') + p[:31])
    return bytes(p)


def main():
    import argparse
    parser = argparse.ArgumentParser(description="GPS dummy for drive-disabled bench testing")
    parser.add_argument("--confirm-drive-disabled", action="store_true", help="Confirm physical drive power is isolated")
    args = parser.parse_args()
    if not args.confirm_drive_disabled:
        parser.error("Isolate drive power before physical CAN transmission; confirmation required.")
    import can
    import rclpy
    from rclpy.node import Node

    class DummyGPS(Node):
        def __init__(self):
            super().__init__('dummy_gps_activegood')
            self.bus = can.Bus(interface='socketcan', channel='can0', fd=True)
            self.seq = 0
            self.count = 0
            self.timer = self.create_timer(0.05, self.send)
            self.get_logger().info('Physical CAN bench (can0): GPS 0x321 ActiveGood, Segment 0, speed 0, BRS OFF')

        def send(self):
            p = payload(self.seq)
            try:
                self.bus.send(can.Message(arbitration_id=CAN_ID, data=p,
                    is_extended_id=False, is_fd=True, bitrate_switch=False), timeout=0.01)
            except can.CanError as exc:
                self.get_logger().error(f'CAN send failed: {exc}')
                return
            self.seq = (self.seq + 1) & 255
            self.count += 1
            if self.count == 1 or self.count % 20 == 0:
                self.get_logger().info(f'TX {self.count}: 321 {p.hex(" ").upper()}')

    rclpy.init(args=[])
    node = None
    try:
        node = DummyGPS()
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        if node is not None:
            node.timer.cancel()
            node.bus.shutdown()
            node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == '__main__':
    main()
