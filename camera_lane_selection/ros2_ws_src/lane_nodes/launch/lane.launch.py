from launch import LaunchDescription
from launch_ros.actions import Node

def generate_launch_description():
    return LaunchDescription([
        Node(package='lane_nodes', executable='lane_cand_node', name='lane_cand_node', output='screen'),
        Node(package='lane_nodes', executable='lane_state_node', name='lane_state_node', output='screen',
             parameters=[{'ego_timeout_s': 1.0, 'dt_from_stamp': False}]),
    ])
