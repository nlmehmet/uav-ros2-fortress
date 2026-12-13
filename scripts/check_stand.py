"""Check the live ROS 2 pose stream against the stand's mechanical model."""

import argparse
from pathlib import Path
from time import monotonic

import rclpy
from geometry_msgs.msg import PoseStamped
from rclpy.node import Node

from stand_trace import Pose, SAMPLE_COUNT, evaluate, write_trace


def record(message):
    stamp = message.header.stamp
    position = message.pose.position
    return Pose(stamp.sec * 10**9 + stamp.nanosec, message.header.frame_id,
                position.x, position.y, position.z)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--record', type=Path, help='Write the observed poses to CSV')
    args, _ = parser.parse_known_args()
    rclpy.init()
    node = Node('stand_check')
    samples = []
    node.create_subscription(PoseStamped, '/uav_lab/airframe_pose', samples.append, 10)
    try:
        deadline = monotonic() + 30
        while len(samples) < SAMPLE_COUNT and monotonic() < deadline:
            rclpy.spin_once(node, timeout_sec=0.2)
        poses = [record(sample) for sample in samples]
        if args.record:
            write_trace(args.record, poses)
        result = evaluate(poses)
        if result['failures']:
            raise SystemExit(f'FAIL: {result}')
        print(f"PASS: {len(poses)} stamped poses, {result['travel_m']:.4f} m observed travel, "
              f"{result['settled_m']:.4f} m settled height (theory {result['expected_m']:.5f} m)")
    finally:
        node.destroy_node()
        rclpy.try_shutdown()


if __name__ == '__main__':
    main()
