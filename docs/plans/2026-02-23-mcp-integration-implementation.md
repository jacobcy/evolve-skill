# MCP Integration Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Integrate MCPServer into the `main.py` application loop by replacing `time.sleep` with an asynchronous `asyncio.Event`-based sleep mechanism, allowing instantaneous triggered evolution.

**Architecture:** We will pass a globally scoped `asyncio.Event` to `TriggerEvolutionTool`. When triggered, it will set the event, releasing the main loop from `asyncio.wait_for`. The `MCPServer` runs concurrently via `asyncio.create_task`.

**Tech Stack:** Python 3.12, `asyncio`, `pytest`

---

### Task 1: Update `TriggerEvolutionTool` Signature and Logic

**Files:**
- Modify: `core/mcp_tools.py:11-44`
- Test: `tests/test_mcp_tools.py`

**Step 1: Write the failing test**

Modify `tests/test_mcp_tools.py` to add `asyncio.Event` support testing.
```python
@pytest.mark.asyncio
async def test_trigger_evolution_tool_sets_force_event():
    import asyncio
    force_event = asyncio.Event()
    tool = TriggerEvolutionTool(force_event=force_event)
    result = await tool.execute(force=True)
    
    assert force_event.is_set() is True
    assert result["success"] == True
```

**Step 2: Run test to verify it fails**

Run: `pytest tests/test_mcp_tools.py -v`
Expected: FAIL due to unexpected keyword argument `force_event`.

**Step 3: Write minimal implementation**

Modify `core/mcp_tools.py` around lines 14-44:
```python
class TriggerEvolutionTool(MCPTool):
    """Trigger OpenClaw evolution."""

    def __init__(self, force_event=None, trigger_monitor=None):
        self.force_event = force_event
        self.trigger_monitor = trigger_monitor

    # ... keep name, description, input_schema ...

    async def execute(self, **kwargs) -> Any:
        force = kwargs.get("force", False)

        if force and self.force_event:
            self.force_event.set()
            logger.info("Evolution triggered via MCP force flag")
            return {"success": True, "message": "Evolution triggered immediately"}
        elif self.trigger_monitor:
            logger.info(f"Evolution triggered conventionally (force={force})")
            return {"success": True, "message": "Evolution triggered"}
        else:
            logger.warning("TriggerEvolutionTool: No monitor or event configured")
            return {"success": True, "message": "Evolution triggered (simulated)"}
```

**Step 4: Run test to verify it passes**

Run: `pytest tests/test_mcp_tools.py -v`
Expected: PASS

**Step 5: Commit**

```bash
git add core/mcp_tools.py tests/test_mcp_tools.py
git commit -m "feat: add force_event to TriggerEvolutionTool"
```

---

### Task 2: Fix MCP Tool tests in Main and Integration

**Files:**
- Modify: `tests/test_mcp_integration.py`
- Modify: `tests/test_mcp_tools.py`

**Step 1: Write/Update the test**

In `tests/test_mcp_integration.py` change `TriggerEvolutionTool()` to `TriggerEvolutionTool(force_event=asyncio.Event())` if necessary. Also update line 25.

**Step 2: Run tests to verify logic**

Run: `pytest tests/test_mcp_integration.py tests/test_mcp_tools.py -v`

**Step 3: Commit**

```bash
git add tests/test_mcp_integration.py tests/test_mcp_tools.py
git commit -m "chore: align tests with new TriggerEvolutionTool init signature"
```

---

### Task 3: Refactor `main.py` main loop to `asyncio`

**Files:**
- Modify: `main.py:100-171`

**Step 1: Write the minimal main.py implementation**

We'll replace `time.sleep(args.interval)` with an `asyncio.Event` and load the `MCPServer`.  
In `main.py` add `from core.mcp_server import MCPServer` and `from core.mcp_tools import TriggerEvolutionTool, GetHealthStatusTool, GetAncestryTool`.

```python
    # After checking all the integrities around Line 100:
    force_event = asyncio.Event()

    # Start MCP Server
    mcp_server = MCPServer(host="0.0.0.0", port=9001)
    mcp_server.register_tool(TriggerEvolutionTool(force_event=force_event))
    mcp_server.register_tool(GetHealthStatusTool(health_monitor=health))
    mcp_server.register_tool(GetAncestryTool(ancestry_file=os.path.join(shared_dir, "ancestry.json")))
    
    mcp_task = asyncio.create_task(mcp_server.start())

    logging.info(f"=== Digital Life System v{args.version} ===")
    logging.info(f"Balance: {economy.get_balance():.2f} | Health: {health.get_status()['health_score']:.2f}")

    # Main loop
    try:
        while True:
            # 1. Charge survival cost
            economy.charge_survival_cost(hours=args.interval / 3600)

            # ... Keep other checks intact ...
            
            # Force flag from args OR from MCP Tool Event
            if args.force or force_event.is_set():
                should_evolve = True
                evolve_reason = "forced"
                monitor.emit_evolution_trigger("forced")

            if should_evolve:
                # ... same as before
                try:
                    economy_summary = economy.transfer_to_next_generation()
                    health_summary = health.prepare_for_next_generation()
                    manager.evolve(current_v=args.version, image=args.image)
                    mcp_task.cancel() # Make sure to cancel server loop
                    await notification_dispatcher.stop()
                    break
                except Exception as e:
                    logging.error(f"Evolution failed: {str(e)}")
                    mcp_task.cancel()
                    await notification_dispatcher.stop()
                    sys.exit(1)

            # Replaces time.sleep(args.interval)
            try:
                await asyncio.wait_for(force_event.wait(), timeout=args.interval)
            except asyncio.TimeoutError:
                pass # Interval elapsed naturally

    except KeyboardInterrupt:
        logging.info("Shutting down...")
        mcp_task.cancel()
        await notification_dispatcher.stop()
```

**Step 2: Dry Run Check**
Run: `uv run python main.py --help`
Expected: Exits 0 and successfully lists arguments.

**Step 3: Commit**

```bash
git add main.py
git commit -m "feat(main): integrate async MCPServer and asyncio.Event event-loop waiting mechanism"
```
