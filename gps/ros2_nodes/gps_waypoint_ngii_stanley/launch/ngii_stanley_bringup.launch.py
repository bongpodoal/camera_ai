import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue


def generate_launch_description():
    share = get_package_share_directory('gps_waypoint_ngii_stanley')
    rviz = os.path.join(share, 'rviz', 'stanley_waypoints.rviz')

    args = [
        DeclareLaunchArgument('csv_file'),
        DeclareLaunchArgument('gps_port', default_value='/dev/ttyACM0'),
        DeclareLaunchArgument('gps_baud', default_value='115200'),
        DeclareLaunchArgument('ntrip_host', default_value='RTS2.ngii.go.kr'),
        DeclareLaunchArgument('ntrip_port', default_value='2101'),
        DeclareLaunchArgument('ntrip_user', default_value=os.environ.get('NGII_ID', '')),
        DeclareLaunchArgument('ntrip_password', default_value=os.environ.get('NGII_PW', '')),
        DeclareLaunchArgument(
            'ntrip_mount',
            default_value=os.environ.get('NGII_MOUNT', 'VRS-RTCM31'),
        ),

        # SocketCAN / AURIX PC_COMMAND parameters.
        DeclareLaunchArgument('can_interface', default_value='can0'),
        DeclareLaunchArgument('can_id', default_value='768'),  # 0x300
        DeclareLaunchArgument('can_send_period_ms', default_value='50.0'),
        DeclareLaunchArgument('target_speed_kph', default_value='0.0'),
        DeclareLaunchArgument('can_max_steering_deg', default_value='27.0'),
        DeclareLaunchArgument('invert_steering', default_value='false'),
        DeclareLaunchArgument('can_control_enable', default_value='true'),
        DeclareLaunchArgument('require_active_topic', default_value='true'),
    ]

    gps = Node(
        package='gps_waypoint_ngii_stanley',
        executable='ngii_ntrip_gps_node',
        output='screen',
        parameters=[{
            'port': LaunchConfiguration('gps_port'),
            'baud': ParameterValue(LaunchConfiguration('gps_baud'), value_type=int),
            'ntrip_host': LaunchConfiguration('ntrip_host'),
            'ntrip_port': ParameterValue(LaunchConfiguration('ntrip_port'), value_type=int),
            'user': LaunchConfiguration('ntrip_user'),
            'password': LaunchConfiguration('ntrip_password'),
            'mount': LaunchConfiguration('ntrip_mount'),
            'frame_id': 'gps_link',
            'map_frame': 'map',
        }],
    )

    controller = Node(
        package='gps_waypoint_ngii_stanley',
        executable='stanley_waypoint_node',
        output='screen',
        # Stanley 제어값은 stanley_waypoint_node.py의
        # declare_parameter() 기본값을 그대로 사용한다.
        parameters=[{
            'csv_file': LaunchConfiguration('csv_file'),
            'gps_topic': '/fix',
            'frame_id': 'map',
        }],
    )

    can_command = Node(
        package='gps_waypoint_ngii_stanley',
        executable='aurix_can_command_node',
        name='aurix_can_command_node',
        output='screen',
        parameters=[{
            'interface': LaunchConfiguration('can_interface'),
            'can_id': ParameterValue(LaunchConfiguration('can_id'), value_type=int),
            'send_period_ms': ParameterValue(LaunchConfiguration('can_send_period_ms'), value_type=float),
            'steering_topic': '/steering_angle_deg',
            'active_topic': '/stanley_control_active',
            'require_active_topic': ParameterValue(LaunchConfiguration('require_active_topic'), value_type=bool),
            'target_speed_kph': ParameterValue(LaunchConfiguration('target_speed_kph'), value_type=float),
            'max_abs_speed_kph': 4.0,
            'max_steering_deg': ParameterValue(LaunchConfiguration('can_max_steering_deg'), value_type=float),
            'invert_steering': ParameterValue(LaunchConfiguration('invert_steering'), value_type=bool),
            'control_enable': ParameterValue(LaunchConfiguration('can_control_enable'), value_type=bool),
            'steering_timeout_sec': 0.30,
            'active_timeout_sec': 0.50,
        }],
    )

    tf = Node(
        package='tf2_ros',
        executable='static_transform_publisher',
        output='screen',
        arguments=['0', '0', '0', '0', '0', '0', 'map', 'gps_link'],
    )

    rviz_node = Node(
        package='rviz2',
        executable='rviz2',
        output='screen',
        arguments=['-d', rviz],
    )

    return LaunchDescription(args + [gps, controller, can_command, tf])
