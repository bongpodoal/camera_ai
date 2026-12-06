import os
from glob import glob

from setuptools import find_packages, setup


package_name = "fma_adas_producers"


setup(
    name=package_name,
    version="1.0.0",
    packages=find_packages(exclude=["test"]),
    data_files=[
        (
            "share/ament_index/resource_index/packages",
            ["resource/" + package_name],
        ),
        ("share/" + package_name, ["package.xml", "README.md"]),
        (
            os.path.join("share", package_name, "config"),
            glob("config/*.yaml"),
        ),
    ],
    install_requires=["setuptools"],
    zip_safe=True,
    maintainer="2026 FMA team",
    maintainer_email="fma@example.com",
    description="Safety adapters and sensor constraints for FMA AURIX ROS2",
    license="Apache-2.0",
    tests_require=["pytest"],
    entry_points={
        "console_scripts": [
            "trajectory_adapter = "
            "fma_adas_producers.trajectory_adapter:main",
            "mrm_lidar_aggregator = "
            "fma_adas_producers.mrm_lidar_aggregator:main",
            "traffic_constraint = "
            "fma_adas_producers.traffic_constraint:main",
        ],
    },
)
