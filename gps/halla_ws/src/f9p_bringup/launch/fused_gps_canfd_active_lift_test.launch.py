"""FUSED3m real F9P + waypoint adapter + real 0x321 CAN FD ACTIVE.

Physical actuation: run only with vehicle secured, wheels lifted,
no persons in wheel/steering hazard zone, and a physical E-STOP accessible.
No RTK/heading/freshness safety checks are bypassed.
"""

from launch import LaunchDescription
import os
import json
from ament_index_python.packages import get_package_share_directory
from f9p_bringup.zone_schedule import zone_ranges_json
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription, OpaqueFunction
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration, PathJoinSubstitution
from launch_ros.actions import Node
from launch_ros.substitutions import FindPackageShare


def _validate_ntrip_credentials(context, *args, **kwargs):
    if str(LaunchConfiguration('enable_ntrip').perform(context)).lower() == 'true':
        if not os.environ.get('NTRIP_USERNAME') or not os.environ.get('NTRIP_PASSWORD'):
            raise RuntimeError('enable_ntrip=true requires NTRIP_USERNAME and NTRIP_PASSWORD environment variables')
    return []


def generate_launch_description():
    args = [
        # 2026-11-29 카메라PC: 0x321 만 송신 (0x320 은 차선 노드 lane_can_tx_node 가 보냄)
        DeclareLaunchArgument('tx_channels', default_value='waypoint'),
        DeclareLaunchArgument('can_interface', default_value='can0'),
        DeclareLaunchArgument('enable_gps_driver', default_value='true'),
        DeclareLaunchArgument('enable_ntrip', default_value='false'),
        DeclareLaunchArgument('enable_rviz', default_value='true'),
        DeclareLaunchArgument('rviz_config', default_value=os.path.join(
            get_package_share_directory('f9p_bringup'), 'config', 'fused_satellite.rviz')),
        DeclareLaunchArgument('enable_plot', default_value='false'),
        DeclareLaunchArgument('enable_csv_log', default_value='true'),
        DeclareLaunchArgument(
            'gps_device',
            default_value='/dev/serial/by-id/usb-u-blox_AG_-_www.u-blox.com_u-blox_GNSS_receiver-if00',
        ),
        DeclareLaunchArgument(
            'rtcm_device',
            default_value='/dev/serial/by-id/usb-u-blox_AG_F9P__ZED_UART1_DBW8P3R9-if00-port0',
        ),
    ]
    zone_plan_path = os.path.join(get_package_share_directory('f9p_bringup'),
                                  'config', 'zone_plan.json')
    # Strict validation before starting any CAN publisher.
    with open(zone_plan_path, encoding="utf-8") as stream:
        if json.load(stream).get("field_verified") is not True:
            raise RuntimeError("New route zone boundaries require field verification before physical CAN activation.")
    schedule_json = zone_ranges_json(zone_plan_path)
    gps_tracking = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(PathJoinSubstitution([
            FindPackageShare('f9p_bringup'), 'launch', 'fused_gps_waypoints.launch.py'
        ])),
        launch_arguments={
            'enable_gps_driver': LaunchConfiguration('enable_gps_driver'),
            'enable_ntrip': LaunchConfiguration('enable_ntrip'),
            'enable_rviz': LaunchConfiguration('enable_rviz'),
            'rviz_config': LaunchConfiguration('rviz_config'),
            'enable_plot': LaunchConfiguration('enable_plot'),
            'enable_csv_log': LaunchConfiguration('enable_csv_log'),
            'course_segment_ranges_json': schedule_json,
            'gps_device': LaunchConfiguration('gps_device'),
            'rtcm_device': LaunchConfiguration('rtcm_device'),
        }.items(),
    )
    waypoint_adapter = Node(
        package='fma_adas_producers', executable='trajectory_adapter',
        name='waypoint_adapter', output='screen',
        parameters=[{
            'profile': 'waypoint',
            'input_topic': '/fma/goal_gated/waypoint',
            'output_topic': '/fma/adas/waypoint',
            'armed': True,
            'publish_period_sec': 0.05,
            'source_timeout_sec': 0.30,
            'frame_id': 'front_axle',
        }],
    )
    live_can_bridge = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(PathJoinSubstitution([
            FindPackageShare('fma_aurix_bridge'), 'launch', 'aurix_bridge.launch.py'
        ])),
        launch_arguments={
            'can_interface': LaunchConfiguration('can_interface'),
            'dry_run': 'false',
            'start_armed': 'true',
            'tx_channels': LaunchConfiguration('tx_channels'),
        }.items(),
    )
    return LaunchDescription(args + [OpaqueFunction(function=_validate_ntrip_credentials),
                                     gps_tracking, waypoint_adapter, live_can_bridge])
