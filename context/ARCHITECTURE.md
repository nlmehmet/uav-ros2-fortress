# From a stand pose to an experiment verdict

```mermaid
flowchart LR
    G[Gazebo Fortress] --> B[ROS bridge]
    B --> T[Stand telemetry node]
    T -->|pose and pressure| C[Live checker]
    C --> F[Pose CSV]
    F --> R[Replay scenarios]
    R --> V[Shared checks]
    C --> V
    V --> J[JSON results]
    M[MCP client] --> A[analyze_stand]
    A --> R
    C --> S[Sensor CSV]
    S --> D[Timing and pairing checks]
    M --> H[analyze_timing]
    H --> D
    D --> J
```

The [launch file](../src/uav_lab/launch/stand.launch.py) starts a one-way bridge for `/model/uav_stand/pose`. The [node](../src/uav_lab/scripts/stand_telemetry) selects the airframe transform and publishes `geometry_msgs/msg/PoseStamped` on `/uav_lab/airframe_pose`. The [collector](../scripts/check_stand.py) records the original simulation timestamp and the position relative to `uav_stand`. Its 30-second wall-clock timeout bounds the capture.

[stand_trace.py](../scripts/stand_trace.py) holds the live and offline checks. [aerolab.py](../scripts/aerolab.py) runs up to three deterministic cases on the same input. Each fault changes an in-memory copy. Timing uses integer nanoseconds. The gap threshold is 60 ms, halfway between a nominal 40 ms interval and an 80 ms interval after one missed pose. A gap alone cannot identify the cause.

The node also publishes `sensor_msgs/msg/FluidPressure` on `/uav_lab/pressure`. With `--sensors` the collector writes one row per recorded callback in observed order. The `stamp_ns` field uses Gazebo time and `received_ns` measures monotonic time since recorder startup. [sensor_timing.py](../scripts/sensor_timing.py) compares consecutive readings on each topic and matches pressure to pose by exact stamp within the pose window. This excludes pressure samples before the first or after the last pose. See [Lesson 2](../docs/lessons/02-sensor-timing.md) for the measurement limits.

## Optional MCP tools for Codex

Use Python 3.10 or later in a separate environment. From the repository root on Linux or macOS, run the following to verify the tool.

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements-mcp.txt
.venv/bin/python scripts/check_mcp.py
```

The [stdio server](../scripts/aerolab_mcp.py) exposes two read-only tools. Each reads its committed CSV and accepts a scenario name. The server reads no caller-supplied path and starts no simulator. The [protocol check](../scripts/check_mcp.py) discovers both tools, compares their structured output against direct Python replay and verifies that each rejects unknown scenarios.

For a Codex CLI session with the tool enabled, run this from the same directory:

```bash
codex -c "mcp_servers.aerolab.command='${PWD}/.venv/bin/python'" -c "mcp_servers.aerolab.args=['${PWD}/scripts/aerolab_mcp.py']"
```

Try this task in Codex:

> Call analyze_stand with baseline, missing_pose and height_bias in order. Stop if matched_expectation is false. Explain which check found each fault, compare the maximum intervals and settled heights, and cite the source of the data.

For Phase 2, try a second experiment.

> Call analyze_timing with recorded, callback_pause, missing_pressure and pressure_bias in order. Expect the first two to pass. Expect pressure_gap and unpaired_stamps in the third and pressure_height_disagreement in the fourth. Stop on any unexpected outcome. Cite the pair counts, longest callback and simulation intervals and maximum height error to explain the verdicts.

The Python replay and protocol check run without a model API key. Codex provides the reasoning for the task. The protocol check uses a scripted MCP client.
