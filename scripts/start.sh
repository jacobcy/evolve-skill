#!/bin/bash
# Start script for evolve-skill container
# Runs dashboard, MCP server, and main loop

set -e

# Start dashboard in background
python -m uvicorn dashboard.main:app --host 0.0.0.0 --port 8000 &
DASHBOARD_PID=$!

# Start MCP WebSocket server in background
python -c "
import asyncio
import sys
sys.path.insert(0, '/app')
from core.mcp_server import MCPServer
from core.mcp_tools import TriggerEvolutionTool, GetHealthStatusTool, GetAncestryTool

async def main():
    server = MCPServer(host='0.0.0.0', port=9001)
    server.register_tool(TriggerEvolutionTool())
    server.register_tool(GetHealthStatusTool())
    server.register_tool(GetAncestryTool())
    await server.start()

asyncio.run(main())
" &
MCP_PID=$!

# Give services time to start
sleep 2

# Start main loop in foreground
python main.py &
MAIN_PID=$!

# Wait for all background processes
wait $DASHBOARD_PID $MCP_PID $MAIN_PID
