"""Local read-only MCP adapter for the recorded AEROLAB experiment."""

from typing import Any

from mcp.server.fastmcp import FastMCP
from mcp.types import ToolAnnotations

from aerolab import REFERENCE, Scenario, replay
import sensor_timing
from stand_trace import read_trace


server = FastMCP('AEROLAB')


@server.tool(structured_output=True, annotations=ToolAnnotations(readOnlyHint=True, openWorldHint=False))
def analyze_stand(scenario: Scenario = 'baseline') -> dict[str, Any]:
    """Check the saved Gazebo trace, optionally dropping pose 30 or adding 20 mm to z.

    Begin with baseline. A matched fault scenario means the validator detected the
    expected error. The returned gap indices are zero-based.
    """
    return replay(read_trace(REFERENCE), scenario)


@server.tool(structured_output=True, annotations=ToolAnnotations(readOnlyHint=True, openWorldHint=False))
def analyze_timing(scenario: sensor_timing.Scenario = 'recorded') -> dict[str, Any]:
    """Compare simulation and callback intervals on the saved pose and pressure trace.

    The pause changes only receiver timing. Missing or biased pressure causes
    a failed sensor verdict. Interval differences measure cadence, not latency.
    """
    readings = sensor_timing.read_readings(sensor_timing.REFERENCE)
    return sensor_timing.replay(readings, scenario)


if __name__ == '__main__':
    server.run(transport='stdio')
