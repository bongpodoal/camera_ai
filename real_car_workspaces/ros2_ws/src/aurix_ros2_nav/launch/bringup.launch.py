import os
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import IncludeLaunchDescription, TimerAction, DeclareLaunchArgument
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


def generate_launch_description():
    """
    전체 자동주행 스택을 한 번에 띄우는 통합 런치.
      0s  : RPLidar A3            -> /scan
      0s  : navigation.launch.py  -> static TF + cartographer(localization)
      0s  : set_initial_pose      -> RViz 2D Pose Estimate 대기
      5s  : nav2.launch.py        -> controller/planner/behavior/bt_navigator (가운데 층)
            (cartographer가 /map, TF를 먼저 올리도록 5초 지연 후 Nav2 기동)

    이 런치 실행 후 사람이 할 일은 두 가지뿐:
      1) RViz에서 2D Pose Estimate 로 초기 위치 찍기 (localization 잡기)
      2) waypoint_nav 서비스가 로드한 코스를 /waypoint_start 로 출발
    """
    nav_share = get_package_share_directory('aurix_ros2_nav')
    rplidar_share = get_package_share_directory('rplidar_ros')

    serial_port = LaunchConfiguration('lidar_port')

    return LaunchDescription([
        DeclareLaunchArgument('lidar_port',
                              default_value='/dev/serial/by-id/usb-Silicon_Labs_CP2102_USB_to_UART_Bridge_Controller_0001-if00-port0',
                              description='RPLidar A3 시리얼 포트 (CP2102, by-id 고정)'),

        # --- RPLidar A3 (/scan) ---
        IncludeLaunchDescription(
            PythonLaunchDescriptionSource(
                os.path.join(rplidar_share, 'launch', 'rplidar_a3_launch.py')),
            launch_arguments={'serial_port': serial_port}.items(),
        ),

        # --- static TF + cartographer(localization); final drive command is sent by drive_integration_node ---
        IncludeLaunchDescription(
            PythonLaunchDescriptionSource(
                os.path.join(nav_share, 'launch', 'navigation.launch.py')),
        ),

        # --- 초기 위치 설정 노드 (RViz 2D Pose Estimate 대기) ---
        Node(
            package='aurix_ros2_nav',
            executable='set_initial_pose',
            name='set_initial_pose',
            output='screen',
        ),

        # --- Nav2 가운데 층 (cartographer가 먼저 올라오도록 5초 지연) ---
        TimerAction(
            period=12.0,
            actions=[
                IncludeLaunchDescription(
                    PythonLaunchDescriptionSource(
                        os.path.join(nav_share, 'launch', 'nav2.launch.py')),
                ),
            ],
        ),
    ])
