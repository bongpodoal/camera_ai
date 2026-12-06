from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue


def generate_launch_description():
    names = {
        'port': '/dev/ttyACM0', 'baudrate': '115200', 'frame_id': 'gps1',
        'ntrip_enabled': 'true', 'caster_host': '', 'caster_port': '2101',
        'mountpoint': 'FKP-RTCM31', 'use_tls': 'false',
        'gga_interval_sec': '5.0', 'reconnect_sec': '2.0'
    }
    args = [DeclareLaunchArgument(k, default_value=v) for k, v in names.items()]
    typed = {'baudrate': int, 'caster_port': int, 'ntrip_enabled': bool,
             'use_tls': bool, 'gga_interval_sec': float, 'reconnect_sec': float}
    params = {k: ParameterValue(LaunchConfiguration(k), value_type=typed[k])
              if k in typed else LaunchConfiguration(k) for k in names}
    args.append(Node(package='halla_gps_ntrip', executable='gps_ntrip',
                     name='halla_gps_ntrip', output='screen', parameters=[params]))
    return LaunchDescription(args)
