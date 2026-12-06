"""Launch ZED-F9P (optional) and unchanged FUSED 3 m GPS waypoint tracker.

Safety: no CAN transmitter is started. RTK tracking gate remains unchanged.
"""
from launch import LaunchDescription
import os
from ament_index_python.packages import get_package_share_directory
from f9p_bringup.zone_schedule import zone_ranges_json
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription, OpaqueFunction
from launch.conditions import IfCondition
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration, PathJoinSubstitution
from launch_ros.substitutions import FindPackageShare
from launch_ros.actions import Node


def _validate_ntrip_credentials(context, *args, **kwargs):
    if str(LaunchConfiguration('enable_ntrip').perform(context)).lower() == 'true':
        if not os.environ.get('NTRIP_USERNAME') or not os.environ.get('NTRIP_PASSWORD'):
            raise RuntimeError('NTRIP_USERNAME and NTRIP_PASSWORD are required when enable_ntrip=true')
    return []


def generate_launch_description():
    device_default = (
        '/dev/serial/by-id/'
        'usb-u-blox_AG_-_www.u-blox.com_u-blox_GNSS_receiver-if00'
    )
    rtcm_default = (
        '/dev/serial/by-id/'
        'usb-u-blox_AG_F9P__ZED_UART1_DBW8P3R9-if00-port0'
    )

    satellite_rviz_config = os.path.join(
        get_package_share_directory('f9p_bringup'),
        'config', 'fused_satellite.rviz'
    )
    zone_schedule = zone_ranges_json(os.path.join(
        get_package_share_directory('f9p_bringup'),
        'config', 'zone_plan.json'))
    arguments = [
        DeclareLaunchArgument('rviz_config', default_value=satellite_rviz_config),
        DeclareLaunchArgument('enable_gps_driver', default_value='true'),
        DeclareLaunchArgument('enable_ntrip', default_value='false'),
        DeclareLaunchArgument('gps_device', default_value=device_default),
        DeclareLaunchArgument('rtcm_device', default_value=rtcm_default),
        DeclareLaunchArgument('fix_topic', default_value='/gps1/fix'),
        DeclareLaunchArgument('navpvt_topic', default_value='/navpvt'),
        DeclareLaunchArgument('enable_plot', default_value='false'),
        DeclareLaunchArgument('enable_rviz', default_value='true'),
        DeclareLaunchArgument('enable_csv_log', default_value='true'),
        DeclareLaunchArgument('course_segment_ranges_json', default_value=zone_schedule),
    ]

    f9p = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(PathJoinSubstitution([
            FindPackageShare('f9p_bringup'), 'launch', 'f9p_rover.launch.py'
        ])),
        condition=IfCondition(LaunchConfiguration('enable_gps_driver')),
        launch_arguments={
            'device': LaunchConfiguration('gps_device'),
            'rtcm_device': LaunchConfiguration('rtcm_device'),
            'enable_ntrip': LaunchConfiguration('enable_ntrip'),
        }.items(),
    )

    csv_path = PathJoinSubstitution([
        FindPackageShare('gps_waypoint_tracker_ros2'),
        'config', 'waypoints', 'fused_waypoints_3m.csv'
    ])
    tracker = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(PathJoinSubstitution([
            FindPackageShare('gps_waypoint_tracker_ros2'),
            'launch', 'gps_waypoint_tracker.launch.py'
        ])),
        launch_arguments={
            'csv_path': csv_path,
            'fix_topic': LaunchConfiguration('fix_topic'),
            'navpvt_topic': LaunchConfiguration('navpvt_topic'),
            'enable_plot': LaunchConfiguration('enable_plot'),
            'enable_rviz': LaunchConfiguration('enable_rviz'),
            'enable_csv_log': LaunchConfiguration('enable_csv_log'),
            'course_segment_ranges_json': LaunchConfiguration('course_segment_ranges_json'),
            'rviz_config': LaunchConfiguration('rviz_config'),
        }.items(),
    )
    satellite_anchor = Node(
        package='f9p_bringup',
        executable='satellite_map_anchor',
        name='satellite_map_anchor',
        output='screen',
        condition=IfCondition(LaunchConfiguration('enable_rviz')),
        parameters=[{
            'csv_path': csv_path,
            'anchor_topic': '/jigu/satellite/anchor_fix',
        }],
    )
    destination_gate = Node(
        package='f9p_bringup',
        executable='rviz_destination_gate',
        name='rviz_destination_gate',
        output='screen',
        parameters=[{
            'csv_path': csv_path,
            'frame_id': 'map',
            'click_topic': '/clicked_point',
            'pose_goal_topic': '/goal_pose',
            'position_topic': LaunchConfiguration('fix_topic'),
            'waypoint_source_topic': '/fma/source/waypoint',
            'waypoint_output_topic': '/fma/goal_gated/waypoint',
            'mrm_output_topic': '/fma/adas/mrm',
            'goal_click_tolerance_m': 6.0,
            'goal_stop_radius_m': 0.8,
        }],
    )
    return LaunchDescription(arguments + [OpaqueFunction(function=_validate_ntrip_credentials), f9p, satellite_anchor, tracker, destination_gate])
