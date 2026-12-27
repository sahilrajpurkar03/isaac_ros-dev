#!/usr/bin/env python3
"""Drive the robot in Isaac Sim with a game controller (publishes /cmd_vel).

Run inside the Isaac ROS container. Needs: pip3 install pygame
Pick the robot (sets the speed limits, default dingo):
    python3 joystick_teleop.py                                  # Dingo (wheeled)
    python3 joystick_teleop.py --ros-args -p robot:=g1          # G1 humanoid (walking policy)
    python3 joystick_teleop.py --ros-args -p robot:=go2         # Go2 quadruped (walking policy)
Axes and speeds are ROS parameters, so you can change them without editing the file:
    python3 joystick_teleop.py --ros-args -p linear_axis:=1 -p angular_axis:=3 -p max_linear:=0.5 -p max_angular:=1.0
Find your axis numbers with:  python3 joystick_teleop.py --ros-args -p print_axes:=true

Sticks (let go and the robot stops):
    left stick up/down       forward / backward (linear.x)
    left stick left/right    side step (linear.y), G1 and Go2 only
    right stick left/right   turn (angular.z)
Unplugging the controller also stops the robot.
"""
import os
import threading
import time

# no display and no sound card needed, only the joystick
os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
os.environ.setdefault('SDL_AUDIODRIVER', 'dummy')
# inside Docker, SDL does not auto-detect the controller (no udev database), so point it at the device.
# Change js0 to js1 etc. if you have several controllers: ls /dev/input
os.environ.setdefault('SDL_JOYSTICK_DEVICE', '/dev/input/js0')

import pygame
import rclpy
from geometry_msgs.msg import Twist
from rclpy.node import Node

# speed range (min, max) at full stick for each robot: forward (m/s), side step (m/s), turn (rad/s)
# G1 and Go2: within the command ranges the walking policies were trained with (Isaac Lab, tutorial 18);
# walking_policy_node.py clips the commands to the trained ranges. The G1 was trained forward only.
# G1 forward and turn are half of the trained 1.0, for calmer walking.
ROBOTS = {
    'dingo': {'linear': (-0.5, 0.5), 'lateral': (0.0, 0.0), 'angular': (-1.0, 1.0)},
    'g1':    {'linear': (0.0, 0.5),  'lateral': (-0.5, 0.5), 'angular': (-0.5, 0.5)},
    'go2':   {'linear': (-1.0, 1.0), 'lateral': (-1.0, 1.0), 'angular': (-1.0, 1.0)},
}


class JoystickTeleop(Node):
    def __init__(self):
        super().__init__('joystick_teleop')

        robot = self.declare_parameter('robot', 'dingo').value
        if robot not in ROBOTS:
            self.get_logger().error(f'Unknown robot "{robot}", use one of: {", ".join(ROBOTS)}')
            raise SystemExit(1)
        limits = ROBOTS[robot]
        has_lateral = limits['lateral'] != (0.0, 0.0)

        self.declare_parameter('linear_axis', 1)                            # left stick up/down
        self.declare_parameter('lateral_axis', 0 if has_lateral else -1)    # left stick left/right (-1 = off)
        self.declare_parameter('angular_axis', 3)                           # right stick left/right
        # speeds at full stick; the defaults come from the robot above
        self.declare_parameter('max_linear', limits['linear'][1])           # m/s forward
        self.declare_parameter('min_linear', limits['linear'][0])           # m/s backward (negative, 0 = no backward)
        self.declare_parameter('max_lateral', limits['lateral'][1])         # m/s side step
        self.declare_parameter('max_angular', limits['angular'][1])         # rad/s turn
        self.declare_parameter('deadzone', 0.05)
        self.declare_parameter('print_axes', False)
        self.declare_parameter('rate_hz', 20.0)

        self.linear_axis = self.get_parameter('linear_axis').value
        self.lateral_axis = self.get_parameter('lateral_axis').value
        self.angular_axis = self.get_parameter('angular_axis').value
        self.max_linear = self.get_parameter('max_linear').value
        self.min_linear = self.get_parameter('min_linear').value
        self.max_lateral = self.get_parameter('max_lateral').value
        self.max_angular = self.get_parameter('max_angular').value
        self.deadzone = self.get_parameter('deadzone').value
        self.print_axes = self.get_parameter('print_axes').value
        self.period = 1.0 / self.get_parameter('rate_hz').value

        self.pub = self.create_publisher(Twist, '/cmd_vel', 10)

        pygame.init()
        pygame.joystick.init()
        if pygame.joystick.get_count() == 0:
            self.get_logger().error(
                'No joystick found. Connect it, and check that the container can see it: ls /dev/input')
            raise SystemExit(1)

        self.joystick = pygame.joystick.Joystick(0)
        self.joystick.init()
        self.get_logger().info(
            f'Joystick: {self.joystick.get_name()} ({self.joystick.get_numaxes()} axes). Robot {robot}: '
            f'forward {self.min_linear}..{self.max_linear} m/s, side step +-{self.max_lateral} m/s, '
            f'turn +-{self.max_angular} rad/s. Axes: linear {self.linear_axis}, '
            f'lateral {self.lateral_axis}, angular {self.angular_axis}')

        self.running = True
        self.thread = threading.Thread(target=self.loop, daemon=True)
        self.thread.start()

    def axis(self, i):
        """Stick value -1..1, flipped so up / left are positive (pygame gives them as negative), deadzone applied."""
        if i < 0 or i >= self.joystick.get_numaxes():
            return 0.0
        value = -self.joystick.get_axis(i)
        return 0.0 if abs(value) < self.deadzone else value

    def loop(self):
        while self.running:
            pygame.event.pump()

            if self.print_axes:
                axes = [round(self.joystick.get_axis(i), 2) for i in range(self.joystick.get_numaxes())]
                print(f'axes: {axes}', end='\r', flush=True)
                time.sleep(self.period)
                continue

            msg = Twist()
            if pygame.joystick.get_count() > 0:  # controller unplugged: keep sending zero, the robot stops
                forward = self.axis(self.linear_axis)
                msg.linear.x = forward * (self.max_linear if forward > 0 else -self.min_linear)
                msg.linear.y = self.axis(self.lateral_axis) * self.max_lateral   # stick left = step left
                msg.angular.z = self.axis(self.angular_axis) * self.max_angular  # stick left = turn left
            self.pub.publish(msg)
            time.sleep(self.period)

    def stop(self):
        self.running = False
        self.thread.join(timeout=1.0)
        self.pub.publish(Twist())  # zero velocity so the robot stops
        pygame.quit()


def main():
    rclpy.init()
    node = JoystickTeleop()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.stop()
        node.destroy_node()
        rclpy.try_shutdown()


if __name__ == '__main__':
    main()
