# 전체: T7 두 노드(lane_nodes: 확률맵 -> 후보 -> 스테이트머신) + 나의 후처리 노드
#   /lane/prob -> lane_cand_node -> /lane/candidates -> lane_state_node -> /lane/state -> lane_post_node -> /lane/post
from launch import LaunchDescription
from launch_ros.actions import Node

def generate_launch_description():
    return LaunchDescription([
        Node(package='lane_nodes', executable='lane_cand_node', name='lane_cand_node', output='screen'),
        Node(package='lane_nodes', executable='lane_state_node', name='lane_state_node', output='screen',
             parameters=[{'ego_timeout_s': 1.0, 'dt_from_stamp': False}]),
        Node(package='lane_post_nodes', executable='lane_post_node', name='lane_post_node', output='screen',
             parameters=[{'ego_timeout_s': 1.0, 'dt_from_stamp': False}]),
    ])
