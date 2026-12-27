# Isaac ROS with Isaac Sim on a Clearpath Dingo and a Unitree G1

Launch files, RViz layouts and scripts for the Isaac ROS tutorial series on [SPARC Lab](https://www.youtube.com/@SPARCLab07).
Isaac Sim 6.2 + Isaac ROS 3.2 (ROS 2 Humble).

![Nav2 output](output/nav2.gif)

## Setup

```
# clone this repo as your Isaac ROS workspace
git clone https://github.com/sahilrajpurkar03/isaac_ros-dev.git ~/isaac_ros-dev
export ISAAC_ROS_WS=~/isaac_ros-dev

# src/ is not in this repo, clone NVIDIA's isaac_ros_common into it (Isaac ROS 3.2)
mkdir -p ${ISAAC_ROS_WS}/src && cd ${ISAAC_ROS_WS}/src
git clone -b release-3.2 https://github.com/NVIDIA-ISAAC-ROS/isaac_ros_common.git
```

Then follow the tutorials on the [SPARC Lab YouTube channel](https://www.youtube.com/@SPARCLab07).

## Output

**cuVSLAM: visual odometry and sparse 3D map**

![cuVSLAM output](output/cuvslam.gif)

**nvblox: 3D mesh and 2D occupancy grid**

![nvblox output](output/nvblox.gif)

**Nav2: costmaps from nvblox, path planning and autonomous driving to a goal**

![Nav2 output](output/nav2.gif)

**Unitree G1 humanoid: cuVSLAM, nvblox and Nav2 with a walking policy**

*Output coming soon.*
<!-- ![G1 output](output/g1_nav2.gif) -->

## Contents

| Path | What it is |
|---|---|
| `launch/sim_cuvslam.launch.py` | cuVSLAM (stereo) + RViz (`robot:=dingo` or `g1`) |
| `launch/sim_nvblox.launch.py` | cuVSLAM + nvblox + RViz (`robot:=dingo` or `g1`, `rviz_config:=` picks the layout) |
| `launch/sim_nav2.launch.py` | Nav2 with the nvblox costmap (`robot:=dingo` or `g1`) |
| `config/dingo_nav2.yaml`, `config/g1_nav2.yaml` | Nav2 parameters for the Dingo and the G1 |
| `rviz/` | saved RViz layouts |
| `docker/Dockerfile.isaac_ros` | extra packages for the Isaac ROS dev container |
| `joystick_teleop.py` | drive the robot with a joystick (`/cmd_vel`, `robot:=dingo`, `g1` or `go2`) |
| `walking_policy_node.py`, `g1/policies/`, `go2/policies/` | walking policies for the G1 and the Go2 (`robot:=g1` or `go2`) |
| `Dingo.usd`, `G1.usd`, `Go2.usd` | Isaac Sim scenes |
