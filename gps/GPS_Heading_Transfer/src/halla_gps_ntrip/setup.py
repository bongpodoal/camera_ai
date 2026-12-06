from setuptools import setup
from glob import glob
name = 'halla_gps_ntrip'
setup(name=name, version='0.1.0', packages=[name],
      data_files=[('share/ament_index/resource_index/packages', ['resource/'+name]),
                  ('share/'+name, ['package.xml']),
                  ('share/'+name+'/launch', glob('launch/*.launch.py'))],
      install_requires=['setuptools', 'pyserial'], zip_safe=True,
      maintainer='Halla ROS2', maintainer_email='rosuser@example.com',
      description='Single serial GPS GGA receiver with NTRIP RTCM injection',
      license='BSD-3-Clause',
      entry_points={'console_scripts': ['gps_ntrip = halla_gps_ntrip.gps_ntrip_node:main']})
