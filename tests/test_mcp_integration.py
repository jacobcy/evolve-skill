import pytest
import asyncio
import websockets
import json


@pytest.mark.integration
@pytest.mark.asyncio
async def test_mcp_server_integration():
    """Test full integration with MCP server."""

    # Start server in background
    import subprocess
    server_proc = subprocess.Popen([
        "python", "-c",
        """
import asyncio
import sys
sys.path.insert(0, '.')
from core.mcp_server import MCPServer
from core.mcp_tools import TriggerEvolutionTool, GetHealthStatusTool, GetAncestryTool

async def main():
    server = MCPServer(host='127.0.0.1', port=19999)
    force_event = asyncio.Event()
    server.register_tool(TriggerEvolutionTool(force_event=force_event))
    server.register_tool(GetHealthStatusTool())
    server.register_tool(GetAncestryTool())
    await server.start()

asyncio.run(main())
        """
    ])

    await asyncio.sleep(2)  # Wait for server to start

    try:
        async with websockets.connect("ws://127.0.0.1:19999") as ws:
            # Test initialize
            await ws.send(json.dumps({
                "jsonrpc": "2.0",
                "id": 1,
                "method": "initialize",
                "params": {
                    "protocolVersion": "2024-11-05",
                    "capabilities": {},
                    "clientInfo": {"name": "test-client", "version": "1.0.0"}
                }
            }))
            response = json.loads(await ws.recv())
            assert "result" in response
            assert response["result"]["name"] == "evolve-skill"

            # Test tools/list
            await ws.send(json.dumps({
                "jsonrpc": "2.0",
                "id": 2,
                "method": "tools/list"
            }))
            response = json.loads(await ws.recv())
            tools = response["result"]["tools"]
            tool_names = [t["name"] for t in tools]
            assert "trigger_evolution" in tool_names
            assert "get_health_status" in tool_names
            assert "get_ancestry" in tool_names

            # Test tool call
            await ws.send(json.dumps({
                "jsonrpc": "2.0",
                "id": 3,
                "method": "tools/call",
                "params": {
                    "name": "get_health_status",
                    "arguments": {}
                }
            }))
            response = json.loads(await ws.recv())
            assert "result" in response
    finally:
        server_proc.terminate()
        server_proc.wait()
