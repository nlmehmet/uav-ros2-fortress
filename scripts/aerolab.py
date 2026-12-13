"""Replay a stand recording and verify two independent telemetry faults."""

import argparse
import json
from pathlib import Path
from typing import Literal

from stand_trace import SAMPLE_COUNT, evaluate, read_trace


REFERENCE = Path(__file__).resolve().parents[1] / 'evidence' / 'stand.csv'
Scenario = Literal['baseline', 'missing_pose', 'height_bias']
DROP_INDEX = 30
BIAS_M = 0.020
EXPECTED = {
    'baseline': [],
    'missing_pose': ['timestamp_gap'],
    'height_bias': ['settled_height'],
}


def replay(samples, scenario: Scenario):
    if scenario == 'missing_pose':
        samples = samples[:DROP_INDEX] + samples[DROP_INDEX + 1:]
    elif scenario == 'height_bias':
        samples = [p._replace(z_m=p.z_m + BIAS_M) for p in samples]
    elif scenario != 'baseline':
        raise ValueError(f'Unknown scenario: {scenario}')

    result = evaluate(samples)
    expected = EXPECTED[scenario]
    if scenario == 'missing_pose' and len(samples) < SAMPLE_COUNT:
        expected = ['short_trace', *expected]
    matched = result['failures'] == expected
    if scenario == 'missing_pose':
        matched = matched and result['gap_after_indices'] == [DROP_INDEX - 1]
    return {'scenario': scenario, 'matched_expectation': matched, **result}


def experiment(samples):
    results = []
    for scenario in EXPECTED:
        result = replay(samples, scenario)
        results.append(result)
        if not result['matched_expectation']:
            break
    return {'passed': all(r['matched_expectation'] for r in results), 'results': results}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('trace', nargs='?', type=Path, default=REFERENCE)
    args = parser.parse_args()
    try:
        report = experiment(read_trace(args.trace))
    except (OSError, ValueError) as error:
        parser.error(str(error))
    print(json.dumps(report, indent=2, allow_nan=False))
    return 0 if report['passed'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
