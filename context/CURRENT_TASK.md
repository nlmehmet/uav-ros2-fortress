# AEROLAB checkpoint · Stand telemetry

The first experiment asks whether final height alone can reveal missing poses. See [Lesson 1](../docs/lessons/01-telemetry.md) for the measured example and a worked exercise.

## Evidence

- [Capture at e6670d6](https://github.com/nlmehmet/uav-ros2-fortress/actions/runs/49164173607) ran `scripts/install` and `scripts/validate` on GitHub Actions. The committed [CSV](../evidence/stand.csv) contains 80 stand poses at 40 ms intervals. Observed travel was 0.322821 m and mean final height was 0.654894 m.
- [Repeat at ce12b05](https://github.com/nlmehmet/uav-ros2-fortress/actions/runs/49164489829) produced a byte-identical recording. Codex Cloud reproduced the artifact's JSON report using the saved trace. Removing pose 30 caused an 80 ms gap. A separate 20 mm offset failed the height check. Both faults were injected offline.
- `python3 scripts/check_mcp.py` discovered the tool, checked its three structured results against local replay and verified rejection of an unknown scenario. The first adapter returned text only. Declaring a structured dictionary result fixed the mismatch.

## Next question

How does simulated time differ from arrival time at a ROS subscriber? Collect monotonic receive intervals alongside simulation intervals on the stand. Compare differences within each clock separately. Run the existing regression suite before introducing new criteria. The current CSV contains only simulation timestamps.
