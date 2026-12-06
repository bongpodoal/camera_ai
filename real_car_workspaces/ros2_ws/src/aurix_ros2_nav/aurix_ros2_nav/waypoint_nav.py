#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ROS2 버전 waypoint_nav
Publish Point로 웨이포인트 여러 개 찍고 /waypoint_start 토픽으로 순서대로 주행
Nav2 action server(NavigateToPose) 사용 - MultiThreadedExecutor로 데드락 방지
"""
import os
import json
import time

import rclpy
from rclpy.node import Node
from rclpy.action import ActionClient
from rclpy.callback_groups import ReentrantCallbackGroup
from rclpy.executors import MultiThreadedExecutor
from rclpy.qos import DurabilityPolicy, HistoryPolicy, QoSProfile, ReliabilityPolicy
from geometry_msgs.msg import PointStamped, Point
from std_msgs.msg import String
from visualization_msgs.msg import MarkerArray, Marker
from nav2_msgs.action import NavigateToPose
from action_msgs.msg import GoalStatus


class WaypointNav(Node):
    def __init__(self):
        super().__init__('waypoint_nav')
        self.waypoints = []
        self.running = False
        self.stop_requested = False
        self.current_goal_handle = None
        self.result_colors = {}
        self._goal_index = 0

        # 웨이포인트 저장 폴더 (~/.aurix_waypoints/)
        self.wp_dir = os.path.expanduser('~/.aurix_waypoints')
        os.makedirs(self.wp_dir, exist_ok=True)

        # 켤 때 자동으로 불러올 코스 이름 (기본 'default')
        # 다른 코스로 켜기: ros2 run aurix_ros2_nav waypoint_nav --ros-args -p course:=route1
        self.declare_parameter('course', 'default')
        self.declare_parameter('nav_server_wait_timeout_s', 0.0)

        sub_cb_group = ReentrantCallbackGroup()
        self.create_subscription(PointStamped, '/clicked_point', self.point_cb, 10,
                                  callback_group=sub_cb_group)
        self.create_subscription(String, '/waypoint_start', self.start_cb, 10,
                                  callback_group=sub_cb_group)
        self.create_subscription(String, '/waypoint_stop', self.stop_cb, 10,
                                  callback_group=sub_cb_group)
        self.create_subscription(String, '/waypoint_clear', self.clear_cb, 10,
                                  callback_group=sub_cb_group)
        self.create_subscription(String, '/waypoint_save', self.save_cb, 10,
                                  callback_group=sub_cb_group)
        self.create_subscription(String, '/waypoint_load', self.load_cb, 10,
                                  callback_group=sub_cb_group)

        marker_qos = QoSProfile(
            depth=10,
            history=HistoryPolicy.KEEP_LAST,
            reliability=ReliabilityPolicy.RELIABLE,
            durability=DurabilityPolicy.TRANSIENT_LOCAL,
        )
        self.marker_pub = self.create_publisher(MarkerArray, '/waypoint_markers', marker_qos)
        self.progress_pub = self.create_publisher(String, '/waypoint_progress', 10)

        action_cb_group = ReentrantCallbackGroup()
        self.nav_client = ActionClient(self, NavigateToPose, 'navigate_to_pose',
                                        callback_group=action_cb_group)

        self.get_logger().info('준비 완료! Publish Point로 웨이포인트 찍어주세요')
        self.get_logger().info("시작: ros2 topic pub /waypoint_start std_msgs/String \"data: 'go'\" --once")
        self.get_logger().info("삭제: ros2 topic pub /waypoint_clear std_msgs/String \"data: 'clear'\" --once")
        self.get_logger().info("저장: ros2 topic pub /waypoint_save std_msgs/String \"data: 'route1'\" --once")
        self.get_logger().info("불러오기: ros2 topic pub /waypoint_load std_msgs/String \"data: 'route1'\" --once")

        # 켤 때 저장된 코스 자동 로드
        self._auto_load_course()

    def _auto_load_course(self):
        course = self.get_parameter('course').get_parameter_value().string_value or 'default'
        path = os.path.join(self.wp_dir, course + '.json')
        if not os.path.exists(path):
            self.get_logger().info(f"자동 로드할 코스 '{course}' 없음 (직접 찍어주세요)")
            return
        try:
            with open(path, 'r') as f:
                data = json.load(f)
            self.waypoints = [(float(d['x']), float(d['y'])) for d in data]
            self.get_logger().info(f"코스 '{course}' 자동 로드: {len(self.waypoints)}개")
            self.get_logger().info("출발: ros2 topic pub /waypoint_start std_msgs/String \"data: 'go'\" --once")
            self._publish_progress('loaded', index=None)
            # RViz가 늦게 뜰 수 있으니 마커를 초반에 여러 번 재발행
            self._marker_repeat = 0
            self._marker_timer = self.create_timer(1.0, self._republish_markers)
        except (OSError, ValueError, KeyError) as e:
            self.get_logger().error(f'자동 로드 실패: {e}')

    def _publish_progress(self, state, index=None, status=None):
        payload = {
            'state': str(state),
            'total': len(self.waypoints),
            'running': bool(self.running),
        }
        if index is not None:
            payload['index'] = int(index)
            payload['number'] = int(index) + 1
            if 0 <= index < len(self.waypoints):
                x, y = self.waypoints[index]
                payload['x'] = x
                payload['y'] = y
        if status is not None:
            payload['status'] = status
        self.progress_pub.publish(String(data=json.dumps(payload, separators=(',', ':'))))

    def _republish_markers(self):
        if self._marker_repeat >= 5:
            self._marker_timer.cancel()
            return
        self.publish_markers()
        self._marker_repeat += 1

    def point_cb(self, msg):
        if self.running:
            return
        x, y = msg.point.x, msg.point.y
        self.waypoints.append((x, y))
        self.get_logger().info(f'웨이포인트 추가: x={x:.2f}, y={y:.2f} (총 {len(self.waypoints)}개)')
        self._publish_progress('point_added', index=len(self.waypoints) - 1)
        self.publish_markers()

    def publish_markers(self, active_idx=None):
        ma = MarkerArray()
        for i, (wx, wy) in enumerate(self.waypoints):
            m = Marker()
            m.header.frame_id = 'map'
            m.header.stamp = self.get_clock().now().to_msg()
            m.ns = 'waypoints'
            m.id = i
            m.type = Marker.SPHERE
            m.action = Marker.ADD
            m.pose.position.x = wx
            m.pose.position.y = wy
            m.pose.position.z = 0.1
            m.pose.orientation.w = 1.0
            m.scale.x = m.scale.y = m.scale.z = 0.3

            if i in self.result_colors:
                r, g, b = self.result_colors[i]
            elif active_idx == i:
                r, g, b = (1.0, 1.0, 0.0)
            else:
                r, g, b = (0.0, 0.8, 1.0)
            m.color.r, m.color.g, m.color.b, m.color.a = r, g, b, 1.0
            ma.markers.append(m)

            t = Marker()
            t.header.frame_id = 'map'
            t.header.stamp = self.get_clock().now().to_msg()
            t.ns = 'waypoint_labels'
            t.id = i + 1000
            t.type = Marker.TEXT_VIEW_FACING
            t.action = Marker.ADD
            t.pose.position.x = wx
            t.pose.position.y = wy
            t.pose.position.z = 0.5
            t.pose.orientation.w = 1.0
            t.scale.z = 0.4
            t.color.r = t.color.g = t.color.b = t.color.a = 1.0
            t.text = f'WP{i+1}'
            ma.markers.append(t)

        if len(self.waypoints) > 1:
            l = Marker()
            l.header.frame_id = 'map'
            l.header.stamp = self.get_clock().now().to_msg()
            l.ns = 'waypoint_lines'
            l.id = 9999
            l.type = Marker.LINE_STRIP
            l.action = Marker.ADD
            l.pose.orientation.w = 1.0
            l.scale.x = 0.05
            l.color.r, l.color.g, l.color.b, l.color.a = 0.0, 1.0, 0.5, 0.8
            for wx, wy in self.waypoints:
                l.points.append(Point(x=wx, y=wy, z=0.1))
            ma.markers.append(l)

        self.marker_pub.publish(ma)

    def clear_cb(self, msg):
        if self.running:
            self.get_logger().warn('실행 중엔 못 지워요!')
            return
        self.waypoints = []
        self.result_colors = {}
        ma = MarkerArray()
        for ns, base_id in [('waypoints', 0), ('waypoint_labels', 1000), ('waypoint_lines', 9999)]:
            for i in range(100):
                m = Marker()
                m.ns = ns
                m.id = base_id + i if ns != 'waypoint_lines' else base_id
                m.action = Marker.DELETE
                ma.markers.append(m)
        self.marker_pub.publish(ma)
        self.get_logger().info('웨이포인트 전부 삭제!')
        self._publish_progress('cleared', index=None)

    def _wp_path(self, msg):
        """메시지 data를 파일명으로 사용. 비어있으면 'default'."""
        name = (msg.data or '').strip() or 'default'
        # 경로/확장자 안전 처리
        name = os.path.basename(name)
        if not name.endswith('.json'):
            name += '.json'
        return os.path.join(self.wp_dir, name)

    def save_cb(self, msg):
        if self.running:
            self.get_logger().warn('실행 중엔 저장 못 해요!')
            return
        if not self.waypoints:
            self.get_logger().warn('저장할 웨이포인트가 없어요!')
            return
        path = self._wp_path(msg)
        try:
            with open(path, 'w') as f:
                json.dump([{'x': x, 'y': y} for x, y in self.waypoints], f, indent=2)
            self.get_logger().info(f'웨이포인트 {len(self.waypoints)}개 저장됨 -> {path}')
        except OSError as e:
            self.get_logger().error(f'저장 실패: {e}')

    def load_cb(self, msg):
        if self.running:
            self.get_logger().warn('실행 중엔 불러오기 못 해요!')
            return
        path = self._wp_path(msg)
        if not os.path.exists(path):
            self.get_logger().error(f'파일 없음: {path}')
            self.get_logger().info(f'저장된 목록: {os.listdir(self.wp_dir)}')
            return
        try:
            with open(path, 'r') as f:
                data = json.load(f)
            self.waypoints = [(float(d['x']), float(d['y'])) for d in data]
            self.result_colors = {}
            self.publish_markers()
            self.get_logger().info(f'웨이포인트 {len(self.waypoints)}개 불러옴 <- {path}')
            self.get_logger().info("바로 출발하려면: ros2 topic pub /waypoint_start std_msgs/String \"data: 'go'\" --once")
            self._publish_progress('loaded', index=None)
        except (OSError, ValueError, KeyError) as e:
            self.get_logger().error(f'불러오기 실패: {e}')

    def _parse_start_index(self, msg):
        text = (msg.data or '').strip().lower()
        if not text or text in ('go', 'start', 'run'):
            return 0
        parts = ''.join(ch if ch.isdigit() else ' ' for ch in text).split()
        if not parts:
            return 0
        number = int(parts[0])
        if number <= 1:
            return 0
        return min(number - 1, len(self.waypoints) - 1)

    def _wait_future(self, future, timeout_sec):
        deadline = None if timeout_sec is None else time.monotonic() + float(timeout_sec)
        while rclpy.ok() and not self.stop_requested and not future.done():
            if deadline is not None and time.monotonic() >= deadline:
                return False
            time.sleep(0.05)
        return future.done()

    def start_cb(self, msg):
        if not self.waypoints:
            self.get_logger().warn('웨이포인트가 없어요! Publish Point로 먼저 찍어주세요')
            return
        if self.running:
            return
        start_index = self._parse_start_index(msg)
        self.running = True
        self.stop_requested = False
        self.result_colors = {}
        self._goal_index = start_index
        self.get_logger().info(
            f'웨이포인트 {len(self.waypoints)}개 중 WP{start_index + 1}부터 시작!'
        )
        self._publish_progress('started', index=start_index)
        self._run_all_goals(start_index)

    def stop_cb(self, msg):
        if not self.running:
            return
        if not self.stop_requested:
            reason = (msg.data or 'stop').strip()
            self.get_logger().info(f'웨이포인트 주행 정지 요청: {reason}')
            self._publish_progress('stop_requested', index=self._goal_index, status=reason)
        self.stop_requested = True
        if self.current_goal_handle is not None:
            try:
                self.current_goal_handle.cancel_goal_async()
            except Exception as e:
                self.get_logger().warn(f'목표 취소 요청 실패: {e}')

    def _run_all_goals(self, start_index=0):
        """동기적으로 웨이포인트 하나씩 순회 (call() 사용, 별도 스레드에서 안전하게 블로킹)"""
        self.get_logger().info('navigate_to_pose 서버 확인 중...')
        wait_timeout = float(self.get_parameter('nav_server_wait_timeout_s').value)
        wait_started = time.monotonic()
        last_wait_log = 0.0
        while rclpy.ok() and not self.stop_requested:
            if self.nav_client.wait_for_server(timeout_sec=1.0):
                break
            elapsed = time.monotonic() - wait_started
            if wait_timeout > 0.0 and elapsed >= wait_timeout:
                self.get_logger().error(
                    f'navigate_to_pose action server 없음 ({elapsed:.0f}s 대기). '
                    'Nav2 켜져 있는지 확인하세요.'
                )
                self.running = False
                self._publish_progress('nav_server_missing', index=start_index)
                return
            if elapsed - last_wait_log >= 10.0:
                last_wait_log = elapsed
                self.get_logger().info(
                    f'navigate_to_pose 서버 대기 중... ({elapsed:.0f}s)'
                )
        else:
            self.running = False
            self._publish_progress('stopped_before_nav_ready', index=start_index)
            return
        self.get_logger().info('서버 연결됨. 주행 시작!')

        for i in range(start_index, len(self.waypoints)):
            if self.stop_requested:
                break
            x, y = self.waypoints[i]
            self._goal_index = i
            self.publish_markers(active_idx=i)
            self.get_logger().info(f'[{i+1}/{len(self.waypoints)}] 이동 중: x={x:.2f}, y={y:.2f}')
            self._publish_progress('moving', index=i)

            goal_msg = NavigateToPose.Goal()
            goal_msg.pose.header.frame_id = 'map'
            goal_msg.pose.header.stamp = self.get_clock().now().to_msg()
            goal_msg.pose.pose.position.x = x
            goal_msg.pose.pose.position.y = y
            goal_msg.pose.pose.orientation.w = 1.0

            goal_handle = None
            for attempt in range(1, 4):
                send_goal_future = self.nav_client.send_goal_async(goal_msg)
                if not self._wait_future(send_goal_future, 10.0):
                    self.get_logger().warn(f'WP{i+1} 목표 요청 타임아웃 ({attempt}/3)')
                else:
                    goal_handle = send_goal_future.result()
                    if goal_handle is not None and goal_handle.accepted:
                        break
                    self.get_logger().warn(f'WP{i+1} 목표 거부됨 ({attempt}/3)')
                goal_handle = None
                if attempt < 3 and not self.stop_requested:
                    time.sleep(1.0)

            if goal_handle is None:
                self.result_colors[i] = (1.0, 0.0, 0.0)
                self._publish_progress('rejected', index=i)
                continue

            self.current_goal_handle = goal_handle
            result_future = goal_handle.get_result_async()
            deadline = time.monotonic() + 120.0
            cancel_sent = False
            while rclpy.ok() and not result_future.done():
                if self.stop_requested and not cancel_sent:
                    try:
                        goal_handle.cancel_goal_async()
                    except Exception as e:
                        self.get_logger().warn(f'목표 취소 요청 실패: {e}')
                    cancel_sent = True
                if time.monotonic() >= deadline:
                    self.get_logger().warn(f'WP{i+1} 결과 대기 타임아웃')
                    try:
                        goal_handle.cancel_goal_async()
                    except Exception:
                        pass
                    break
                time.sleep(0.05)

            self.current_goal_handle = None

            if self.stop_requested:
                self.result_colors[i] = (1.0, 0.6, 0.0)
                self._publish_progress('stopped', index=i)
                break

            if not result_future.done():
                self.result_colors[i] = (1.0, 0.0, 0.0)
                self._publish_progress('timeout', index=i)
                continue

            result_wrapper = result_future.result()

            if result_wrapper is not None and result_wrapper.status == GoalStatus.STATUS_SUCCEEDED:
                self.get_logger().info(f'WP{i+1} 도착!')
                self.result_colors[i] = (0.0, 1.0, 0.0)
                self._publish_progress('succeeded', index=i)
            else:
                status = result_wrapper.status if result_wrapper else 'unknown'
                self.get_logger().warn(f'WP{i+1} 실패 (status={status})')
                self.result_colors[i] = (1.0, 0.0, 0.0)
                self._publish_progress('failed', index=i, status=status)

        self.publish_markers()
        if self.stop_requested:
            self.get_logger().info('웨이포인트 주행 정지됨')
            self._publish_progress('stopped', index=self._goal_index)
        else:
            self.get_logger().info('모든 웨이포인트 완료!')
            self._publish_progress('done', index=len(self.waypoints) - 1)
        self.running = False
        self.stop_requested = False


def main(args=None):
    rclpy.init(args=args)
    node = WaypointNav()
    executor = MultiThreadedExecutor(num_threads=4)
    executor.add_node(node)
    try:
        executor.spin()
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()
