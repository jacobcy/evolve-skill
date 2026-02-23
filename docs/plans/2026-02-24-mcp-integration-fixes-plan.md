# MCP Integration Fixes Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Integrate the MCP Server into `main.py` directly to share application state, and fix the `TriggerEvolutionTool` so that it actually forces an evolution via the `TriggerMonitor`. Also, clean up `scripts/start.sh` by removing inline Python logic.

**Architecture:** Combine `MCPServer` initialization and `asyncio` execution within the `main.py` loop. Modify `TriggerMonitor` to support a forced external evolution trigger. Modify `TriggerEvolutionTool` to call the `TriggerMonitor`'s external evolution flow, and return accurate values in `GetHealthStatusTool`.

**Tech Stack:** Python 3.12+, `asyncio`, JSON-RPC via `websockets`.

---

### Task 1: Update TriggerMonitor to support force trigger

**Files:**
- Modify: `core/trigger_monitor.py`
- Create (if not exist) / Modify: `tests/test_trigger_monitor.py`

**Step 1: Write a test for forced trigger**

```python
# In tests/test_trigger_monitor.py (create or append)
import pytest
from core.trigger_monitor import TriggerMonitor

def test_force_trigger_sets_flag():
    monitor = TriggerMonitor(state_file="/tmp/trigger_test.json")
    assert not monitor.is_forced_trigger
    monitor.force_trigger()
    assert monitor.is_forced_trigger
    
def test_check_triggers_with_force_trigger():
    monitor = TriggerMonitor(state_file="/tmp/trigger_test2.json")
    monitor.force_trigger()
    # It should return True if forced
    assert monitor.check_triggers() is True
```

**Step 2: Run test to verify it fails**

Run: `pytest tests/test_trigger_monitor.py -v`
Expected: FAIL with "AttributeError: 'TriggerMonitor' object has no attribute 'force_trigger'".

**Step 3: Write minimal implementation**

```python
# In core/trigger_monitor.py

# In __init__:
#     self._load_state()
#     self.is_forced_trigger = False

# Add new method:
    def force_trigger(self):
        """Force evolution on next check via external integration (like MCP)."""
        self.is_forced_trigger = True
        
# Modify check_triggers(self) -> bool:
    def check_triggers(self) -> bool:
        if getattr(self, "is_forced_trigger", False):
            self.emit_evolution_trigger("forced_via_mcp", force=True)
            self.is_forced_trigger = False  # reset
            return True
            
        # ... existing Natural Lifetime & Survival Pressure logic ...
```

**Step 4: Run test to verify it passes**

Run: `pytest tests/test_trigger_monitor.py -v`
Expected: PASS

**Step 5: Commit**

```bash
git add core/trigger_monitor.py tests/test_trigger_monitor.py
git commit -m "feat(mcp): support external forced evolution via TriggerMonitor"
```

---

### Task 2: Implement tools logic properly

**Files:**
- Modify: `core/mcp_tools.py`
- Test: `tests/test_mcp_tools.py`

**Step 1: Write a test for the tools**

```python
# In tests/test_mcp_tools.py
import pytest
from core.mcp_tools import TriggerEvolutionTool
from core.trigger_monitor import TriggerMonitor

@pytest.mark.asyncio
async def test_trigger_evolution_tool_calls_force_trigger():
    monitor = TriggerMonitor(state_file="/tmp/mcp_t_test.json")
    tool = TriggerEvolutionTool(trigger_monitor=monitor)
    
    result = await tool.execute(force=True)
    
    assert monitor.is_forced_trigger is True
    assert result == {"success": True, "message": "Evolution triggered"}
```

**Step 2: Run test to verify it fails**

Run: `pytest tests/test_mcp_tools.py -v`
Expected: FAIL due to monitor.is_forced_trigger asserting False.

**Step 3: Write minimal implementation**

```python
# In core/mcp_tools.py
# Inside TriggerEvolutionTool.execute():
    async def execute(self, **kwargs) -> Any:
        force = kwargs.get("force", False)

        if self.trigger_monitor:
            if force:
                self.trigger_monitor.force_trigger()
            # In real implementation, this would call trigger_monitor methods
            logger.info(f"Evolution triggered (force={force})")
            return {"success": True, "message": "Evolution triggered"}
        else:
            logger.warning("TriggerEvolutionTool: No monitor configured, simulating trigger")
            return {"success": True, "message": "Evolution triggered (simulated)"}
```

**Step 4: Run test to verify it passes**

Run: `pytest tests/test_mcp_tools.py -v`
Expected: PASS

**Step 5: Commit**

```bash
git add core/mcp_tools.py tests/test_mcp_tools.py
git commit -m "feat(mcp): tool TriggerEvolutionTool uses TriggerMonitor force_trigger"
```

---

### Task 3: Refactor start.sh and integrate MCPServer into main.py

**Files:**
- Modify: `main.py`
- Modify: `scripts/start.sh`

**Step 1: Modify scripts/start.sh**

```bash
# In scripts/start.sh
# Remove lines 11 through 32 containing inline python for MCPServer.
# Final scripts/start.sh should only contain:

#!/bin/bash
# Start script for evolve-skill container
# Runs dashboard and main loop (MCP server is part of main loop)

set -e

# Start dashboard in background
python -m uvicorn dashboard.main:app --host 0.0.0.0 --port 8000 &
DASHBOARD_PID=$!

# Give services time to start
sleep 2

# Start main loop in foreground
python main.py &
MAIN_PID=$!

# Wait for all background processes
wait $DASHBOARD_PID $MAIN_PID
```

**Step 2: Integrate MCPServer into main.py**

```python
# In main.py
# Add imports:
from core.mcp_server import MCPServer
from core.mcp_tools import TriggerEvolutionTool, GetHealthStatusTool, GetAncestryTool

... 
    # Integrity components
    from core.integrity_checker import IntegrityChecker
    from core.truth_anchor import TruthAnchor
    checker = IntegrityChecker()
    anchor = TruthAnchor(os.path.join(shared_dir, "anchor_genes.json"))

    logging.info(f"=== Digital Life System v{args.version} ===")
    logging.info(f"Balance: {economy.get_balance():.2f} | Health: {health.get_status()['health_score']:.2f}")

    # ===== START MCP SERVER =====
    mcp_server = MCPServer(host='0.0.0.0', port=9001)
    mcp_server.register_tool(TriggerEvolutionTool(trigger_monitor=monitor))
    mcp_server.register_tool(GetHealthStatusTool(health_monitor=health))
    mcp_server.register_tool(GetAncestryTool(ancestry_file=os.path.join(shared_dir, "ancestry.json")))
    
    # Run MCP server in background
    asyncio.create_task(mcp_server.start())
    # ============================

    # Main loop
    try:
        while True:
...
            # Sleep until next check (Replace time.sleep)
            await asyncio.sleep(args.interval)

    except KeyboardInterrupt:
...

# NOTE: Ensure we remove `import time` and replace `time.sleep(args.interval)` with `await asyncio.sleep(args.interval)` across the module loop.
```

**Step 3: Run Python Syntax Checks and main.py execution manually**

Run: `python -m py_compile main.py`
Run: `python -m py_compile scripts/start.sh` (shell syntax)
Expected: No errors.

**Step 4: Commit**

```bash
git add main.py scripts/start.sh
git commit -m "feat(mcp): integrate WebSocket server into main process, remove inline script"
```
