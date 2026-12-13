"""Regression checks for stand replay and failure handling, without ROS."""

import json
from pathlib import Path
import tempfile
import unittest

from aerolab import REFERENCE, experiment
from stand_trace import Pose, evaluate, read_trace, write_trace


class StandReplay(unittest.TestCase):
    def setUp(self):
        self.poses = read_trace(REFERENCE)

    def test_recorded_experiment(self):
        report = experiment(self.poses)
        self.assertTrue(report['passed'], report)
        clean, gap, bias = report['results']
        self.assertEqual(clean['samples'], 80)
        self.assertEqual(clean['failures'], [])
        self.assertEqual(gap['samples'], 79)
        self.assertEqual(gap['gap_after_indices'], [29])
        self.assertEqual(gap['failures'], ['short_trace', 'timestamp_gap'])
        self.assertAlmostEqual(bias['settled_m'] - clean['settled_m'], 0.020)
        self.assertEqual(bias['failures'], ['settled_height'])
        self.assertEqual(self.poses, read_trace(REFERENCE))

    def test_invalid_baseline_stops_experiment(self):
        for samples in ([], self.poses[:1], self.poses[:-1]):
            report = experiment(samples)
            self.assertFalse(report['passed'])
            self.assertEqual(len(report['results']), 1)
            self.assertIn('short_trace', report['results'][0]['failures'])

    def test_extra_pose_does_not_mask_gap(self):
        last = self.poses[-1]
        samples = self.poses + [last._replace(stamp_ns=last.stamp_ns + 40_000_000)]
        report = experiment(samples)
        self.assertTrue(report['passed'], report)
        self.assertEqual(report['results'][1]['failures'], ['timestamp_gap'])

    def test_timestamp_boundary_at_full_sample_count(self):
        for delta, fault in [(0, 'timestamp_order'), (60_000_000, None),
                             (60_000_001, 'timestamp_gap')]:
            poses = self.poses.copy()
            poses[-1] = poses[-1]._replace(stamp_ns=poses[-2].stamp_ns + delta)
            self.assertEqual(evaluate(poses)['failures'], [fault] if fault else [])

    def test_position_checks_and_json(self):
        for change, fault in [({'frame': 'world'}, 'wrong_frame'),
                              ({'x_m': 0.01}, 'off_guide'),
                              ({'y_m': float('inf')}, 'off_guide'),
                              ({'z_m': float('nan')}, 'height_range'),
                              ({'z_m': 1.2}, 'height_range')]:
            poses = self.poses.copy()
            poses[5] = poses[5]._replace(**change)
            result = evaluate(poses)
            self.assertIn(fault, result['failures'])
            json.dumps(result, allow_nan=False)
        flat = [p._replace(z_m=0.65475) for p in self.poses]
        self.assertEqual(evaluate(flat)['failures'], ['insufficient_travel'])

    def test_csv_round_trip_and_wrong_header(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'test.csv'
            samples = [Pose(10**18 + 1, 'uav_stand', 0., 0., 0.65475)]
            write_trace(path, samples)
            self.assertEqual(read_trace(path), samples)
            path.write_text('seconds,height\n0,0.9\n', encoding='utf-8')
            with self.assertRaises(ValueError):
                read_trace(path)


if __name__ == '__main__':
    unittest.main()
