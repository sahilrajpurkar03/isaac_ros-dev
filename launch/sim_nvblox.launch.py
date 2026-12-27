# nvblox on the Isaac Sim depth camera, with cuVSLAM as the pose source (Isaac ROS 3.2, ROS 2 Humble).
# Lines marked CHANGE are the ones to edit for your own robot, camera topics and frame names.
# Lines marked TUNE depend on the robot size and the camera mounting.
# Pick the robot with: robot:=dingo (default), g1 or go2
import os

import launch
from ament_index_python.packages import get_package_share_directory
from launch.actions import DeclareLaunchArgument, OpaqueFunction
from launch.substitutions import LaunchConfiguration, PathJoinSubstitution
from launch_ros.actions import ComposableNodeContainer, Node
from launch_ros.descriptions import ComposableNode

# CHANGE: add your robot here
#   base_frame: the robot link the cameras are attached to in TF
#   slice_*: TUNE: height band (m) that becomes the 2D map slice, measured from base_frame at launch
#            (cuVSLAM starts the odom frame at base_frame, so the floor is at minus the base_frame height)
ROBOTS = {
    # Dingo: base_link is a few cm above the floor
    'dingo': {'base_frame': 'base_link', 'slice_height': 0.1, 'slice_min': 0.05, 'slice_max': 0.4},
    # G1: pelvis is about 0.75 m above the floor when standing (cuVSLAM starts here) but about 0.09 m lower
    # when walking, so the floor shows up near -0.66; the band starts about 0.2 m above it. Head about 0.55 m above the pelvis.
    'g1':    {'base_frame': 'pelvis', 'slice_height': -0.45, 'slice_min': -0.45, 'slice_max': 0.55},
    # Go2: base is about 0.39 m above the floor; the band starts about 0.15 m above the floor and ends just above the camera
    'go2':   {'base_frame': 'base', 'slice_height': -0.24, 'slice_min': -0.24, 'slice_max': 0.15},
}


def launch_setup(context):
    robot = ROBOTS[LaunchConfiguration('robot').perform(context)]

    # NVIDIA's default nvblox parameters (installed with the package); our own settings are added below
    nvblox_base = os.path.join(
        get_package_share_directory('nvblox_examples_bringup'), 'config', 'nvblox', 'nvblox_base.yaml')

    # cuVSLAM: visual odometry only (as in NVIDIA's nvblox examples), publishes odom > base_frame
    visual_slam_node = ComposableNode(
        name='visual_slam_node',
        package='isaac_ros_visual_slam',
        plugin='nvidia::isaac_ros::visual_slam::VisualSlamNode',
        parameters=[{
            'use_sim_time': True,
            'num_cameras': 2,
            'rectified_images': True,
            'image_qos': 'DEFAULT',   # reliable delivery from Isaac Sim; the default (SENSOR_DATA) drops images and causes drift
            'enable_imu_fusion': False,
            'enable_localization_n_mapping': False,
            'enable_ground_constraint_in_odometry': True,
            'base_frame': robot['base_frame'],   # from the ROBOTS table above
            'odom_frame': 'odom',        # CHANGE: your odometry frame
            'map_frame': 'map',
            'camera_optical_frames': ['left_camera', 'right_camera'],   # CHANGE: the frame_id of your left and right camera images
            # cuVSLAM is now the source of odom > base_frame (switch the simulator's own odom > base_frame publisher off)
            'publish_odom_to_base_tf': True,
            'publish_map_to_odom_tf': False,
            # TUNE: how many poses the path in RViz keeps; older poses are dropped, so a small value makes the path vanish behind the robot
            'path_max_size': 3000,
        }],
        # CHANGE: the right-hand side of each line is YOUR topic name (ros2 topic list)
        remappings=[
            ('visual_slam/image_0', '/left/rgb'),
            ('visual_slam/camera_info_0', '/left/camera_info'),
            ('visual_slam/image_1', '/right/rgb'),
            ('visual_slam/camera_info_1', '/right/camera_info'),
        ])

    nvblox_node = ComposableNode(
        name='nvblox_node',
        package='nvblox_ros',
        plugin='nvblox::NvbloxNode',
        parameters=[
            nvblox_base,
            {
                'use_sim_time': True,
                'num_cameras': 1,
                'use_lidar': False,
                # NVIDIA's defaults are base_link; without the right frame nvblox publishes no mesh
                'pose_frame': robot['base_frame'],
                'map_clearing_frame_id': robot['base_frame'],
                'esdf_slice_bounds_visualization_attachment_frame_id': robot['base_frame'],
                'workspace_height_bounds_visualization_attachment_frame_id': robot['base_frame'],
                'input_qos': 'DEFAULT',   # NVIDIA's Isaac Sim setting: reliable delivery from Isaac Sim
                # TUNE: NVIDIA's default (7.0) deletes the map farther than 7 m from the robot; -1.0 keeps the whole map (uses more GPU memory)
                'map_clearing_radius_m': -1.0,
                # TUNE: rates must be set at startup, they are ignored when changed at runtime. 0.0 switches the job off.
                'clear_map_outside_radius_rate_hz': 0.0,   # no clearing of far-away blocks
                'decay_tsdf_rate_hz': 0.0,                 # default 5.0 would decay and delete parts of the map you are not looking at
                # TUNE: NVIDIA's defaults hide voxels beyond 7 m (and above 2 m) from the robot in the visualization
                'layer_visualization_exclusion_radius_m': 100.0,
                'layer_visualization_exclusion_height_m': 100.0,
                # height band that becomes the 2D costmap slice (from the ROBOTS table above)
                'static_mapper.esdf_slice_height': robot['slice_height'],
                'static_mapper.esdf_slice_min_height': robot['slice_min'],
                'static_mapper.esdf_slice_max_height': robot['slice_max'],
            },
        ],
        # CHANGE: the right-hand side of each line is YOUR depth and color topic (ros2 topic list)
        remappings=[
            ('camera_0/depth/image', '/left/depth'),
            ('camera_0/depth/camera_info', '/left/camera_info'),
            ('camera_0/color/image', '/left/rgb'),
            ('camera_0/color/camera_info', '/left/camera_info'),
        ])

    container = ComposableNodeContainer(
        name='nvblox_container',
        namespace='',
        package='rclcpp_components',
        executable='component_container_isolated',
        composable_node_descriptions=[visual_slam_node, nvblox_node],
        output='screen')

    # RViz with a saved layout from the rviz folder next to the launch folder (<workspace>/rviz/)
    # default sim_nvblox.rviz (tutorial 3); tutorial 4 (Nav2) uses: rviz_config:=sim_nvblox_nav2.rviz
    rviz_dir = os.path.normpath(os.path.join(os.path.dirname(os.path.realpath(__file__)), '..', 'rviz'))
    rviz = Node(
        package='rviz2',
        executable='rviz2',
        arguments=['-d', PathJoinSubstitution([rviz_dir, LaunchConfiguration('rviz_config')])],
        parameters=[{'use_sim_time': True}],
        # The nvblox mesh display crashes RViz without this (RViz no longer ships the shader it asks for)
        additional_env={'ISAAC_ROS_NVBLOX_PLUGIN_FORCE_FALLBACK_MATERIAL': '1'},
        output='screen')

    return [container, rviz]


def generate_launch_description():
    return launch.LaunchDescription([
        DeclareLaunchArgument('robot', default_value='dingo', choices=list(ROBOTS)),
        DeclareLaunchArgument('rviz_config', default_value='sim_nvblox.rviz'),
        OpaqueFunction(function=launch_setup),
    ])
