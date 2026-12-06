from setuptools import setup
import os
from glob import glob

package_name = 'gps_waypoint_ngii_stanley'

setup(
    name=package_name,
    version='1.0.0',
    packages=[package_name],
    data_files=[
        (
            'share/ament_index/resource_index/packages',
            ['resource/' + package_name]
        ),
        (
            'share/' + package_name,
            ['package.xml']
        ),
        (
            os.path.join('share', package_name, 'launch'),
            glob('launch/*.launch.py')
        ),
    ],
    install_requires=[
    'setuptools',
    'pyserial',
    ],
    zip_safe=True,
    maintainer='sonbomin',
    maintainer_email='sonbomin@example.com',
    description='NGII NTRIP GPS and Stanley waypoint tracking package',
    license='Apache-2.0',
    tests_require=['pytest'],
    entry_points={
        'console_scripts': [
            'ngii_ntrip_gps_node = gps_waypoint_ngii_stanley.ngii_ntrip_gps_node:main',
            'stanley_waypoint_node = gps_waypoint_ngii_stanley.stanley_waypoint_node:main',
            'aurix_can_command_node = gps_waypoint_ngii_stanley.aurix_can_command_node:main',
        ],
    },
)
