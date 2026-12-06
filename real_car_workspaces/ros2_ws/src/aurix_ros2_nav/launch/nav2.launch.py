import os
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


def generate_launch_description():
    """
    Nav2 (가운데 층) 만 띄우는 런치 파일.
      - controller_server  : /cmd_vel 생성 (drive_integration_node가 구독해 최종 CAN 송신)
      - planner_server     : 전역 경로
      - behavior_server    : 복구 동작(spin/backup/wait)
      - bt_navigator       : navigate_to_pose 액션 서버 (waypoint_nav가 연결)
      - lifecycle_manager  : 위 노드들 자동 activate

    맵/위치추정/TF는 Cartographer가 담당하므로 map_server, amcl 없음.
    먼저 navigation.launch.py(cartographer)를 띄운 뒤
    이 파일을 실행하면 됨.
    """
    pkg_share = get_package_share_directory('aurix_ros2_nav')
    default_params = os.path.join(pkg_share, 'config', 'nav2_params.yaml')

    params_file = LaunchConfiguration('params_file')
    autostart = LaunchConfiguration('autostart')

    lifecycle_nodes = [
        'controller_server',
        'planner_server',
        'behavior_server',
        'bt_navigator',
    ]

    return LaunchDescription([
        DeclareLaunchArgument('params_file', default_value=default_params),
        DeclareLaunchArgument('autostart', default_value='true'),

        Node(
            package='nav2_controller',
            executable='controller_server',
            name='controller_server',
            output='screen',
            parameters=[params_file],
            # 컨트롤러는 /cmd_vel 로 발행하고, 최종 CAN 송신은 drive_integration_node가 담당한다.
            remappings=[('cmd_vel', '/cmd_vel')],
        ),

        Node(
            package='nav2_planner',
            executable='planner_server',
            name='planner_server',
            output='screen',
            parameters=[params_file],
        ),

        Node(
            package='nav2_behaviors',
            executable='behavior_server',
            name='behavior_server',
            output='screen',
            parameters=[params_file],
        ),

        Node(
            package='nav2_bt_navigator',
            executable='bt_navigator',
            name='bt_navigator',
            output='screen',
            parameters=[params_file],
        ),

        Node(
            package='nav2_lifecycle_manager',
            executable='lifecycle_manager',
            name='lifecycle_manager_navigation',
            output='screen',
            parameters=[{
                'autostart': autostart,
                'node_names': lifecycle_nodes,
            }],
        ),
    ])
