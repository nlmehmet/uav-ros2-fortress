# AEROLAB checkpoint · Phase 2 sensor timing

**Prediction.** Gazebo samples every 40 ms while receiver timing varies. Require 80 poses with increasing stamps and matching pressure stamps, no simulation gaps over 60 ms and a maximum height disagreement of 1 mm. Record callback timing separately.

- [Capture at 45139c9](https://github.com/nlmehmet/uav-ros2-fortress/actions/runs/49165354118) ran `scripts/install` and `scripts/validate`. The [reference recording](../evidence/sensors.csv) contains 80 pairs. Both simulation streams maintained 40 ms intervals. Pose callbacks ranged from 39.00 to 40.46 ms and pressure callbacks from 38.93 to 40.53 ms.
- `python3 scripts/sensor_timing.py` reproduced the captured measurements in Codex Cloud. The simulated `--scenario callback_pause` stretched the longest pose interval at the receiver to 89.98 ms with all pairs intact. Offline `missing_pressure` produced an 80 ms pressure gap and 79 pairs. Offline `pressure_bias` preserved 80 pairs and produced a 20.8 mm discrepancy.
- `python3 scripts/test_sensor_timing.py -v` and `python3 scripts/test_aerolab.py -v` passed all 14 tests. `python3 scripts/check_mcp.py` checked both tools across seven cases and rejected unknown scenarios. [Lesson 2](../docs/lessons/02-sensor-timing.md) walks through the arithmetic and the ROS graph.

## Next question

How often would the 1 mm check raise a false alarm with noisy measurements? The ideal barometer derives pressure from pose. Reserve separate evaluation runs before introducing synthetic noise or changing thresholds.

## Phase 1 · Stand telemetry

The first experiment asks whether final height alone can reveal missing poses. See [Lesson 1](../docs/lessons/01-telemetry.md) for the measured example and a worked exercise.

- [Capture at e6670d6](https://github.com/nlmehmet/uav-ros2-fortress/actions/runs/49164173607) ran `scripts/install` and `scripts/validate` on GitHub Actions. The committed [CSV](../evidence/stand.csv) contains 80 stand poses at 40 ms intervals. Observed travel was 0.322821 m and mean final height was 0.654894 m.
- [Repeat at ce12b05](https://github.com/nlmehmet/uav-ros2-fortress/actions/runs/49164489829) produced a byte-identical recording. Codex Cloud reproduced the artifact's JSON report using the saved trace. Removing pose 30 caused an 80 ms gap. A separate 20 mm offset failed the height check. Both faults were injected offline.
- `python3 scripts/check_mcp.py` discovered the tool, checked its three structured results against local replay and verified rejection of an unknown scenario. The first adapter returned text only. Declaring a structured dictionary result fixed the mismatch.
