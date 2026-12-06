#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ROS2 버전 set_initial_pose
2D Pose Estimate (RViz)로 위치+방향 찍으면 Cartographer trajectory 재시작
MultiThreadedExecutor + 별도 콜백그룹으로 콜백 내부 spin 데드락 방지
"""
import math
import threading
import time
import rclpy
from ament_index_python.packages import get_package_share_directory
from rclpy.node import Node
from rclpy.callback_groups import MutuallyExclusiveCallbackGroup
from rclpy.executors import MultiThreadedExecutor
from geometry_msgs.msg import PoseWithCovarianceStamped
from cartographer_ros_msgs.srv import StartTrajectory, FinishTrajectory, GetTrajectoryStates


class SetInitialPose(Node):
    def __init__(self):
        super().__init__('set_initial_pose')
        self.declare_parameter('accept_once', True)

        self.done = False
        self._busy = False
        self.accept_once = bool(self.get_parameter('accept_once').value)
        self._last_ignore_log_t = 0.0
        self.config_dir = get_package_share_directory('aurix_ros2_nav') + '/config'

        sub_cb_group = MutuallyExclusiveCallbackGroup()
        self.create_subscription(
            PoseWithCovarianceStamped, '/initialpose', self.pose_cb, 10,
            callback_group=sub_cb_group)

        self.start_cli = self.create_client(StartTrajectory, '/start_trajectory')
        self.finish_cli = self.create_client(FinishTrajectory, '/finish_trajectory')
        self.states_cli = self.create_client(GetTrajectoryStates, '/get_trajectory_states')

        mode = '첫 성공 1회만 적용' if self.accept_once else '반복 재설정 허용'
        self.get_logger().info(f'2D Pose Estimate로 초기 위치와 방향을 찍어주세요! ({mode})')

    def pose_cb(self, msg):
        if self.accept_once and self.done:
            self._log_ignored_pose('초기 위치가 이미 적용되어 추가 /initialpose를 무시합니다.')
            return
        if self._busy:
            self._log_ignored_pose('초기 위치 설정 중이라 추가 /initialpose를 무시합니다.')
            return
        self._busy = True

        x = msg.pose.pose.position.x
        y = msg.pose.pose.position.y
        q = msg.pose.pose.orientation
        yaw = math.atan2(2 * (q.w * q.z + q.x * q.y), 1 - 2 * (q.y * q.y + q.z * q.z))
        self.get_logger().info(f'초기 위치 설정: x={x:.2f}, y={y:.2f}, yaw={math.degrees(yaw):.1f}도')

        # 기존 trajectory 조회 + 종료 (call() 동기 호출 사용, executor가 별도 스레드라 안전)
        try:
            req = GetTrajectoryStates.Request()
            result = self.states_cli.call(req)
            if result is not None:
                for tid in result.trajectory_states.trajectory_id:
                    self.get_logger().info(f'기존 trajectory {tid} 종료 시도')
                    freq = FinishTrajectory.Request()
                    freq.trajectory_id = tid
                    fresult = self.finish_cli.call(freq)
                    if fresult is not None:
                        self.get_logger().info(f'trajectory {tid} 종료 결과: {fresult.status.message}')
        except Exception as e:
            self.get_logger().warn(f'trajectory 조회/종료 중 예외: {e}')

        # 새 trajectory 시작
        req = StartTrajectory.Request()
        req.configuration_directory = self.config_dir
        req.configuration_basename = 'rplidar_a3_localization.lua'
        req.use_initial_pose = True
        req.initial_pose.position.x = x
        req.initial_pose.position.y = y
        req.initial_pose.position.z = 0.0
        req.initial_pose.orientation = q
        req.relative_to_trajectory_id = 0

        self.get_logger().info('start_trajectory 호출 중...')
        try:
            result = self.start_cli.call(req)
            if result is not None:
                self.get_logger().info(f'완료! trajectory id={result.trajectory_id}')
                self.get_logger().info(f'status: {result.status.message}')
                self.get_logger().info('이제 2D Goal Pose로 목표 찍어봐요!')
                self.done = True
            else:
                self.get_logger().error('초기 위치 설정 실패: 응답 None')
        except Exception as e:
            self.get_logger().error(f'start_trajectory 호출 중 예외: {e}')
        finally:
            self._busy = False

    def _log_ignored_pose(self, message):
        now = time.monotonic()
        if now - self._last_ignore_log_t >= 2.0:
            self.get_logger().info(message)
            self._last_ignore_log_t = now


def main(args=None):
    rclpy.init(args=args)
    node = SetInitialPose()
    executor = MultiThreadedExecutor(num_threads=4)
    executor.add_node(node)
    try:
        executor.spin()
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == '__main__':
    main()
