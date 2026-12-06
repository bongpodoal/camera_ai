import os
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


def generate_launch_description():
    pkg_share = get_package_share_directory('aurix_ros2_nav')
    config_dir = os.path.join(pkg_share, 'config')

    use_load_state = LaunchConfiguration('use_load_state')
    load_state_filename = LaunchConfiguration('load_state_filename')

    return LaunchDescription([
        DeclareLaunchArgument('use_load_state', default_value='false'),
        DeclareLaunchArgument('load_state_filename', default_value=''),

        Node(
            package='tf2_ros',
            executable='static_transform_publisher',
            name='base_to_laser',
            arguments=['0.0', '0.0', '0.2', '0', '0', '3.14159', 'base_link', 'laser'],
        ),

        Node(
            package='cartographer_ros',
            executable='cartographer_node',
            name='cartographer_node',
            output='screen',
            arguments=[
                '-configuration_directory', config_dir,
                '-configuration_basename', 'rplidar_a3.lua',
            ],
            remappings=[('scan', '/scan')],
        ),

        Node(
            package='cartographer_ros',
            executable='cartographer_occupancy_grid_node',
            name='cartographer_occupancy_grid_node',
            output='screen',
            arguments=['-resolution', '0.05'],
        ),
    ])
