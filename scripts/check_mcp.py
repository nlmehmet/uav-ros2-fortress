"""Exercise tool discovery and replay through an actual MCP stdio session."""

import asyncio
from pathlib import Path
import sys

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

from aerolab import EXPECTED, REFERENCE, replay
from stand_trace import read_trace


async def check():
    server = Path(__file__).with_name('aerolab_mcp.py')
    params = StdioServerParameters(command=sys.executable, args=[str(server)])
    async with stdio_client(params) as (reader, writer):
        async with ClientSession(reader, writer) as session:
            await session.initialize()
            tools = await session.list_tools()
            if [tool.name for tool in tools.tools] != ['analyze_stand']:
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
            invalid = await session.call_tool('analyze_stand', {'scenario': 'unknown'})
            if not invalid.isError:
                raise RuntimeError('Unexpected scenario accepted')


if __name__ == '__main__':
    asyncio.run(asyncio.wait_for(check(), timeout=30))
