"""Shared checks for live and recorded simulated stand poses (SI units)."""

import csv
import math
from statistics import mean
from typing import NamedTuple


SAMPLE_COUNT = 80
EQUILIBRIUM_M = 0.9 - 9.81 / 40.0
# The Fortress pose publisher runs at 25 Hz. Allow half a period of jitter.
GAP_LIMIT_NS = 60_000_000


class Pose(NamedTuple):
    stamp_ns: int
    frame: str
    x_m: float
    y_m: float
    z_m: float


def write_trace(path, samples):
    with path.open('w', newline='', encoding='utf-8') as stream:
        writer = csv.writer(stream, lineterminator='\n')
        writer.writerow(Pose._fields)
        writer.writerows(samples)


def read_trace(path):
    with path.open(newline='', encoding='utf-8') as stream:
        rows = csv.reader(stream)
        if next(rows, None) != list(Pose._fields):
            raise ValueError('Expected CSV columns ' + ', '.join(Pose._fields))
        return [Pose(int(stamp), frame, float(x), float(y), float(z))
                for stamp, frame, x, y, z in rows]


def evaluate(samples):
    """Report every failed check, including timing faults on partial recordings."""
    failures = []
    if len(samples) < SAMPLE_COUNT:
        failures.append('short_trace')
    if any(p.frame != 'uav_stand' for p in samples):
        failures.append('wrong_frame')
    intervals = [b.stamp_ns - a.stamp_ns for a, b in zip(samples, samples[1:])]
    if any(dt <= 0 for dt in intervals):
        failures.append('timestamp_order')
    gaps = [i for i, dt in enumerate(intervals) if dt > GAP_LIMIT_NS]
    if gaps:
        failures.append('timestamp_gap')
    if not all(abs(p.x_m) <= 1e-5 and abs(p.y_m) <= 1e-5 for p in samples):
        failures.append('off_guide')
    heights = [p.z_m for p in samples]
    travel = settled = None
    if not all(math.isfinite(z) and 0.3 <= z <= 1.1 for z in heights):
        failures.append('height_range')
    elif heights:
        travel = max(heights) - min(heights)
        if travel < 0.02:
            failures.append('insufficient_travel')
        if len(heights) >= 10:
            settled = mean(heights[-10:])
            if abs(settled - EQUILIBRIUM_M) > 0.01:
                failures.append('settled_height')
    return {
        'samples': len(samples),
        'max_interval_ms': max(intervals) / 1_000_000 if intervals else None,
        'gap_after_indices': gaps,
        'travel_m': travel,
        'settled_m': settled,
        'expected_m': EQUILIBRIUM_M,
        'failures': failures,
    }
