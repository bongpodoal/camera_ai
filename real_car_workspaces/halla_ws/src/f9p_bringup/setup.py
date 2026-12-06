import os
from glob import glob
from setuptools import find_packages, setup

package_name = 'f9p_bringup'

setup(
    name=package_name,
    version='0.0.0',
    packages=find_packages(exclude=['test']),
    data_files=[
        ('share/ament_index/resource_index/packages',
            ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
        (os.path.join('share', package_name, 'launch'), glob(os.path.join('launch', '*launch.[pxy][yma]*'))),
        (os.path.join('share', package_name, 'config'), glob(os.path.join('config', '*.yaml'))),
        (os.path.join('share', package_name, 'config'), glob(os.path.join('config', '*.rviz'))),
        (os.path.join('share', package_name, 'config'), glob(os.path.join('config', '*.json'))),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='kim',
    maintainer_email='kim@todo.todo',
    description='u-blox ZED-F9P GPS bringup with optional NTRIP RTK corrections',
    license='Apache-2.0',
    extras_require={
        'test': [
            'pytest',
        ],
    },
    entry_points={
        'console_scripts': [
            'gps_to_odom = f9p_bringup.gps_to_odom:main',
            'nmea_gps_bridge = f9p_bringup.nmea_gps_bridge:main',
            'ntrip_rtcm_bridge = f9p_bringup.ntrip_rtcm_bridge:main',
            'satellite_map_anchor = f9p_bringup.satellite_map_anchor:main',
            'rviz_destination_gate = f9p_bringup.rviz_destination_gate:main',
        ],
    },
)
