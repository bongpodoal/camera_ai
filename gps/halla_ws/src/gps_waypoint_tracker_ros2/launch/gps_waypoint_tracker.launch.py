"""Launch the ROS2 GPS waypoint tracker."""

import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.conditions import IfCondition
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue


def generate_launch_description():
    share = get_package_share_directory("gps_waypoint_tracker_ros2")
    default_rviz_config = os.path.join(
        share,
        "rviz",
        "gps_waypoint_tracker.rviz",
    )

    rviz_config = LaunchConfiguration("rviz_config")
    csv_path = LaunchConfiguration("csv_path")
    fix_topic = LaunchConfiguration("fix_topic")
    navpvt_topic = LaunchConfiguration("navpvt_topic")
    enable_plot = LaunchConfiguration("enable_plot")
    enable_csv_log = LaunchConfiguration("enable_csv_log")
    enable_rviz = LaunchConfiguration("enable_rviz")
    log_directory = LaunchConfiguration("log_directory")
    log_period_sec = LaunchConfiguration("log_period_sec")
    dt = LaunchConfiguration("dt")
    tau = LaunchConfiguration("tau")
    final_stop_radius_m = LaunchConfiguration("final_stop_radius_m")
    wheelbase_m = LaunchConfiguration("wheelbase_m")
    lookahead_min_m = LaunchConfiguration("lookahead_min_m")
    lookahead_gain_s = LaunchConfiguration("lookahead_gain_s")
    lookahead_max_m = LaunchConfiguration("lookahead_max_m")
    speed_filter_alpha = LaunchConfiguration("speed_filter_alpha")
    rtk_max_horizontal_variance_m2 = LaunchConfiguration(
        "rtk_max_horizontal_variance_m2"
    )
    rtk_navpvt_max_h_acc_mm = LaunchConfiguration(
        "rtk_navpvt_max_h_acc_mm"
    )
    rtk_navpvt_timeout_sec = LaunchConfiguration(
        "rtk_navpvt_timeout_sec"
    )
    rtk_ready_hold_sec = LaunchConfiguration("rtk_ready_hold_sec")
    heading_invalid_hold_sec = LaunchConfiguration("heading_invalid_hold_sec")
    force_route_tangent_heading = LaunchConfiguration(
        "force_route_tangent_heading"
    )
    trajectory_topic = LaunchConfiguration("trajectory_topic")
    trajectory_enabled = LaunchConfiguration("trajectory_enabled")
    trajectory_lookahead_m = LaunchConfiguration("trajectory_lookahead_m")
    min_fit_points = LaunchConfiguration("min_fit_points")
    cruise_speed_mps = LaunchConfiguration("cruise_speed_mps")
    course_segment_ranges_json = LaunchConfiguration(
        "course_segment_ranges_json"
    )

    arguments = [
        DeclareLaunchArgument(
            "rviz_config", default_value=default_rviz_config,
            description="RViz config file; satellite map uses f9p_bringup/config/fused_satellite.rviz",
        ),
        DeclareLaunchArgument(
            "csv_path",
            default_value=os.path.join(
                share,
                "config",
                "waypoints",
                "fused_waypoints_3m.csv",
            ),
            description="Waypoint CSV path (FUSED 3m route by default; override with csv_path:=...).",
        ),
        DeclareLaunchArgument(
            "fix_topic",
            default_value="/gps1/fix",
            description="sensor_msgs/msg/NavSatFix input topic.",
        ),
        DeclareLaunchArgument(
            "navpvt_topic",
            default_value="/navpvt",
            description="ublox_msgs/msg/NavPVT RTK quality input topic.",
        ),
        DeclareLaunchArgument(
            "enable_plot",
            default_value="true",
            description="Show the matplotlib waypoint window.",
        ),
        DeclareLaunchArgument(
            "enable_csv_log",
            default_value="true",
            description="Start the synchronized drive CSV logger.",
        ),
        DeclareLaunchArgument(
            "enable_rviz",
            default_value="true",
            description="Start RViz2 with waypoint and GPS displays.",
        ),
        DeclareLaunchArgument(
            "log_directory",
            default_value=os.path.join(
                os.path.expanduser("~"),
                "fma_gps_logs",
            ),
            description="Directory for timestamped drive CSV files.",
        ),
        DeclareLaunchArgument(
            "log_period_sec",
            default_value="0.05",
            description="CSV snapshot period; 0.05 s is 20 Hz.",
        ),
        DeclareLaunchArgument(
            "dt",
            default_value="0.05",
            description="LPF sample period in seconds.",
        ),
        DeclareLaunchArgument(
            "tau",
            default_value="0.12",
            description="LPF time constant in seconds (final smoothing only).",
        ),
        DeclareLaunchArgument(
            "final_stop_radius_m",
            default_value="0.8",
            description="Latch final waypoint STOP inside this radius.",
        ),
        DeclareLaunchArgument(
            "wheelbase_m",
            default_value="0.44",
            description="Vehicle wheelbase for Pure Pursuit curvature.",
        ),
        DeclareLaunchArgument(
            "lookahead_min_m",
            default_value="1.5",
            description="Minimum Pure Pursuit lookahead distance.",
        ),
        DeclareLaunchArgument(
            "lookahead_gain_s",
            default_value="0.6",
            description="Speed-proportional lookahead gain (Ld += gain*v).",
        ),
        DeclareLaunchArgument(
            "lookahead_max_m",
            default_value="4.0",
            description="Maximum Pure Pursuit lookahead distance.",
        ),
        DeclareLaunchArgument(
            "speed_filter_alpha",
            default_value="0.3",
            description="Smoothing factor for GPS-delta speed estimate.",
        ),
        DeclareLaunchArgument(
            "rtk_max_horizontal_variance_m2",
            default_value="0.09",
            description="Maximum NavSatFix xx/yy variance allowed for drive.",
        ),
        DeclareLaunchArgument(
            "rtk_navpvt_max_h_acc_mm",
            default_value="300.0",
            description="Maximum NavPVT horizontal accuracy estimate.",
        ),
        DeclareLaunchArgument(
            "rtk_navpvt_timeout_sec",
            default_value="0.5",
            description="Maximum age of the NavPVT RTK quality sample.",
        ),
        DeclareLaunchArgument(
            "rtk_ready_hold_sec",
            default_value="2.0",
            description="Continuous good-quality hold before enabling drive.",
        ),
        DeclareLaunchArgument(
            "heading_invalid_hold_sec",
            default_value="0.6",
            description="Bounded hold for transient invalid NavPVT motion heading [s].",
        ),
        DeclareLaunchArgument(
            "force_route_tangent_heading",
            default_value="false",
            description="Lift-test only: force route tangent instead of NavPVT motion heading.",
        ),
        DeclareLaunchArgument(
            "trajectory_topic",
            default_value="/fma/source/waypoint",
            description="Transport-neutral waypoint trajectory output topic.",
        ),
        DeclareLaunchArgument(
            "trajectory_enabled",
            default_value="true",
            description="Publish fma_adas_msgs/TrajectoryCommand messages.",
        ),
        DeclareLaunchArgument(
            "trajectory_lookahead_m",
            default_value="12.0",
            description="Forward range used for trajectory polynomial fitting.",
        ),
        DeclareLaunchArgument(
            "min_fit_points",
            default_value="3",
            description="Minimum points required before trusting a curve fit.",
        ),
        DeclareLaunchArgument(
            "cruise_speed_mps",
            default_value="0.5555555556",
            description="TRAJ_FD cruise speed; default is 2 km/h.",
        ),
        DeclareLaunchArgument(
            "course_segment_ranges_json",
            default_value="",
            description=(
                "Optional JSON list overriding course_segment_config.py for "
                "this launch. Empty uses the all-segment-0 default."
            ),
        ),
    ]

    tracker = Node(
        package="gps_waypoint_tracker_ros2",
        executable="gps_waypoint_tracker",
        name="gps_waypoint_tracker",
        output="screen",
        emulate_tty=True,
        additional_env={"PYTHONNOUSERSITE": "1"},
        parameters=[
            {
                "csv_path": csv_path,
                "fix_topic": fix_topic,
                "navpvt_topic": navpvt_topic,
                "enable_plot": ParameterValue(
                    enable_plot,
                    value_type=bool,
                ),
                "dt": ParameterValue(dt, value_type=float),
                "tau": ParameterValue(tau, value_type=float),
                "final_stop_radius_m": ParameterValue(
                    final_stop_radius_m, value_type=float
                ),
                "wheelbase_m": ParameterValue(
                    wheelbase_m, value_type=float
                ),
                "lookahead_min_m": ParameterValue(
                    lookahead_min_m, value_type=float
                ),
                "lookahead_gain_s": ParameterValue(
                    lookahead_gain_s, value_type=float
                ),
                "lookahead_max_m": ParameterValue(
                    lookahead_max_m, value_type=float
                ),
                "speed_filter_alpha": ParameterValue(
                    speed_filter_alpha, value_type=float
                ),
                "rtk_max_horizontal_variance_m2": ParameterValue(
                    rtk_max_horizontal_variance_m2, value_type=float
                ),
                "rtk_navpvt_max_h_acc_mm": ParameterValue(
                    rtk_navpvt_max_h_acc_mm, value_type=float
                ),
                "rtk_navpvt_timeout_sec": ParameterValue(
                    rtk_navpvt_timeout_sec, value_type=float
                ),
                "rtk_ready_hold_sec": ParameterValue(
                    rtk_ready_hold_sec, value_type=float
                ),
                "heading_invalid_hold_sec": ParameterValue(
                    heading_invalid_hold_sec, value_type=float
                ),
                "force_route_tangent_heading": ParameterValue(
                    force_route_tangent_heading, value_type=bool
                ),
                "trajectory_topic": trajectory_topic,
                "trajectory_enabled": ParameterValue(
                    trajectory_enabled, value_type=bool
                ),
                "lookahead_m": ParameterValue(
                    trajectory_lookahead_m, value_type=float
                ),
                "min_fit_points": ParameterValue(
                    min_fit_points, value_type=int
                ),
                "cruise_speed_mps": ParameterValue(
                    cruise_speed_mps, value_type=float
                ),
                "course_segment_ranges_json": ParameterValue(
                    course_segment_ranges_json, value_type=str
                ),
            }
        ],
    )

    csv_logger = Node(
        package="gps_waypoint_tracker_ros2",
        executable="drive_csv_logger",
        name="drive_csv_logger",
        output="screen",
        emulate_tty=True,
        condition=IfCondition(enable_csv_log),
        parameters=[
            {
                "fix_topic": fix_topic,
                "log_directory": log_directory,
                "log_period_sec": ParameterValue(
                    log_period_sec,
                    value_type=float,
                ),
            }
        ],
    )

    visualizer = Node(
        package="gps_waypoint_tracker_ros2",
        executable="waypoint_rviz_visualizer",
        name="waypoint_rviz_visualizer",
        output="screen",
        emulate_tty=True,
        condition=IfCondition(enable_rviz),
        parameters=[
            {
                "csv_path": csv_path,
                "fix_topic": fix_topic,
                "min_waypoint_spacing_m": 2.6,  # Preserve the final 2.69m FUSED interval in RViz.
            }
        ],
    )

    rviz = Node(
        package="rviz2",
        executable="rviz2",
        name="jigu_gps_rviz2",
        output="screen",
        condition=IfCondition(enable_rviz),
        arguments=["-d", rviz_config],
    )

    return LaunchDescription(
        arguments + [tracker, csv_logger, visualizer, rviz]
    )
