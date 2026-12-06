from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node

def generate_launch_description():
    return LaunchDescription([
        DeclareLaunchArgument('port', default_value='/dev/ttyACM0'),
        DeclareLaunchArgument('baudrate', default_value='115200'),
        DeclareLaunchArgument('frame_id', default_value='gps1'),
        Node(package='halla_gps_receiver', executable='gps_receiver',
             name='gps1_receiver', output='screen', parameters=[{
                 'port': LaunchConfiguration('port'),
                 'baudrate': LaunchConfiguration('baudrate'),
                 'frame_id': LaunchConfiguration('frame_id'),
             }]),
    ])
