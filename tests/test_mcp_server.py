# tests/test_mcp_server.py
import pytest
import asyncio
import json
from core.mcp_server import MCPTool, MCPServer


class DummyTool(MCPTool):
    def name(self) -> str:
        return "dummy_tool"

    def description(self) -> str:
        return "A dummy tool for testing"

    def input_schema(self) -> dict:
        return {"type": "object", "properties": {}}

    async def execute(self, **kwargs):
        return {"result": "success"}


@pytest.mark.asyncio
async def test_mcp_tool_interface():
    tool = DummyTool()
    assert tool.name() == "dummy_tool"
    assert tool.description() == "A dummy tool for testing"
    assert tool.input_schema() == {"type": "object", "properties": {}}
    result = await tool.execute()
    assert result == {"result": "success"}


@pytest.mark.asyncio
async def test_mcp_server_initialization():
    server = MCPServer(host="127.0.0.1", port=9999)
    assert server.host == "127.0.0.1"
    assert server.port == 9999
    assert len(server.tools) == 0


@pytest.mark.asyncio
async def test_register_tool():
    server = MCPServer(host="127.0.0.1", port=9999)
    tool = DummyTool()
    server.register_tool(tool)
    assert len(server.tools) == 1
    assert server.tools[0].name() == "dummy_tool"


@pytest.mark.asyncio
async def test_call_tool_success():
    server = MCPServer(host="127.0.0.1", port=9999)
    tool = DummyTool()
    server.register_tool(tool)

    # Mock websocket
    class MockWebSocket:
        async def send(self, data):
            import json
            self.sent_data = json.loads(data)

    ws = MockWebSocket()
    await server.call_tool(ws, 1, {"name": "dummy_tool", "arguments": {}})

    assert hasattr(ws, 'sent_data')
    assert ws.sent_data["jsonrpc"] == "2.0"
    assert ws.sent_data["id"] == 1
    assert "result" in ws.sent_data


@pytest.mark.asyncio
async def test_call_tool_not_found():
    server = MCPServer(host="127.0.0.1", port=9999)

    class MockWebSocket:
        async def send(self, data):
            import json
            self.sent_data = json.loads(data)

    ws = MockWebSocket()
    await server.call_tool(ws, 1, {"name": "nonexistent", "arguments": {}})

    assert "error" in ws.sent_data
    assert ws.sent_data["error"]["code"] == -32602
