# core/mcp_server.py
import asyncio
import json
import logging
from typing import Any, Dict, List
from abc import ABC, abstractmethod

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
