#!/usr/bin/env python3
"""ROS 2 node that runs an Isaac Lab walking policy (ONNX) and drives a robot in Isaac Sim.

Subscribes: /joint_states (sensor_msgs/JointState), /imu (sensor_msgs/Imu),
            /odom (nav_msgs/Odometry), /cmd_vel (geometry_msgs/Twist)
Publishes:  /joint_command (sensor_msgs/JointState, position targets by joint name)

Run (ROS 2 Humble):
    source /opt/ros/humble/setup.bash
    python3 walking_policy_node.py --ros-args -p robot:=g1 -p use_sim_time:=true
    python3 walking_policy_node.py --ros-args -p robot:=go2 -p use_sim_time:=true

The settings below come from the training runs' params/env.yaml
(Isaac-Velocity-Flat-G1 and Isaac-Velocity-Flat-UnitreeGo2, Isaac Lab 3.0).
"""

import os
import re

import numpy as np
import onnxruntime as ort
import rclpy
from geometry_msgs.msg import Twist
from nav_msgs.msg import Odometry
from rclpy.node import Node
from sensor_msgs.msg import Imu, JointState

HERE = os.path.dirname(os.path.abspath(__file__))

ROBOTS = {
    "g1": {
        "policy": os.path.join(HERE, "g1", "policies", "policy.onnx"),
        # joint order of the policy's actions and joint observations (Isaac Lab order)
        "joints": [
            "left_hip_pitch_joint", "right_hip_pitch_joint", "torso_joint",
            "left_hip_roll_joint", "right_hip_roll_joint",
            "left_shoulder_pitch_joint", "right_shoulder_pitch_joint",
            "left_hip_yaw_joint", "right_hip_yaw_joint",
            "left_shoulder_roll_joint", "right_shoulder_roll_joint",
            "left_knee_joint", "right_knee_joint",
            "left_shoulder_yaw_joint", "right_shoulder_yaw_joint",
            "left_ankle_pitch_joint", "right_ankle_pitch_joint",
            "left_elbow_pitch_joint", "right_elbow_pitch_joint",
            "left_ankle_roll_joint", "right_ankle_roll_joint",
            "left_elbow_roll_joint", "right_elbow_roll_joint",
            "left_five_joint", "left_three_joint", "left_zero_joint",
            "right_five_joint", "right_three_joint", "right_zero_joint",
            "left_six_joint", "left_four_joint", "left_one_joint",
            "right_six_joint", "right_four_joint", "right_one_joint",
            "left_two_joint", "right_two_joint",
        ],
        # init_state.joint_pos (regex -> rad), first match wins, others are 0
        "default_pose": [
            (r".*_hip_pitch_joint", -0.2),
            (r".*_knee_joint", 0.42),
            (r".*_ankle_pitch_joint", -0.23),
            (r".*_elbow_pitch_joint", 0.87),
            (r"left_shoulder_roll_joint", 0.16),
            (r"right_shoulder_roll_joint", -0.16),
            (r".*_shoulder_pitch_joint", 0.35),
            (r"left_one_joint", 1.0),
            (r"right_one_joint", -1.0),
            (r"left_two_joint", 0.52),
            (r"right_two_joint", -0.52),
        ],
        "action_scale": 0.5,
        # command ranges used in training: (min, max) for vx, vy, wz
        "cmd_limits": [(0.0, 1.0), (-0.5, 0.5), (-1.0, 1.0)],
    },
    "go2": {
        "policy": os.path.join(HERE, "go2", "policies", "policy.onnx"),
        "joints": [
            "FL_hip_joint", "FR_hip_joint", "RL_hip_joint", "RR_hip_joint",
            "FL_thigh_joint", "FR_thigh_joint", "RL_thigh_joint", "RR_thigh_joint",
            "FL_calf_joint", "FR_calf_joint", "RL_calf_joint", "RR_calf_joint",
        ],
        "default_pose": [
            (r".*L_hip_joint", 0.1),
            (r".*R_hip_joint", -0.1),
            (r"F[LR]_thigh_joint", 0.8),
            (r"R[LR]_thigh_joint", 1.0),
            (r".*_calf_joint", -1.5),
        ],
        "action_scale": 0.25,
        "cmd_limits": [(-1.0, 1.0), (-1.0, 1.0), (-1.0, 1.0)],
    },
}

POLICY_DT = 0.02  # s: physics dt 0.005 x decimation 4 = 50 Hz. Set the Isaac Sim stage to 50 frames per second
# (Time Codes Per Second = 50) so that every rendered frame is exactly one policy step.


