# core/mcp_server.py
import asyncio
import json
import logging
from typing import Any, Dict, List
from abc import ABC, abstractmethod

import websockets

logger = logging.getLogger(__name__)


class MCPTool(ABC):
    """Base class for MCP tools."""

    @abstractmethod
    def name(self) -> str:
        """Return tool name."""
        pass

    @abstractmethod
    def description(self) -> str:
        """Return tool description."""
        pass

    @abstractmethod
    def input_schema(self) -> Dict[str, Any]:
        """Return JSON input_schema."""
        pass

    @abstractmethod
    async def execute(self, **kwargs) -> Any:
        """Execute the tool."""
        pass


class MCPServer:
    """MCP WebSocket server implementing JSON-RPC 2.0."""

    def __init__(self, host: str = "0.0.0.0", port: int = 9001):
        self.host = host
        self.port = port
        self.tools: List[MCPTool] = []
        self.clients = set()
        self.message_id = 0

    def register_tool(self, tool: MCPTool):
        """Register a tool."""
        self.tools.append(tool)
        logger.info(f"Registered tool: {tool.name()}")

    async def handle_client(self, websocket):
        """Handle WebSocket client connection."""
        self.clients.add(websocket)
        client_info = f"{websocket.remote_address}" if hasattr(websocket, 'remote_address') else "unknown"
        logger.info(f"Client connected: {client_info}")

        try:
            async for message in websocket:
                try:
                    data = json.loads(message) if isinstance(message, str) else message
                    await self.process_message(websocket, data)
                except json.JSONDecodeError as e:
                    await self.send_error(websocket, -32700, "Parse error")
                    logger.error(f"JSON decode error: {e}")
                except Exception as e:
                    logger.error(f"Message processing error: {e}")
        finally:
            self.clients.remove(websocket)
            logger.info(f"Client disconnected: {client_info}")

    async def process_message(self, websocket, data: dict):
        """Process incoming JSON-RPC message."""
        method = data.get("method")
        msg_id = data.get("id")

        if method == "initialize":
            await self.handle_initialize(websocket, msg_id, data.get("params", {}))
        elif method == "tools/list":
            await self.send_tools_list(websocket, msg_id)
        elif method == "tools/call":
            await self.call_tool(websocket, msg_id, data.get("params", {}))
        elif method == "resources/list":
            await self.send_resources_list(websocket, msg_id)
        else:
            await self.send_error(websocket, msg_id, -32601, "Method not found")

    async def handle_initialize(self, websocket, msg_id, params: dict):
        """Handle initialize request."""
        client_info = params.get("clientInfo", {})
        logger.info(f"Initialize from client: {client_info.get('name', 'unknown')}")

        response = {
            "jsonrpc": "2.0",
            "id": msg_id,
            "result": {
                "name": "evolve-skill",
                "version": "1.0.0",
                "capabilities": {
                    "tools": {"listChanged": True}
                }
            }
        }
        await websocket.send(json.dumps(response))

    async def send_tools_list(self, websocket, msg_id):
        """Send list of available tools."""
        tools = [{
            "name": tool.name(),
            "description": tool.description(),
            "inputSchema": tool.input_schema()
        } for tool in self.tools]

        response = {
            "jsonrpc": "2.0",
            "id": msg_id,
            "result": {"tools": tools}
        }
        await websocket.send(json.dumps(response))

    async def send_resources_list(self, websocket, msg_id):
        """Send empty resources list."""
        response = {
            "jsonrpc": "2.0",
            "id": msg_id,
            "result": {"resources": []}
        }
        await websocket.send(json.dumps(response))

    async def send_error(self, websocket, msg_id, code: int, message: str):
        """Send JSON-RPC error."""
        response = {
            "jsonrpc": "2.0",
            "id": msg_id,
            "error": {
                "code": code,
                "message": message
            }
        }
        await websocket.send(json.dumps(response))

    async def call_tool(self, websocket, msg_id, params: dict):
        """Execute a tool call."""
        tool_name = params.get("name")
        arguments = params.get("arguments", {})

        tool = next((t for t in self.tools if t.name() == tool_name), None)

        if not tool:
            await self.send_error(websocket, msg_id, -32602, f"Tool not found: {tool_name}")
            return

        try:
            result = await tool.execute(**arguments)
            response = {
                "jsonrpc": "2.0",
                "id": msg_id,
                "result": {
                    "content": [{
                        "type": "text",
                        "text": json.dumps(result)
                    }]
                }
            }
            await websocket.send(json.dumps(response))
            logger.info(f"Tool executed: {tool_name}")
        except Exception as e:
            logger.error(f"Tool execution error: {e}")
            await self.send_error(websocket, msg_id, -32603, f"Tool execution error: {str(e)}")

    async def start(self):
        """Start the WebSocket server."""
        logger.info(f"MCP Server starting on ws://{self.host}:{self.port}")
        async with websockets.serve(self.handle_client, self.host, self.port):
            logger.info(f"MCP Server running on ws://{self.host}:{self.port}")
            await asyncio.Future()  # Run forever
