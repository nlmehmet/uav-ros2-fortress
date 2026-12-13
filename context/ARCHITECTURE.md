# From a stand pose to an experiment verdict

```mermaid
flowchart LR
    G[Gazebo Fortress] --> B[ROS bridge]
    B --> T[Stand telemetry node]
    T --> C[Live checker]
    C --> F[Pose CSV]
    F --> R[Replay scenarios]
    R --> V[Shared checks]
    C --> V
    V --> J[JSON results]
    M[MCP client] --> A[analyze_stand]
    A --> R
```

The [launch file](../src/uav_lab/launch/stand.launch.py) starts a one-way bridge for `/model/uav_stand/pose`. The [node](../src/uav_lab/scripts/stand_telemetry) selects the airframe transform and publishes `geometry_msgs/msg/PoseStamped` on `/uav_lab/airframe_pose`. The [collector](../scripts/check_stand.py) records the original simulation timestamp and the position relative to `uav_stand`. Its 30-second wall-clock timeout bounds the capture.

[stand_trace.py](../scripts/stand_trace.py) holds the live and offline checks. [aerolab.py](../scripts/aerolab.py) runs up to three deterministic cases on the same input. Each fault changes an in-memory copy. Timing uses integer nanoseconds. The gap threshold is 60 ms, halfway between a nominal 40 ms interval and an 80 ms interval after one missed pose. A gap alone cannot identify the cause.

## Optional MCP tool for Codex

Use Python 3.10 or later in a separate environment. From the repository root on Linux or macOS, run the following to verify the tool.

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements-mcp.txt
.venv/bin/python scripts/check_mcp.py
```

The [stdio server](../scripts/aerolab_mcp.py) exposes one read-only tool using the committed CSV. The caller can select a scenario. The server reads no caller-supplied path and starts no simulator. The [protocol check](../scripts/check_mcp.py) discovers the tool, compares its structured output against direct Python replay and checks that an invalid scenario is rejected.

For a Codex CLI session with the tool enabled, run this from the same directory:

```bash
codex -c "mcp_servers.aerolab.command='${PWD}/.venv/bin/python'" -c "mcp_servers.aerolab.args=['${PWD}/scripts/aerolab_mcp.py']"
```

Try this task in Codex:

> Call analyze_stand with baseline, missing_pose and height_bias in order. Stop if matched_expectation is false. Explain which check found each fault, compare the maximum intervals and settled heights, and cite the source of the data.

The Python replay and protocol check run without a model API key. Codex provides the reasoning for the task. The protocol check uses a scripted MCP client.