def quat_to_matrix(x, y, z, w):
    """Rotation matrix (body -> world) from a ROS quaternion (x, y, z, w)."""
    return np.array([
        [1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
        [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
        [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)],
    ])


class WalkingPolicyNode(Node):
    def __init__(self):
        super().__init__("walking_policy")
        robot = self.declare_parameter("robot", "g1").value
        if robot not in ROBOTS:
            raise ValueError(f"robot must be one of {list(ROBOTS)}, got {robot!r}")
        cfg = ROBOTS[robot]
        policy_path = self.declare_parameter("policy_path", cfg["policy"]).value
        # False (default): /odom twist.linear is already in the body frame, which is what the standard
        # Isaac Compute Odometry -> ROS2 Publish Odometry graph publishes (measured against the true pelvis
        # velocity). True: the twist is in the world frame and is rotated into the body frame here.
        self.odom_vel_in_world = self.declare_parameter("odom_velocity_in_world", False).value
        # optional: save every observation and action to this .npz file when the node stops (for debugging)
        self.log_path = self.declare_parameter("log_path", "").value
        self.log = {"t": [], "obs": [], "act": []}

        self.joints = cfg["joints"]
        self.n = len(self.joints)
        self.default = np.array([self._default_for(j, cfg["default_pose"]) for j in self.joints], np.float32)
        self.action_scale = cfg["action_scale"]
        self.cmd_limits = cfg["cmd_limits"]

        self.session = ort.InferenceSession(policy_path, providers=["CPUExecutionProvider"])
        self.in_name = self.session.get_inputs()[0].name
        n_obs = self.session.get_inputs()[0].shape[1]
        n_act = self.session.get_outputs()[0].shape[1]
        if n_obs != 12 + 3 * self.n or n_act != self.n:
            raise RuntimeError(f"policy expects {n_obs} obs / {n_act} actions, config has {self.n} joints")

        self.last_action = np.zeros(self.n, np.float32)
        self.cmd = np.zeros(3, np.float32)
        self.joint_pos = self.joint_vel = None
        self.imu = None
        self.odom = None
        self.index = None  # joint_states index for each policy joint

        self.create_subscription(JointState, "joint_states", self._on_joints, 10)
        self.create_subscription(Imu, "imu", self._on_imu, 10)
        self.create_subscription(Odometry, "odom", self._on_odom, 10)
        self.create_subscription(Twist, "cmd_vel", self._on_cmd, 10)
        self.pub = self.create_publisher(JointState, "joint_command", 10)
        # The policy runs once per new frame: when joint_states, imu and odom all carry the same new
        # sim-time stamp, at least POLICY_DT after the last step. No timer, so no step on stale data.
        self.stamps = {"joints": None, "imu": None, "odom": None}
        self.last_step = None

        self.get_logger().info(f"{robot}: {policy_path} ({n_obs} obs -> {n_act} actions), "
                               f"action scale {self.action_scale}; waiting for joint_states, imu, odom")
        self._ready_logged = False

    @staticmethod
    def _default_for(joint, table):
        for pattern, value in table:
            if re.fullmatch(pattern, joint):
                return value
        return 0.0

    def _on_joints(self, msg):
        if self.index is None:
            missing = [j for j in self.joints if j not in msg.name]
            if missing:
                self.get_logger().error(f"joint_states is missing joints: {missing}", throttle_duration_sec=5.0)
                return
            self.index = [msg.name.index(j) for j in self.joints]
        self.joint_pos = np.array([msg.position[i] for i in self.index], np.float32)
        self.joint_vel = np.array([msg.velocity[i] for i in self.index], np.float32)
        self._new_data("joints", msg.header.stamp)

    def _on_imu(self, msg):
        self.imu = msg
        self._new_data("imu", msg.header.stamp)

    def _on_odom(self, msg):
        self.odom = msg
        self._new_data("odom", msg.header.stamp)

    def _new_data(self, key, stamp):
        self.stamps[key] = stamp.sec + stamp.nanosec * 1e-9
        values = list(self.stamps.values())
        if None in values or max(values) - min(values) > 1e-6:
            return  # wait until all three inputs come from the same frame
        t = values[0]
        if self.last_step is not None and t < self.last_step:
            self.get_logger().warn("sim time went backwards (simulation reset): restarting the policy state")
            self.last_step = None
            self.last_action = np.zeros(self.n, np.float32)
        if self.last_step is None or t - self.last_step >= POLICY_DT - 1e-4:
            self.last_step = t
            self._step(t)

    def _on_cmd(self, msg):
        raw = (msg.linear.x, msg.linear.y, msg.angular.z)
        self.cmd = np.array([np.clip(v, lo, hi) for v, (lo, hi) in zip(raw, self.cmd_limits)], np.float32)

    def _observation(self):
        # orientation of the base from odometry (world frame), used for the body-frame velocity
        q = self.odom.pose.pose.orientation
        r_odom = quat_to_matrix(q.x, q.y, q.z, q.w)
        v = self.odom.twist.twist.linear
        lin_vel = np.array([v.x, v.y, v.z])
        if self.odom_vel_in_world:
            lin_vel = r_odom.T @ lin_vel  # world -> body

        a = self.imu.angular_velocity  # IMU on the root link: already in the body frame
        ang_vel = np.array([a.x, a.y, a.z])

        qi = self.imu.orientation
        gravity = quat_to_matrix(qi.x, qi.y, qi.z, qi.w).T @ np.array([0.0, 0.0, -1.0])

        return np.concatenate([
            lin_vel, ang_vel, gravity, self.cmd,
            self.joint_pos - self.default, self.joint_vel, self.last_action,
        ]).astype(np.float32)[None, :]

    def _step(self, t):
        if not self._ready_logged:
            self.get_logger().info("all inputs received, policy running")
            self._ready_logged = True

        obs = self._observation()
        action = self.session.run(None, {self.in_name: obs})[0][0]
        self.last_action = action.astype(np.float32)
        if self.log_path:
            self.log["t"].append(t)
            self.log["obs"].append(obs[0])
            self.log["act"].append(self.last_action.copy())

        msg = JointState()
        msg.header.stamp.sec = int(t)
        msg.header.stamp.nanosec = min(int(round((t - int(t)) * 1e9)), 999_999_999)
        msg.name = self.joints
        msg.position = (self.default + self.action_scale * self.last_action).astype(float).tolist()
        self.pub.publish(msg)


def main():
    rclpy.init()
    node = WalkingPolicyNode()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        if node.log_path and node.log["obs"]:
            np.savez(node.log_path, t=np.array(node.log["t"]), obs=np.array(node.log["obs"]),
                     act=np.array(node.log["act"]), joints=np.array(node.joints))
            print(f"saved {len(node.log['obs'])} steps to {node.log_path}")
        node.destroy_node()
        rclpy.try_shutdown()


if __name__ == "__main__":
    main()
