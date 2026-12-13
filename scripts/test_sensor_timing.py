"""Checks for independent clocks, pressure pairing and replay experiments."""

import json
from pathlib import Path
import tempfile
import unittest

from sensor_timing import REFERENCE, analyze, read_readings, replay, write_readings


class SensorTiming(unittest.TestCase):
    def setUp(self):
        self.readings = read_readings(REFERENCE)

    def test_recording(self):
        result = replay(self.readings, 'recorded')
        self.assertTrue(result['passed'], result)
        self.assertEqual(result['paired_stamps'], 80)
        for channel in ('pose', 'pressure'):
            self.assertEqual(result[channel]['samples'], 80)
            self.assertEqual(result[channel]['simulation_ms']['mean'], 40.)
            self.assertGreater(result[channel]['callback_ms']['mean'], 0.)
        self.assertLess(result['max_height_error_m'], 1e-9)

    def test_independent_clock_origins_and_csv_round_trip(self):
        shifted = [r._replace(received_ns=r.received_ns + 10**18,
                              stamp_ns=r.stamp_ns + 10**16) for r in self.readings]
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'sensors.csv'
            write_readings(path, shifted)
            self.assertEqual(read_readings(path), shifted)
        self.assertEqual(analyze(shifted), analyze(self.readings))

    def test_receiver_pause_preserves_simulation_and_measurements(self):
        clean = analyze(self.readings)
        paused = replay(self.readings, 'callback_pause')
        self.assertTrue(paused['passed'])
        self.assertEqual(paused['max_height_error_m'], clean['max_height_error_m'])
        for channel in ('pose', 'pressure'):
            self.assertEqual(paused[channel]['simulation_ms'], clean[channel]['simulation_ms'])
            difference = paused[channel]['callback_ms']['mean'] - clean[channel]['callback_ms']['mean']
            self.assertAlmostEqual(difference, 50 / 79)

    def test_pressure_faults_are_distinguishable(self):
        missing = replay(self.readings, 'missing_pressure')
        bias = replay(self.readings, 'pressure_bias')
        self.assertEqual(missing['paired_stamps'], 79)
        self.assertEqual(missing['pressure']['gap_after_indices'], [29])
        self.assertEqual(missing['failures'], ['pressure_gap', 'unpaired_stamps'])
        self.assertEqual(bias['failures'], ['pressure_height_disagreement'])
        self.assertAlmostEqual(bias['max_height_error_m'], 0.25 / (1.225 * 9.81))
        self.assertEqual(self.readings, read_readings(REFERENCE))

    def test_equal_counts_can_hide_a_mismatched_timestamp(self):
        samples = self.readings.copy()
        index = next(i for i, r in enumerate(samples) if r.channel == 'pressure_pa' and i > 10)
        stamp = samples[index].stamp_ns
        samples[index] = samples[index]._replace(stamp_ns=stamp + 1)
        result = analyze(samples)
        self.assertEqual(result['pose']['samples'], result['pressure']['samples'])
        self.assertEqual(result['failures'], ['unpaired_stamps'])
        self.assertEqual(result['missing_pressure_ns'], [stamp])
        self.assertEqual(result['unexpected_pressure_ns'], [stamp + 1])

    def test_pressure_callback_can_run_before_pose(self):
        # Keep the callback slots and swap which topic is processed first.
        by_stamp = sorted(self.readings, key=lambda r: (r.stamp_ns, r.channel != 'pressure_pa'))
        samples = [r._replace(received_ns=slot.received_ns)
                   for r, slot in zip(by_stamp, self.readings)]
        result = analyze(samples)
        self.assertTrue(result['passed'], result)
        self.assertEqual(result['paired_stamps'], 80)

    def test_order_and_frame_errors(self):
        samples = self.readings.copy()
        samples[10] = samples[10]._replace(received_ns=0, frame='wrong')
        result = analyze(samples)
        self.assertIn('callback_order', result['failures'])
        self.assertTrue(any(reason.endswith('_frame') for reason in result['failures']))
        samples.insert(10, samples[10])
        self.assertTrue(any(reason.endswith('_stamp_order') for reason in analyze(samples)['failures']))

    def test_partial_invalid_and_unpaired_data(self):
        self.assertFalse(analyze([])['passed'])
        poses = [r for r in self.readings if r.channel == 'height_m']
        self.assertEqual(analyze(poses)['failures'], ['unpaired_stamps'])
        samples = self.readings.copy()
        samples[10] = samples[10]._replace(value=float('nan'))
        result = analyze(samples)
        self.assertIn('invalid_reading', result['failures'])
        json.dumps(result, allow_nan=False)
        with self.assertRaises(ValueError):
            analyze([poses[0]._replace(channel='unknown')])


if __name__ == '__main__':
    unittest.main()
