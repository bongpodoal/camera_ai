"""Launch only the NGII NTRIP GPS node; never starts the legacy 0x300 sender."""

import os

from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue


def generate_launch_description():
    arguments = [
        DeclareLaunchArgument("gps_port", default_value="/dev/ttyACM0"),
        DeclareLaunchArgument("gps_baud", default_value="115200"),
        DeclareLaunchArgument("ntrip_host", default_value="RTS2.ngii.go.kr"),
        DeclareLaunchArgument("ntrip_port", default_value="2101"),
        DeclareLaunchArgument(
            "ntrip_user",
            default_value=os.environ.get("NGII_ID", ""),
        ),
        DeclareLaunchArgument(
            "ntrip_password",
            default_value=os.environ.get("NGII_PW", ""),
        ),
        DeclareLaunchArgument(
            "ntrip_mount",
            default_value=os.environ.get("NGII_MOUNT", "VRS-RTCM31"),
        ),
    ]

    gps = Node(
        package="gps_waypoint_ngii_stanley",
        executable="ngii_ntrip_gps_node",
        name="ngii_ntrip_gps_node",
        output="screen",
        parameters=[
            {
                "port": LaunchConfiguration("gps_port"),
                "baud": ParameterValue(
                    LaunchConfiguration("gps_baud"),
                    value_type=int,
                ),
                "ntrip_host": ParameterValue(
                    LaunchConfiguration("ntrip_host"),
                    value_type=str,
                ),
                "ntrip_port": ParameterValue(
                    LaunchConfiguration("ntrip_port"),
                    value_type=int,
                ),
                "user": ParameterValue(
                    LaunchConfiguration("ntrip_user"),
                    value_type=str,
                ),
                "password": ParameterValue(
                    LaunchConfiguration("ntrip_password"),
                    value_type=str,
                ),
                "mount": ParameterValue(
                    LaunchConfiguration("ntrip_mount"),
                    value_type=str,
                ),
                "frame_id": "gps_link",
                "map_frame": "map",
            }
        ],
    )

    return LaunchDescription(arguments + [gps])
