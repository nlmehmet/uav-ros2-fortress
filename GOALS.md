# AEROLAB research goals

Build a reproducible educational lab for measuring how well software can recognize faults in simulated UAV stand telemetry. Use the same ROS 2 Humble and Gazebo Fortress environment as the humanoid project.

## First milestone · Can we trust the measurement?

- Collect 80 consecutive poses from the stand and save integer simulation timestamps with frame and position in metres.
- Check sample timing, guide alignment, travel and resting height. Exercise the same checks on a recorded trace.
- Show which checks detect a dropped pose and a constant height bias. Stop on unexpected outcomes and keep a reproducible report.
- Give Codex a read-only MCP tool to repeat each case. Verify tool discovery, structured results and rejection of unknown scenarios.

## Phase 2 · Did the sensor miss a sample?

- Trace a message through the ROS bridge and publish an ideal pressure reading alongside each pose.
- Pair readings by simulation timestamp. Compare simulation and subscriber callback intervals using differences within each clock.
- Distinguish a callback pause, a missing pressure sample and a pressure offset in [Lesson 2](docs/lessons/02-sensor-timing.md). Reproduce each case via the CLI and MCP.

## Next milestones

1. Compare repeat runs, then quantify how measurement noise affects false alarms. Choose an evaluation set before tuning any thresholds.
2. Add a dashboard for recorded runs and expose the evidence behind each verdict.
3. Explore A2A for a separate validation agent. Require a versioned request, run identifier, evidence reference and a reproducible result before accepting a handoff.
