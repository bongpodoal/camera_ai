# 나의 후처리 노드만 실행 (T7 노드가 /lane/state 를 따로 발행하는 경우)
from launch import LaunchDescription
from launch_ros.actions import Node

def generate_launch_description():
    return LaunchDescription([
        Node(package='lane_post_nodes', executable='lane_post_node', name='lane_post_node', output='screen',
             parameters=[{'ego_timeout_s': 1.0, 'dt_from_stamp': False}]),
    ])
