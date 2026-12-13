"""Compare Gazebo sample intervals with ROS subscriber callback intervals."""

import argparse
import csv
import json
import math
from pathlib import Path
from statistics import mean
from typing import Literal, NamedTuple, get_args

from stand_trace import GAP_LIMIT_NS, SAMPLE_COUNT


REFERENCE = Path(__file__).resolve().parents[1] / 'evidence' / 'sensors.csv'
Scenario = Literal['recorded', 'callback_pause', 'missing_pressure', 'pressure_bias']


class Reading(NamedTuple):
    channel: str
    stamp_ns: int
    received_ns: int
    frame: str
    value: float


def write_readings(path, readings):
    with path.open('w', newline='', encoding='utf-8') as stream:
        writer = csv.writer(stream, lineterminator='\n')
        writer.writerow(Reading._fields)
        writer.writerows(readings)


def read_readings(path):
    with path.open(newline='', encoding='utf-8') as stream:
        rows = csv.reader(stream)
        if next(rows, None) != list(Reading._fields):
            raise ValueError('Expected CSV columns ' + ', '.join(Reading._fields))
        return [Reading(channel, int(stamp), int(received), frame, float(value))
                for channel, stamp, received, frame, value in rows]


def intervals(samples):
    """Difference each clock separately before comparing elapsed times."""
    sim = []
    received = []
    for a, b in zip(samples, samples[1:]):
        sim.append(b.stamp_ns - a.stamp_ns)
        received.append(b.received_ns - a.received_ns)
    differences = [abs(s - r) for s, r in zip(sim, received)]

    def summary(values):
        if not values:
            return None
        return {'min': min(values) / 1e6, 'mean': mean(values) / 1e6, 'max': max(values) / 1e6}

    return {
        'samples': len(samples),
        'simulation_ms': summary(sim),
        'callback_ms': summary(received),
        'max_interval_difference_ms': max(differences) / 1e6 if differences else None,
        'gap_after_indices': [i for i, dt in enumerate(sim) if dt > GAP_LIMIT_NS],
    }


def analyze(readings):
    failures = []
    if any(r.channel not in ('height_m', 'pressure_pa') for r in readings):
        raise ValueError('Unknown sensor channel')
    if any(r.received_ns < 0 for r in readings) or any(
            b.received_ns < a.received_ns for a, b in zip(readings, readings[1:])):
        failures.append('callback_order')
    poses = [r for r in readings if r.channel == 'height_m']
    pressures = [r for r in readings if r.channel == 'pressure_pa']
    # The two subscriptions can start at different instants. Compare only the pose window.
    if poses:
        pressures = [r for r in pressures if poses[0].stamp_ns <= r.stamp_ns <= poses[-1].stamp_ns]
    if len(poses) < SAMPLE_COUNT:
        failures.append('short_trace')
    metrics = {}
    for name, samples in [('pose', poses), ('pressure', pressures)]:
        metrics[name] = intervals(samples)
        if any(b.stamp_ns <= a.stamp_ns for a, b in zip(samples, samples[1:])):
            failures.append(name + '_stamp_order')
        if metrics[name]['gap_after_indices']:
            failures.append(name + '_gap')
        if any(r.frame != 'uav_stand' for r in samples):
            failures.append(name + '_frame')

    pressure_by_stamp = {r.stamp_ns: r.value for r in pressures}
    pose_stamps = {p.stamp_ns for p in poses}
    missing = sorted(pose_stamps - pressure_by_stamp.keys())
    extra = sorted(pressure_by_stamp.keys() - pose_stamps)
    if missing or extra:
        failures.append('unpaired_stamps')
    # Invert the constant-density pressure model at the stand's reference plane.
    errors = [abs((101325.0 - pressure_by_stamp[p.stamp_ns]) / (1.225 * 9.81) - p.value)
              for p in poses if p.stamp_ns in pressure_by_stamp]
    maximum = None
    if any(not math.isfinite(r.value) for r in poses + pressures):
        failures.append('invalid_reading')
    elif errors:
        maximum = max(errors)
        if maximum > 0.001:
            failures.append('pressure_height_disagreement')
    return {
        'passed': not failures,
        'failures': failures,
        **metrics,
        'paired_stamps': len(pose_stamps & pressure_by_stamp.keys()),
        'missing_pressure_ns': missing,
        'unexpected_pressure_ns': extra,
        'max_height_error_m': maximum,
    }


def replay(readings, scenario: Scenario):
    """Apply at most one change to the observation stream in memory."""
    if scenario == 'callback_pause':
        # Insert a 50 ms pause halfway through the callback log, keeping its order.
        midpoint = len(readings) // 2
        readings = readings[:midpoint] + [
            r._replace(received_ns=r.received_ns + 50_000_000) for r in readings[midpoint:]
        ]
    elif scenario == 'missing_pressure':
        stamps = [r.stamp_ns for r in readings if r.channel == 'height_m']
        if len(stamps) <= 30:
            raise ValueError('Dropping pressure at pose 30 requires at least 31 poses')
        readings = [r for r in readings if not (r.channel == 'pressure_pa' and r.stamp_ns == stamps[30])]
    elif scenario == 'pressure_bias':
        readings = [r._replace(value=r.value + 0.25) if r.channel == 'pressure_pa' else r
                    for r in readings]
    elif scenario != 'recorded':
        raise ValueError(f'Unknown scenario: {scenario}')
    return {'scenario': scenario, **analyze(readings)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('trace', type=Path, nargs='?', default=REFERENCE)
    parser.add_argument('--scenario', choices=get_args(Scenario), default='recorded')
    args = parser.parse_args()
    try:
        report = replay(read_readings(args.trace), args.scenario)
    except (OSError, ValueError) as error:
        parser.error(str(error))
    print(json.dumps(report, indent=2, allow_nan=False))
    return 0 if report['passed'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
