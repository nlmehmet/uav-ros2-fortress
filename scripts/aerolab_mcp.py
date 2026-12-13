"""Local read-only MCP adapter for the recorded AEROLAB experiment."""

from typing import Any

from mcp.server.fastmcp import FastMCP
from mcp.types import ToolAnnotations

from aerolab import REFERENCE, Scenario, replay
from stand_trace import read_trace


server = FastMCP('AEROLAB')


@server.tool(structured_output=True, annotations=ToolAnnotations(readOnlyHint=True, openWorldHint=False))
def analyze_stand(scenario: Scenario = 'baseline') -> dict[str, Any]:
    """Check the saved Gazebo trace, optionally dropping pose 30 or adding 20 mm to z.

    Begin with baseline. A matched fault scenario means the validator detected the
    expected error. The returned gap indices are zero-based.
    """
    return replay(read_trace(REFERENCE), scenario)


if __name__ == '__main__':
    server.run(transport='stdio')
