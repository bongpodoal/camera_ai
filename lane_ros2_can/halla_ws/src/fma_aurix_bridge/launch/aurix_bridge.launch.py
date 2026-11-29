"""Launch the fail-closed AURIX bridge with explicit safety overrides."""

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue
import os


def generate_launch_description():
    package_share = get_package_share_directory("fma_aurix_bridge")
    default_config = os.path.join(package_share, "config", "aurix_bridge.yaml")

    config_file = LaunchConfiguration("config_file")
    can_interface = LaunchConfiguration("can_interface")
    dry_run = LaunchConfiguration("dry_run")
    start_armed = LaunchConfiguration("start_armed")
    tx_channels = LaunchConfiguration("tx_channels")

    return LaunchDescription(
        [
            DeclareLaunchArgument(
                "config_file",
                default_value=default_config,
                description="AURIX bridge ROS parameter YAML",
            ),
            DeclareLaunchArgument(
                "can_interface",
                default_value="can0",
                description="Linux SocketCAN interface",
            ),
            DeclareLaunchArgument(
                "dry_run",
                default_value="true",
                choices=("true", "false"),
                description="Record frames in memory instead of opening SocketCAN",
            ),
            DeclareLaunchArgument(
                "start_armed",
                default_value="false",
                choices=("true", "false"),
                description="Request armed state at startup (neutral priming still applies)",
            ),
            DeclareLaunchArgument(
                "tx_channels",
                default_value="mrm,traffic,camera,waypoint,parking,avoidance",
                description="2026-11-29: comma list of channels to transmit (waypoint = 0x321 only)",
            ),
            Node(
                package="fma_aurix_bridge",
                executable="aurix_bridge_node",
                name="aurix_bridge",
                output="screen",
                parameters=[
                    config_file,
                    {
                        "can_interface": can_interface,
                        "dry_run": ParameterValue(dry_run, value_type=bool),
                        "start_armed": ParameterValue(start_armed, value_type=bool),
                        "tx_channels": ParameterValue(tx_channels, value_type=str),
                    },
                ],
            ),
        ]
    )
