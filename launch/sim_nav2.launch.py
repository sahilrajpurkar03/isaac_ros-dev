# Nav2 on the nvblox costmap for the Dingo in Isaac Sim (Isaac ROS 3.2, ROS 2 Humble).
# Run sim_nvblox.launch.py first (cuVSLAM + nvblox + RViz), then this file in a second terminal.
# The robot parameters are in config/dingo_nav2.yaml (lines marked CHANGE and TUNE).
# Do not run joystick_teleop.py at the same time: it also publishes /cmd_vel.
import os

import launch
from ament_index_python.packages import get_package_share_directory
from launch.actions import IncludeLaunchDescription
from launch.launch_description_sources import PythonLaunchDescriptionSource


def generate_launch_description():
    # our Nav2 parameters: <workspace>/config/dingo_nav2.yaml (the config folder next to the launch folder)
    params_file = os.path.normpath(
        os.path.join(os.path.dirname(os.path.realpath(__file__)), '..', 'config', 'dingo_nav2.yaml'))

    # NVIDIA's standard Nav2 bringup (planner, controller, behaviors, BT navigator, velocity smoother)
    nav2 = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(get_package_share_directory('nav2_bringup'), 'launch', 'navigation_launch.py')),
        launch_arguments={
            'use_sim_time': 'True',
            'params_file': params_file,
            'autostart': 'True',
        }.items())

    return launch.LaunchDescription([nav2])
