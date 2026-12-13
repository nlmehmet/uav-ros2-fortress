"""Check the live ROS 2 pose stream against the stand's mechanical model."""

import argparse
from pathlib import Path
from time import monotonic, monotonic_ns

import rclpy
from geometry_msgs.msg import PoseStamped
from rclpy.node import Node
from sensor_msgs.msg import FluidPressure

from sensor_timing import Reading, write_readings
from stand_trace import Pose, SAMPLE_COUNT, evaluate, write_trace


def stamp_ns(message):
    stamp = message.header.stamp
    return stamp.sec * 10**9 + stamp.nanosec


def record(message):
    position = message.pose.position
    return Pose(stamp_ns(message), message.header.frame_id,
                position.x, position.y, position.z)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--record', type=Path, help='Write the observed poses to CSV')
    parser.add_argument('--sensors', type=Path, help='Record both ROS callbacks and clocks')
    args, _ = parser.parse_known_args()
    rclpy.init()
    node = Node('stand_check')
    poses = []
    readings = []
    start_ns = monotonic_ns()

    def on_pose(message):
        elapsed = monotonic_ns() - start_ns
        if len(poses) < SAMPLE_COUNT:
            pose = record(message)
            poses.append(pose)
            readings.append(Reading('height_m', pose.stamp_ns, elapsed, pose.frame, pose.z_m))

    def on_pressure(message):
        elapsed = monotonic_ns() - start_ns
        readings.append(Reading('pressure_pa', stamp_ns(message), elapsed,
                                message.header.frame_id, message.fluid_pressure))

    node.create_subscription(PoseStamped, '/uav_lab/airframe_pose', on_pose, 10)
    if args.sensors:
        node.create_subscription(FluidPressure, '/uav_lab/pressure', on_pressure, 10)
    try:
        deadline = monotonic() + 30
        while len(poses) < SAMPLE_COUNT and monotonic() < deadline:
            rclpy.spin_once(node, timeout_sec=0.2)
        if args.sensors:
            # A pressure callback can follow its pose or precede it.
            end = min(deadline, monotonic() + 1.0)
            while poses and monotonic() < end:
                if any(r.channel == 'pressure_pa' and r.stamp_ns == poses[-1].stamp_ns
                       for r in readings):
                    break
                rclpy.spin_once(node, timeout_sec=0.05)
            write_readings(args.sensors, readings)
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
