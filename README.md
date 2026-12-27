# Isaac ROS with Isaac Sim: Dingo, G1 and Go2

Launch files, RViz layouts and scripts for the Isaac ROS tutorial series on [SPARC Lab](https://www.youtube.com/@SPARCLab07).
Isaac Sim 6.2 + Isaac ROS 3.2 (ROS 2 Humble).

<table>
  <tr>
    <td><img src="output/dingo_nav2_v4.gif" alt="Clearpath Dingo Nav2" width="100%"></td>
  </tr>
  <tr>
    <td><img src="output/g1_nav2_v3.gif" alt="Unitree G1 Nav2" width="100%"></td>
  </tr>
  <tr>
    <td align="center"><b>Unitree Go2</b>: <i>coming soon</i><!-- <img src="output/go2_nav2.gif" alt="Unitree Go2 Nav2" width="100%"> --></td>
  </tr>
</table>

## Setup

```bash
# clone this repo as your Isaac ROS workspace
git clone https://github.com/sahilrajpurkar03/isaac_ros-dev.git ~/isaac_ros-dev
export ISAAC_ROS_WS=~/isaac_ros-dev

# src/ is not in this repo, clone NVIDIA's isaac_ros_common into it (Isaac ROS 3.2)
mkdir -p ${ISAAC_ROS_WS}/src && cd ${ISAAC_ROS_WS}/src
git clone -b release-3.2 https://github.com/NVIDIA-ISAAC-ROS/isaac_ros_common.git
```

Then follow the tutorials on the [SPARC Lab YouTube channel](https://www.youtube.com/@SPARCLab07).

## Output

Open the Isaac ROS dev container (in every new terminal):

```bash
cd ${ISAAC_ROS_WS}/src/isaac_ros_common
./scripts/run_dev.sh -b -d ${ISAAC_ROS_WS}
```

Then run the commands below inside the container, with the scene playing in Isaac Sim.

### cuVSLAM: visual odometry and sparse 3D map

```bash
ros2 launch launch/sim_cuvslam.launch.py robot:=dingo  # change robot with 'g1' or 'go2'
```

<table>
  <tr>
    <td><img src="output/dingo_cuvslam_v4.gif" alt="Clearpath Dingo cuVSLAM" width="100%"></td>
  </tr>
  <tr>
    <td><img src="output/g1_cuvslam_v3.gif" alt="Unitree G1 cuVSLAM" width="100%"></td>
  </tr>
  <tr>
    <td align="center"><b>Unitree Go2</b>: <i>coming soon</i><!-- <img src="output/go2_cuvslam.gif" alt="Unitree Go2 cuVSLAM" width="100%"> --></td>
  </tr>
</table>

### nvblox: 3D mesh and 2D occupancy grid

```bash
ros2 launch launch/sim_nvblox.launch.py robot:=dingo  # change robot with 'g1' or 'go2'
```

<table>
  <tr>
    <td><img src="output/dingo_nvblox_v4.gif" alt="Clearpath Dingo nvblox" width="100%"></td>
  </tr>
  <tr>
    <td><img src="output/g1_nvblox_v3.gif" alt="Unitree G1 nvblox" width="100%"></td>
  </tr>
  <tr>
    <td align="center"><b>Unitree Go2</b>: <i>coming soon</i><!-- <img src="output/go2_nvblox.gif" alt="Unitree Go2 nvblox" width="100%"> --></td>
  </tr>
</table>

### Nav2: path planning and autonomous navigation to a goal

```bash
# terminal 1: cuVSLAM + nvblox + RViz
ros2 launch launch/sim_nvblox.launch.py robot:=dingo rviz_config:=sim_nvblox_nav2.rviz  # change robot with 'g1' or 'go2'

# terminal 2: Nav2
ros2 launch launch/sim_nav2.launch.py robot:=dingo  # change robot with 'g1' or 'go2'
```

<table>
  <tr>
    <td><img src="output/dingo_nav2_v4.gif" alt="Clearpath Dingo Nav2" width="100%"></td>
  </tr>
  <tr>
    <td><img src="output/g1_nav2_v3.gif" alt="Unitree G1 Nav2" width="100%"></td>
  </tr>
  <tr>
    <td align="center"><b>Unitree Go2</b>: <i>coming soon</i><!-- <img src="output/go2_nav2.gif" alt="Unitree Go2 Nav2" width="100%"> --></td>
  </tr>
</table>

## Contents

| Path | What it is |
|---|---|
| `launch/sim_cuvslam.launch.py` | cuVSLAM (stereo) + RViz (`robot:=dingo`, `g1` or `go2`) |
| `launch/sim_nvblox.launch.py` | cuVSLAM + nvblox + RViz (`robot:=dingo`, `g1` or `go2`, `rviz_config:=` picks the layout) |
| `launch/sim_nav2.launch.py` | Nav2 with the nvblox costmap (`robot:=dingo`, `g1` or `go2`) |
| `config/dingo_nav2.yaml`, `config/g1_nav2.yaml`, `config/go2_nav2.yaml` | Nav2 parameters for the Dingo, the G1 and the Go2 |
| `rviz/` | saved RViz layouts |
| `docker/Dockerfile.isaac_ros` | extra packages for the Isaac ROS dev container |
| `joystick_teleop.py` | drive the robot with a joystick (`/cmd_vel`, `robot:=dingo`, `g1` or `go2`) |
| `walking_policy_node.py`, `g1/policies/`, `go2/policies/` | walking policies for the G1 and the Go2 (`robot:=g1` or `go2`) |
| `go2/mount/go2_d455_mount.stl` | D455 mount for the Go2 head (mm), already in `Go2.usd` |
| `Dingo.usd`, `G1.usd`, `Go2.usd` | Isaac Sim scenes |
