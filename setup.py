from setuptools import setup
from glob import glob
import os

package_name = 'reachy_mini_ros2'

setup(
    name=package_name,
    version='1.0.0',
    packages=[package_name],
    data_files=[
        ('share/ament_index/resource_index/packages',
            ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
        (os.path.join('share', package_name, 'launch'), glob('launch/*.launch.py')),
        (os.path.join('share', package_name, 'config'), glob('config/*.yaml')),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='Reachy Mini ROS2 Developer',
    maintainer_email='dev@example.com',
    description='ROS2 wrapper for Reachy Mini SDK',
    license='Apache-2.0',
    tests_require=['pytest'],
    entry_points={
        'console_scripts': [
            'reachy_mini_node = reachy_mini_ros2.reachy_mini_bridge:main',
        ],
    },
)
