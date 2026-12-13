# AEROLAB research goals

Build a reproducible educational lab for measuring how well software can recognize faults in simulated UAV stand telemetry. Use the same ROS 2 Humble and Gazebo Fortress environment as the humanoid project.

## First milestone · Can we trust the measurement?

- Collect 80 consecutive poses from the stand and save integer simulation timestamps with frame and position in metres.
- Check sample timing, guide alignment, travel and resting height. Exercise the same checks on a recorded trace.
- Show which checks detect a dropped pose and a constant height bias. Stop on unexpected outcomes and keep a reproducible report.
- Give Codex a read-only MCP tool to repeat each case. Verify tool discovery, structured results and rejection of unknown scenarios.

## Next milestones

1. Trace one message from the Gazebo publisher through the ROS bridge and measure the difference between simulation timestamps and receiver timing. Document the two clocks.
2. Compare repeat runs, then quantify how measurement noise affects false alarms. Choose an evaluation set before tuning any thresholds.
3. Add a dashboard for recorded runs and expose the evidence behind each verdict.
4. Explore A2A for a separate validation agent. Require a versioned request, run identifier, evidence reference and a reproducible result before accepting a handoff.
