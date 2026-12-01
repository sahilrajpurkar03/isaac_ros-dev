# Tutorial 4: Nav2 with nvblox

**System:** Isaac ROS 3.2, Ubuntu 22.04, NVIDIA driver 580

## Before you start: files from the description

Use the prepared files from the description (same setup as tutorial 3; Nav2 is already installed in the container with nvblox).

| File | Put it in | What it is |
|---|---|---|
| `sim_nvblox.launch.py` | `${ISAAC_ROS_WS}/launch/` | cuVSLAM + nvblox + RViz, updated: it can now load a different RViz layout |
| `sim_nav2.launch.py` | `${ISAAC_ROS_WS}/launch/` | starts Nav2 with our parameters |
| `dingo_nav2.yaml` | `${ISAAC_ROS_WS}/config/` | Nav2 parameters for the Dingo: costmaps from nvblox, planner, controller |
| `sim_nvblox_nav2.rviz` | `${ISAAC_ROS_WS}/rviz/` | RViz layout with the 3D map, 2D grid, costmaps and planned path |
| `joystick_teleop.py` | `${ISAAC_ROS_WS}/` | from tutorial 2 |
| `Dockerfile.isaac_ros` | `${ISAAC_ROS_WS}/docker/` | from tutorial 3 |

## Step 1: Robot and environment

Open Isaac Sim, then open `Dingo.usd`:

```bash
cd isaac-sim/
./isaac-sim.sh
```

You can use your own robot, sensor, and environment. To create them, follow this tutorial series for drive control: https://www.youtube.com/playlist?list=PLCe6HvrhF6BA and sensors: https://www.youtube.com/playlist?list=PLcBTuH4qROPU
The environment and robot I used in this tutorial are attached in the description.

Connect the controller, then press **Play** in Isaac Sim.

> The controller must be connected **before** the container starts, otherwise the container does not see it.

## Step 2: Run the nvblox launch

Open a new terminal and enter the container (from tutorial 1):

```bash
cd ${ISAAC_ROS_WS}/src/isaac_ros_common
./scripts/run_dev.sh -b -d ${ISAAC_ROS_WS}
```

In the container, start cuVSLAM, nvblox and RViz, this time with the Nav2 RViz layout:

```bash
ros2 launch /workspaces/isaac_ros-dev/launch/sim_nvblox.launch.py rviz_config:=sim_nvblox_nav2.rviz
```

**Expected result:** RViz opens with the Nav2 layout (Fixed Frame is `map`). The costmap displays show a warning until Nav2 is started in Step 4; this is normal.

## Step 3: Build the map with the joystick

Open a new terminal and enter the same container:

```bash
cd ${ISAAC_ROS_WS}/src/isaac_ros_common
./scripts/run_dev.sh -b -d ${ISAAC_ROS_WS}
```

```bash
cd /workspaces/isaac_ros-dev
python3 joystick_teleop.py
```

Drive the robot slowly through the area where you want to navigate, and watch the 3D map and the 2D grid grow in RViz. Nav2 can only plan through the area that is mapped.

When the map is ready, stop the joystick with **Ctrl+C** (the robot stops).

> **Important:** the joystick and Nav2 both publish `/cmd_vel`, so never run them at the same time.

## Step 4: Run Nav2

In the same container terminal, start Nav2:

```bash
ros2 launch /workspaces/isaac_ros-dev/launch/sim_nav2.launch.py
```

**Expected result:** the costmaps appear in RViz: obstacles in pink with a blue band around them (the cost goes down with the distance to the obstacle).

## Step 5: Result

In RViz, click **2D Goal Pose** in the top bar, then click and drag in the map to set the goal position and direction.

The robot plans the path (shown in RViz) around the obstacles and drives to the goal.

## Using your own robot or topics

If you use your own robot, change the lines marked `CHANGE` and `TUNE` in `dingo_nav2.yaml`:

1. **CHANGE** `robot_base_frame` and the local costmap `global_frame`: the names of your robot base frame and odometry frame.
2. **TUNE** `footprint`: the outline of your robot in meters around `base_link` (x forward, y left), the same in both costmaps.
3. **TUNE** `vx_max`, `wz_max` and the `velocity_smoother` limits: the max speed of your robot.
4. **TUNE** `inflation_radius` and `cost_scaling_factor`: how far from obstacles the robot stays.

The costmaps read the nvblox 2D slice `/nvblox_node/static_map_slice`, so obstacles must be inside the `esdf_slice` height band in `sim_nvblox.launch.py` (tutorial 3).
