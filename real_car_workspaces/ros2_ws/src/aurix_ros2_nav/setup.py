import os
from glob import glob
from setuptools import find_packages, setup

package_name = 'aurix_ros2_nav'

setup(
    name=package_name,
    version='0.0.0',
    packages=find_packages(exclude=['test']),
    data_files=[
        ('share/ament_index/resource_index/packages',
            ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
        (os.path.join('share', package_name, 'launch'),
            glob(os.path.join('launch', '*.launch.py'))),
        (os.path.join('share', package_name, 'config'),
            glob(os.path.join('config', '*'))),
        (os.path.join('share', package_name, 'rviz'),
            glob(os.path.join('rviz', '*.rviz'))),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='kyeongseo',
    maintainer_email='kyeongseo@todo.todo',
    description='AURIX mecanum robot ROS2 navigation package',
    license='MIT',
    extras_require={
        'test': [
            'pytest',
        ],
    },
    entry_points={
        'console_scripts': [
            'aurix_nav_controller = aurix_ros2_nav.aurix_nav_controller:main',
            'current_pose_marker = aurix_ros2_nav.current_pose_marker:main',
            'drive_integration_node = aurix_ros2_nav.drive_integration_node:main',
            'route_phase_manager = aurix_ros2_nav.route_phase_manager:main',
            'set_initial_pose = aurix_ros2_nav.set_initial_pose:main',
            'traffic_lidar_launcher = aurix_ros2_nav.traffic_lidar_launcher:main',
            'waypoint_nav = aurix_ros2_nav.waypoint_nav:main',
           'goal_pose_bridge = aurix_ros2_nav.goal_pose_bridge:main',
        ],
    },
)
