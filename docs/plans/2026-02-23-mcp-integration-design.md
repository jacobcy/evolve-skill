# MCP Integration Design (2026-02-23)

## Overview
This design outlines the plan to integrate the existing `MCPServer` into the OpenClaw Evolutionary Skill (`evolve_skill`) life cycle and completely asynchronousize its main polling loop.

## Architecture & Data Flow

1. **Async Conversion**: The `main.py` currently uses synchronous `time.sleep`, preventing asynchronous tasks (like the MCP WebSocket server and notification dispatcher) from functioning properly. The main loop will be refactored to use `asyncio.wait()` and an `asyncio.Event` instead.
2. **MCP Tool Injection**: In `main.py`, the `MCPServer` will be instantiated on `0.0.0.0:9001`. It will receive instances of `TriggerEvolutionTool`, `GetHealthStatusTool`, and `GetAncestryTool`.
3. **Interrupt Mechanism**: The `TriggerEvolutionTool` will receive a reference to the global `asyncio.Event`. When the `trigger_evolution` tool is called via MCP, it will set `force_evolve_event.set()`, immediately breaking the main thread out of its waiting state and initiating the system evolution.

## Components to Update

- **`main.py`**:
  - Remove `import time`, introduce `import asyncio`.
  - Instantiate `MCPServer`.
  - Register `TriggerEvolutionTool`, `GetHealthStatusTool`, and `GetAncestryTool`.
  - Start the `MCPServer` as a background task via `asyncio.create_task(server.start())`.
  - Substitute `time.sleep(args.interval)` with `await asyncio.wait_for(force_event.wait(), timeout=args.interval)`.
  - Adjust evolution conditionals to react if `force_event.is_set()` is true.

- **`core/mcp_tools.py`**:
  - Modify `TriggerEvolutionTool.__init__` to accept an `asyncio.Event` (e.g., `force_event`).
  - Modify `TriggerEvolutionTool.execute` to call `force_event.set()` when `force=True`.

## Error Handling
- If `wait_for` hits a `TimeoutError`, it simply means the interval elapsed normally, so the loop proceeds to the next normal tick check (survival cost deduction, triggers, etc.).
- Errors raised within the `MCPServer` are contained and logged within its own task.
