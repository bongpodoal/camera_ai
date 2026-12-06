from setuptools import setup
from glob import glob
package_name = 'halla_gps_receiver'
setup(name=package_name, version='0.1.0', packages=[package_name],
      data_files=[('share/ament_index/resource_index/packages',['resource/'+package_name]),
                  ('share/'+package_name,['package.xml']),
                  ('share/'+package_name+'/launch',glob('launch/*.launch.py'))],
      install_requires=['setuptools','pyserial'], zip_safe=True,
      maintainer='ROS User', maintainer_email='rosuser@example.com',
      description='NMEA GGA GPS input for Halla ROS2 Humble', license='BSD-3-Clause',
      entry_points={'console_scripts':['gps_receiver = halla_gps_receiver.gps_node:main']})
