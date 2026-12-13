"""Exercise tool discovery and replay through an actual MCP stdio session."""

import asyncio
from pathlib import Path
import sys
from typing import get_args

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

from aerolab import EXPECTED, REFERENCE, replay
import sensor_timing
from stand_trace import read_trace


async def check():
    server = Path(__file__).with_name('aerolab_mcp.py')
    params = StdioServerParameters(command=sys.executable, args=[str(server)])
    async with stdio_client(params) as (reader, writer):
        async with ClientSession(reader, writer) as session:
            await session.initialize()
            tools = await session.list_tools()
            if {tool.name for tool in tools.tools} != {'analyze_stand', 'analyze_timing'}:
                raise RuntimeError('Unexpected MCP tool list')
            samples = read_trace(REFERENCE)
            for scenario in EXPECTED:
                response = await session.call_tool('analyze_stand', {'scenario': scenario})
                result = response.structuredContent
                if response.isError or result != replay(samples, scenario):
                    raise RuntimeError(f'MCP replay mismatch for {scenario}: {response.content}')
                if not result['matched_expectation']:
                    raise RuntimeError(f'Unexpected telemetry result: {result}')
                print(scenario, result['samples'], result['failures'])
            readings = sensor_timing.read_readings(sensor_timing.REFERENCE)
            for scenario in get_args(sensor_timing.Scenario):
                response = await session.call_tool('analyze_timing', {'scenario': scenario})
                result = response.structuredContent
                if response.isError or result != sensor_timing.replay(readings, scenario):
                    raise RuntimeError(f'MCP timing mismatch for {scenario}: {response.content}')
                print(scenario, result['paired_stamps'], result['failures'])
            for tool in tools.tools:
                invalid = await session.call_tool(tool.name, {'scenario': 'unknown'})
                if not invalid.isError:
                    raise RuntimeError(f'{tool.name} accepted an unexpected scenario')


if __name__ == '__main__':
    asyncio.run(asyncio.wait_for(check(), timeout=30))
