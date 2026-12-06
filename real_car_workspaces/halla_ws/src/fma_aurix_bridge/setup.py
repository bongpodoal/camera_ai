import os
from glob import glob

from setuptools import find_packages, setup


package_name = "fma_aurix_bridge"


setup(
    name=package_name,
    version="1.0.0",
    packages=find_packages(exclude=("test",)),
    data_files=[
        (
            "share/ament_index/resource_index/packages",
            ["resource/" + package_name],
        ),
        ("share/" + package_name, ["package.xml", "README.md"]),
        (os.path.join("share", package_name, "config"), glob("config/*.yaml")),
        (os.path.join("share", package_name, "launch"), glob("launch/*.launch.py")),
    ],
    install_requires=["setuptools"],
    zip_safe=True,
    maintainer="2026 FMA team",
    maintainer_email="fma@example.com",
    description="Fail-closed ROS 2 SocketCAN bridge for the GPS-driving subset of the TC275 eight-input ADAS contract",
    license="Apache-2.0",
    entry_points={
        "console_scripts": [
            "aurix_bridge_node = fma_aurix_bridge.bridge_node:main",
        ],
    },
)
