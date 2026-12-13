"""Check the live ROS 2 pose stream against the stand's mechanical model."""

import math
from statistics import mean
from time import monotonic

import rclpy
from geometry_msgs.msg import PoseStamped
from rclpy.node import Node


def check(samples):
    if len(samples) < 80:
        raise SystemExit(f'Expected at least 80 poses within 30 seconds, received {len(samples)}')
    stamps = [s.header.stamp.sec * 10**9 + s.header.stamp.nanosec for s in samples]
    if any(current <= previous for previous, current in zip(stamps, stamps[1:])):
        raise SystemExit('Gazebo timestamps did not increase strictly')
    if any(s.header.frame_id != 'uav_stand' for s in samples):
        raise SystemExit(f'Unexpected pose frames: {sorted({s.header.frame_id for s in samples})}')
    positions = [s.pose.position for s in samples]
    if not all(abs(p.x) <= 1e-5 and abs(p.y) <= 1e-5 for p in positions):
        raise SystemExit('Airframe left the vertical guide')
    heights = [p.z for p in positions]
    if not all(math.isfinite(z) and 0.3 <= z <= 1.1 for z in heights):
        raise SystemExit('Height left the range of the stand')
    travel = max(heights) - min(heights)
    if travel < 0.02:
        raise SystemExit(f'Expected visible vertical travel, measured {travel:.4f} m')
    # The 1 kg mass stretches the 40 N/m spring by 9.81/40 m.
    equilibrium = 0.9 - 9.81 / 40.0
    settled = mean(heights[-10:])
    if abs(settled - equilibrium) > 0.01:
        raise SystemExit(f'Settled height {settled:.4f} m differs from {equilibrium:.4f} m')
    print(f'PASS: {len(samples)} stamped poses, {travel:.4f} m observed travel, '
          f'{settled:.4f} m settled height (theory {equilibrium:.4f} m)')


def main():
    rclpy.init()
    node = Node('stand_check')
    samples = []
    node.create_subscription(PoseStamped, '/uav_lab/airframe_pose', samples.append, 10)
    try:
        deadline = monotonic() + 30
        while len(samples) < 80 and monotonic() < deadline:
            rclpy.spin_once(node, timeout_sec=0.2)
        check(samples)
    finally:
        node.destroy_node()
        rclpy.try_shutdown()


if __name__ == '__main__':
    main()
