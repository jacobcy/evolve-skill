# MCP Integration Fixes (Issue #2) Design

## 1. Overview
This project aims to address the remaining tasks to complete the MCP (Model Context Protocol) integration within the OpenClaw Agent evolution lifecycle (GitHub Issue #2). The main focus is fixing `TriggerEvolutionTool` to trigger actual evolution instead of a simulated log, moving the inline Python MCP startup script from `scripts/start.sh` into a standalone module, and structuring the MCP server to run in the same memory space as the main process.

## 2. Architecture & Approach
We will merge the MCP WebSocket server into `main.py` directly, allowing the registered MCP tools to access the exact same `TriggerMonitor`, `HealthMonitor`, and `EconomyEngine` instances used by the main loop. 

### 2.1 Refactor start.sh
Currently `scripts/start.sh` launches `dashboard.main`, then an inline Python script for `MCPServer`, and finally `main.py`. This leads to isolated processes that do not share state. 
We will:
- Remove the inline Python MCP server from `scripts/start.sh`.
- Keep the dashboard running in the background.
- Keep the main script (`main.py`) running in the foreground.

### 2.2 Re-architect main.py
In `main.py`:
- We instantiate learning/trigger models (`TriggerMonitor`, `HealthMonitor`, `EconomyEngine`).
- We will instantiate `MCPServer`, register the tools with the actual live instances of the monitors.
- We will launch `mcp_server.start()` as an `asyncio` background task.
- We will refactor the `time.sleep(args.interval)` loop to an `await asyncio.sleep(args.interval)` loop to prevent blocking the `asyncio` event loop. Both the WebSocket server and the main evolution checking loop will run concurrently in the same process.

### 2.3 Refactoring Tools (core/mcp_tools.py)
With shared instances available:
- **`TriggerEvolutionTool`**: will invoke `self.trigger_monitor.emit_evolution_trigger("forced_via_mcp", force=True)` or set a specific flag that allows the main loop to immediately pick up the evolution command.
- **`GetHealthStatusTool`**: will return real-time metrics dynamically collected from `health_monitor.get_status()`.
- **`GetAncestryTool`**: remains largely unchanged since it reads from a file.

### 2.4 Authentication Strategy
Based on the agreed requirement (Option C), we will omit the implementation of explicit authentication in this pass. The MCP server will remain accessible to the `TriggerEvolutionTool` locally and we will proceed without a blocking `MCP_AUTH_TOKEN` verification requirement.

## 3. Implementation Steps
1. Refactor `scripts/start.sh` to remove the inline Python.
2. Update `core/mcp_tools.py` logic to actually trigger evolution. We will add a method or property in `TriggerMonitor` that can be flagged by `TriggerEvolutionTool`, such as setting an `is_forced` boolean that `main.py` checks.
3. Update `core/trigger_monitor.py` to add `force_trigger()` mechanism.
4. Modify `main.py` to:
   - Run `MCPServer(host='0.0.0.0', port=9001)`
   - Register the tools with actual instances (`monitor`, `health`, etc.).
   - Start the server task via `asyncio.create_task(mcp_server.start())`
   - Use `await asyncio.sleep(args.interval)` instead of `time.sleep`.
5. Run tests to ensure `TriggerEvolutionTool` successfully breaks the sleep loop and executes a Handover.
