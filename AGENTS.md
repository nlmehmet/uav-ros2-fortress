# Working on AEROLAB in Codex Cloud

Read [the current milestone](context/CURRENT_TASK.md) and [goals](GOALS.md) first. Use [the architecture](context/ARCHITECTURE.md) to locate the code and tool interfaces. Keep project notes and lessons in English.

## Experiment loop

1. State a testable prediction and the acceptance checks before changing code. Record the Git revision and the source of the measurements.
2. Run `python3 scripts/aerolab.py` or call `analyze_stand` for `baseline`, `missing_pose` and `height_bias` in order. Use the CSV for replay and a fresh Gazebo run for live observations.
3. Inspect `matched_expectation`, failure reasons and measurements. Stop on an unexpected verdict. Retain the failing case, change one cause and retry up to twice before reporting the blocker.
4. Run `python3 scripts/test_aerolab.py -v` and `python3 scripts/test_sensor_timing.py -v`. For timing experiments, expect `passed` to be true for `recorded` and `callback_pause` and false for `missing_pressure` and `pressure_bias`. For tool changes, also run `python3 scripts/check_mcp.py` with the optional MCP dependency. Use the pull request's headless workflow for a fresh ROS 2 Humble and Fortress run when Docker capacity is limited.
5. Record the commands, run link, observed outcomes and next question in the checkpoint. Keep worked examples in `docs/lessons/`. Clearly label any simulated fault introduced during replay.

Work in a feature branch, preserve user edits and review the diff before publishing. Keep the reference CSV immutable during experiments. Document the source and review the effect on the tests before deliberately replacing a reference. Keep local artifacts and credentials outside Git.
