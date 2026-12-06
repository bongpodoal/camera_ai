#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
AURIX Nav Controller (ROS2 버전) - 표준 메카넘 매핑
/cmd_vel 구독 -> TC275로 UART 패킷 전송

[표준 메카넘 규약]
  linear.x  (vx) = 전진/후진
  linear.y  (vy) = 횡이동 (옆으로 게걸음)
  angular.z (wz) = 제자리 회전 (방향 틀기)
펌웨어(FLAG_MECANUM)도 vx/vy/wz를 표준대로 믹싱한다고 가정한다.
※ 만약 회전을 시켰는데 옆으로 가면 펌웨어가 비표준이라는 뜻 ->
   send_command의 vy/wz 인자를 서로 바꾸면 된다.
※ 회전 방향이 반대면 wz_axis 부호(+/-)를 뒤집으면 된다.
"""
import time
import threading

import rclpy
from rclpy.node import Node
from geometry_msgs.msg import Twist
from std_msgs.msg import Float32, Bool, String

from aurix_ros2_nav.aurix_uart_driver import (
    AurixUartDriver, FLAG_ENABLE, FLAG_MECANUM
)

# 펌웨어가 기대하는 축 스케일 (조이스틱 joy.py와 동일한 기본값).
VX_CMD = 700    # 전진 명령 최대 크기
VY_CMD = 700    # 횡이동 명령 최대 크기
WZ_CMD = 700    # 회전 명령 최대 크기


class AurixNavController(Node):
    def __init__(self):
        super().__init__('aurix_nav_controller')

        self.declare_parameter('uart_port', '/dev/ttyUSB0')
        self.declare_parameter('uart_baud', 115200)
        self.declare_parameter('loop_hz', 20)
        self.declare_parameter('max_linear_mps', 0.3)
        self.declare_parameter('max_angular_rps', 1.0)
        self.declare_parameter('speed_level', 1)
        self.declare_parameter('cmd_timeout_s', 0.5)
        self.declare_parameter('obstacle_stop_dist', 0.4)
        self.declare_parameter('obstacle_slow_dist', 0.8)

        self.uart_port = self.get_parameter('uart_port').value
        self.uart_baud = self.get_parameter('uart_baud').value
        self.loop_hz = self.get_parameter('loop_hz').value
        self.max_linear_mps = self.get_parameter('max_linear_mps').value
        self.max_angular_rps = self.get_parameter('max_angular_rps').value
        self.speed_level = self.get_parameter('speed_level').value
        self.cmd_timeout_s = self.get_parameter('cmd_timeout_s').value
        self.obstacle_stop_dist = self.get_parameter('obstacle_stop_dist').value
        self.obstacle_slow_dist = self.get_parameter('obstacle_slow_dist').value

        self._cmd_vx = 0.0
        self._cmd_vy = 0.0      # [표준] 횡이동 명령
        self._cmd_wz = 0.0
        self._last_cmd_t = 0.0
        self._obs_dist = 99.0
        self._estop = False
        self._lock = threading.Lock()

        self.driver = AurixUartDriver(port=self.uart_port, baudrate=self.uart_baud)

        self.create_subscription(Twist, '/cmd_vel', self._cmdvel_cb, 1)
        self.create_subscription(Bool, '/estop', self._estop_cb, 1)

        self.pub_status = self.create_publisher(String, '/aurix/status', 1)
        self.pub_vx_out = self.create_publisher(Float32, '/aurix/vx_cmd', 1)
        self.pub_wz_out = self.create_publisher(Float32, '/aurix/wz_cmd', 1)

        self.get_logger().info("=" * 55)
        self.get_logger().info("  AURIX Nav Controller 시작 (표준 메카넘)")
        self.get_logger().info(f"  UART: {self.uart_port} @ {self.uart_baud}")
        self.get_logger().info(f"  최대 속도: {self.max_linear_mps} m/s")
        self.get_logger().info("=" * 55)

        if not self.driver.connect():
            self.get_logger().error("[AURIX] UART 연결 실패.")
        else:
            self.driver.send_enable()
            time.sleep(0.2)

        self.timer = self.create_timer(1.0 / self.loop_hz, self._send_loop)

    def _cmdvel_cb(self, msg):
        with self._lock:
            self._cmd_vx = msg.linear.x
            self._cmd_vy = msg.linear.y      # [표준] 횡이동 읽기
            self._cmd_wz = msg.angular.z
            self._last_cmd_t = time.time()

    def _estop_cb(self, msg):
        self._estop = msg.data
        if self._estop:
            self.get_logger().warn("[AURIX] E-STOP!")

    def _compute_output(self):
        now = time.time()
        with self._lock:
            cmd_vx = self._cmd_vx
            cmd_vy = self._cmd_vy
            cmd_wz = self._cmd_wz
            age = now - self._last_cmd_t

        if self._estop:
            return None

        if age > self.cmd_timeout_s:
            return 0.0, 0.0, 0.0, 0

        # 전진 방향으로만 장애물 감속/정지 (후진/횡/회전은 그대로)
        scale = 1.0
        if cmd_vx > 0:
            if self._obs_dist <= self.obstacle_stop_dist:
                self.get_logger().warn(f"[AURIX] 장애물! {self._obs_dist:.2f}m")
                return 0.0, 0.0, 0.0, 0
            elif self._obs_dist <= self.obstacle_slow_dist:
                scale = (self._obs_dist - self.obstacle_stop_dist) / \
                        (self.obstacle_slow_dist - self.obstacle_stop_dist)
                scale = max(0.1, min(1.0, scale))

        return cmd_vx * scale, cmd_vy, cmd_wz, self.speed_level

    def _send_cmd(self, vx_mps, vy_mps, wz_rps, speed):
        # 표준 매핑: 각 축을 독립적으로 펌웨어 스케일로 변환.
        # (회전 중 vx를 인위로 깎던 비표준 로직 제거 -> Nav2가 vx/wz를 알아서 조합)
        vx_ratio = max(-1.0, min(1.0, vx_mps / self.max_linear_mps))
        vy_ratio = max(-1.0, min(1.0, vy_mps / self.max_linear_mps))
        wz_ratio = max(-1.0, min(1.0, wz_rps / self.max_angular_rps))

        vx_axis = int(vx_ratio * VX_CMD)
        vy_axis = int(vy_ratio * VY_CMD)
        wz_axis = int(wz_ratio * WZ_CMD)   # 방향 반대면 -wz_ratio 로 부호 뒤집기

        self.driver.send_command(
            vx=vx_axis,
            vy=vy_axis,     # [표준] 횡이동 -> vy
            wz=wz_axis,     # [표준] 회전   -> wz
            flags=FLAG_ENABLE | FLAG_MECANUM | 0x04,
            speed_level=speed
        )

        status = f"vx={vx_axis} vy={vy_axis} wz={wz_axis} spd={speed} obs={self._obs_dist:.2f}m"
        self.pub_status.publish(String(data=status))
        self.pub_vx_out.publish(Float32(data=vx_mps))
        self.pub_wz_out.publish(Float32(data=wz_rps))

    def _send_loop(self):
        if not self.driver.is_connected:
            self.get_logger().warn("[AURIX] 재연결 시도...")
            self.driver.connect()
            return

        result = self._compute_output()

        if result is None:
            self.driver.send_stop(estop=True)
        elif result[3] == 0 and result[0] == 0.0 and result[1] == 0.0 and result[2] == 0.0:
            self.driver.send_stop()
        else:
            vx_mps, vy_mps, wz_rps, speed = result
            self._send_cmd(vx_mps, vy_mps, wz_rps, speed)

    def destroy_node(self):
        self.driver.send_stop()
        self.driver.disconnect()
        super().destroy_node()


def main(args=None):
    rclpy.init(args=args)
    node = AurixNavController()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()
