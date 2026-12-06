import os
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, TimerAction
from launch.conditions import IfCondition
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue


def generate_launch_description():
    pkg_f9p_bringup = get_package_share_directory('f9p_bringup')

    device_arg = DeclareLaunchArgument(
        'device',
        default_value=(
            '/dev/serial/by-id/'
            'usb-u-blox_AG_-_www.u-blox.com_u-blox_GNSS_receiver-if00'
        ),
        description='Stable u-blox USB device path for UBX/NMEA/fix data.'
    )

    enable_ntrip_arg = DeclareLaunchArgument(
        'enable_ntrip',
        default_value='true',
        description='Start the NTRIP-to-RTCM serial bridge.'
    )
    caster_host_arg = DeclareLaunchArgument(
        'ntrip_caster_host',
        default_value='RTS1.ngii.go.kr',
        description='NTRIP caster hostname or IP address.'
    )
    caster_port_arg = DeclareLaunchArgument(
        'ntrip_caster_port',
        default_value='2101',
        description='NTRIP caster TCP port.'
    )
    mountpoint_arg = DeclareLaunchArgument(
        'ntrip_mountpoint',
        default_value='VRS-RTCM31',
        description='NTRIP mountpoint.'
    )
    rtcm_device_arg = DeclareLaunchArgument(
        'rtcm_device',
        default_value=(
            '/dev/serial/by-id/'
            'usb-u-blox_AG_F9P__ZED_UART1_DBW8P3R9-if00-port0'
        ),
        description='Dedicated F9P UART1 serial adapter used for RTCM input.'
    )
    rtcm_baudrate_arg = DeclareLaunchArgument(
        'rtcm_baudrate',
        default_value='115200',
        description='F9P UART1 baud rate.'
    )

    ublox_config_path = os.path.join(
        pkg_f9p_bringup,
        'config',
        'ublox_rover.yaml',
    )

    # The driver owns the USB read side and continues to publish the existing
    # /gps1/fix contract used by the waypoint/TRAJ_FD pipeline.
    ublox_gps_node = Node(
        package='ublox_gps',
        executable='ublox_gps_node',
        name='ublox_gps_node',
        output='screen',
        parameters=[
            ublox_config_path,
            {
                'device': LaunchConfiguration('device')
            }
        ],
        remappings=[
            # Explicit remaps for both relative and fully-qualified topic names
            # across ublox_gps deployments; no changes to driving algorithm.
            ('fix', '/gps1/fix'),
            ('/fix', '/gps1/fix'),
            ('/ublox_gps_node/fix', '/gps1/fix'),
            ('navpvt', '/navpvt'),
            ('/ublox_gps_node/navpvt', '/navpvt'),
            ('nmea', '/nmea'),
            ('/ublox_gps_node/nmea', '/nmea'),
        ]
    )

    # The ublox driver exclusively owns USB and publishes live GGA on /nmea.
    # This bridge subscribes to that topic and exclusively owns UART1 for RTCM
    # writes. Credentials are inherited from NTRIP_USERNAME/NTRIP_PASSWORD and
    # never placed in ROS parameters or launch arguments.
    ntrip_rtcm_bridge = TimerAction(
        period=2.0,
        actions=[
            Node(
                package='f9p_bringup',
                executable='ntrip_rtcm_bridge',
                name='ntrip_rtcm_bridge',
                output='screen',
                condition=IfCondition(LaunchConfiguration('enable_ntrip')),
                parameters=[{
                    'caster_host': LaunchConfiguration('ntrip_caster_host'),
                    'caster_port': ParameterValue(
                        LaunchConfiguration('ntrip_caster_port'),
                        value_type=int,
                    ),
                    'mountpoint': LaunchConfiguration('ntrip_mountpoint'),
                    'nmea_topic': '/nmea',
                    'fix_topic': '/gps1/fix',
                    'ubx_device': LaunchConfiguration('device'),
                    'rtcm_device': LaunchConfiguration('rtcm_device'),
                    'rtcm_baudrate': ParameterValue(
                        LaunchConfiguration('rtcm_baudrate'),
                        value_type=int,
                    ),
                }],
            )
        ],
    )

    # GPS to Odometry Node for visualization
    gps_to_odom_node = Node(
        package='f9p_bringup',
        executable='gps_to_odom',
        name='gps_to_odom_node',
        output='screen'
    )

    # Static TF node from base_link to gps frame
    static_tf_node = Node(
        package='tf2_ros',
        executable='static_transform_publisher',
        name='static_tf_pub_base_to_gps',
        arguments=['0', '0', '0', '0', '0', '0', 'base_link', 'gps']
    )

    return LaunchDescription([
        device_arg,
        enable_ntrip_arg,
        caster_host_arg,
        caster_port_arg,
        mountpoint_arg,
        rtcm_device_arg,
        rtcm_baudrate_arg,
        ublox_gps_node,
        ntrip_rtcm_bridge,
        gps_to_odom_node,
        static_tf_node
    ])
