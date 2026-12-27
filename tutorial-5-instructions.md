# Tutorial 5: G1 humanoid

**System:** Isaac ROS 3.2, Ubuntu 22.04, NVIDIA driver 580

## Step 0: Rebuild and test the teleop

Rebuild the docker, as we need to install onnxruntime:

```bash
docker build -f ${ISAAC_ROS_WS}/docker/Dockerfile.isaac_ros --network host --build-arg BASE_IMAGE=ros2_humble-image -t isaac_ros_dev-x86_64 ${ISAAC_ROS_WS}/docker
```

Make sure that the joystick is connected.

Open Isaac Sim with `G1.usd`, do not press **Play** yet (the G1 falls without the walking policy).

Container terminal 1: the walking policy

```bash
cd ${ISAAC_ROS_WS}/src/isaac_ros_common
./scripts/run_dev.sh -b -d ${ISAAC_ROS_WS}

python3 walking_policy_node.py --ros-args -p robot:=g1 -p use_sim_time:=true
```

Container terminal 2: the joystick

```bash
cd ${ISAAC_ROS_WS}/src/isaac_ros_common
./scripts/run_dev.sh -b -d ${ISAAC_ROS_WS}

python3 joystick_teleop.py --ros-args -p robot:=g1
```

Isaac Sim: press **Play**, the G1 stands. Drive it with the joystick.

## Step 1: Camera and TF (only for a different robot)

If you are using a different robot, do this step. Otherwise just use `G1.usd`, it is already set up.

Add the camera to the robot link (head link for the G1), reference video: https://youtu.be/yuV8AYAeW_c?si=6uxUUpDQ7dhJEIQU

Add the TF from the base link (or whatever the main link of your robot is) to the camera, reference video: https://youtu.be/cOP6DNNfB8A?si=nkZ2qiM3dFxs6FRH

## Step 2: Test the mapping and create a map

Keep the walking policy and the joystick from Step 0 running, the G1 should be standing.

Container terminal 3: cuVSLAM + nvblox + RViz

```bash
cd ${ISAAC_ROS_WS}/src/isaac_ros_common
./scripts/run_dev.sh -b -d ${ISAAC_ROS_WS}

ros2 launch launch/sim_nvblox.launch.py robot:=g1 rviz_config:=sim_nvblox_nav2.rviz
```

Drive the G1 around with the joystick to create the map.

## Step 3: Run Nav2

Container terminal 2: stop the joystick with **Ctrl+C**, then start Nav2

```bash
ros2 launch launch/sim_nav2.launch.py robot:=g1
```

In RViz, click **2D Goal Pose** and set the goal on the map. The G1 walks to the goal.

## Debug: Run only cuVSLAM

To check only the cuVSLAM path, keep the walking policy and the joystick from Step 0 running. Stop `sim_nvblox.launch.py` first, it already starts cuVSLAM.

Container terminal 3: cuVSLAM + RViz

```bash
cd ${ISAAC_ROS_WS}/src/isaac_ros_common
./scripts/run_dev.sh -b -d ${ISAAC_ROS_WS}

ros2 launch launch/sim_cuvslam.launch.py robot:=g1
```
