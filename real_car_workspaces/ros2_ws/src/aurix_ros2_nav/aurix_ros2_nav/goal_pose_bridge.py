#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
goal_pose_bridge
RViz의 '2D Goal Pose'(=/goal_pose 토픽)를 받아서
Nav2 bt_navigator의 navigate_to_pose 액션으로 전달하는 다리 노드.

RViz 기본 도구인 2D Goal Pose 한 번 찍으면 그 좌표로 자율주행 시작.
waypoint_nav.py 없이도 단일 목표 주행 테스트 가능.
"""
import rclpy
from rclpy.node import Node
from rclpy.action import ActionClient
from geometry_msgs.msg import PoseStamped
from nav2_msgs.action import NavigateToPose
from action_msgs.msg import GoalStatus


class GoalPoseBridge(Node):
    def __init__(self):
        super().__init__('goal_pose_bridge')
        self._goal_handle = None
        self.nav_client = ActionClient(self, NavigateToPose, 'navigate_to_pose')
        self.create_subscription(PoseStamped, '/goal_pose', self.goal_cb, 10)
        self.get_logger().info('준비 완료! RViz에서 2D Goal Pose로 목표를 찍어주세요.')

    def goal_cb(self, msg: PoseStamped):
        # 이전 목표가 진행 중이면 취소하고 새 목표로 교체
        if self._goal_handle is not None:
            self.get_logger().info('이전 목표 취소하고 새 목표로 교체합니다.')
            self._goal_handle.cancel_goal_async()
            self._goal_handle = None

        if not self.nav_client.wait_for_server(timeout_sec=5.0):
            self.get_logger().error(
                'navigate_to_pose 서버 없음. Nav2(bt_navigator) 켜져 있는지 확인하세요.')
            return

        goal = NavigateToPose.Goal()
        goal.pose = msg
        # frame_id가 비어 오면 map으로 보정
        if not goal.pose.header.frame_id:
            goal.pose.header.frame_id = 'map'

        x = msg.pose.position.x
        y = msg.pose.position.y
        self.get_logger().info(f'목표 전송: x={x:.2f}, y={y:.2f} (frame={goal.pose.header.frame_id})')

        send_future = self.nav_client.send_goal_async(goal)
        send_future.add_done_callback(self._goal_response_cb)

    def _goal_response_cb(self, future):
        goal_handle = future.result()
        if goal_handle is None or not goal_handle.accepted:
            self.get_logger().warn('목표가 거부되었습니다.')
            return
        self.get_logger().info('목표 수락됨. 주행 시작!')
        self._goal_handle = goal_handle
        result_future = goal_handle.get_result_async()
        result_future.add_done_callback(self._result_cb)

    def _result_cb(self, future):
        result_wrapper = future.result()
        status = result_wrapper.status if result_wrapper else None
        if status == GoalStatus.STATUS_SUCCEEDED:
            self.get_logger().info('목표 도착 완료!')
        elif status == GoalStatus.STATUS_CANCELED:
            self.get_logger().info('목표가 취소되었습니다.')
        else:
            self.get_logger().warn(f'주행 종료 (status={status})')
        self._goal_handle = None


def main(args=None):
    rclpy.init(args=args)
    node = GoalPoseBridge()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()
