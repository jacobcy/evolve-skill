# Digital Life System Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Build a self-evolving digital life system with economic pressure, health monitoring, and generational inheritance.

**Architecture:** Extend existing OpenClaw evolution framework with EconomyEngine (asset management), HealthMonitor (activity tracking), and a FastAPI dashboard for real-time observation.

**Tech Stack:** Python 3, Docker SDK, FastAPI, JSON file storage

---

## Phase 1: Bug Fixes & Foundation

### Task 1: Fix handover_manager.py variable name bug

**Files:**
- Modify: `core/handover_manager.py:42`

**Step 1: Locate the bug**

Read file and find line 42:
```python
heartbeat_file = os.path.join(project_dir, f"HEARTBEAT_{next_v}")
```

**Step 2: Fix the variable reference**

Replace with:
```python
heartbeat_file = os.path.join(self.project_dir, f"HEARTBEAT_{next_v}")
```

**Step 3: Commit**

```bash
git add core/handover_manager.py
git commit -m "fix: correct project_dir to self.project_dir in handover_manager"
```

---

### Task 2: Add missing time import in bootstrapper

**Files:**
- Modify: `bootstrapper/bootstrapper.py:1`

**Step 1: Add import at top of file**

```python
import os
import time
import zipfile
import logging
import json
```

**Step 2: Commit**

```bash
git add bootstrapper/bootstrapper.py
git commit -m "fix: add missing time import in bootstrapper"
```

---

### Task 3: Add state persistence to TriggerMonitor

**Files:**
- Modify: `core/trigger_monitor.py`

**Step 1: Rewrite trigger_monitor.py with persistence**

```python
import os
import json
import datetime
import logging
from typing import Optional

class TriggerMonitor:
    """
    Evaluates if natural selection triggers have been met.
    Persists state to survive container restarts.
    """
    def __init__(self, state_file: str = "./shared/trigger_state.json",
                 age_threshold_days: int = 7, fail_threshold: int = 10):
        self.state_file = state_file
        self.age_threshold_days = age_threshold_days
        self.fail_threshold = fail_threshold
        self._load_state()

    def _load_state(self):
        """Load state from file or create new state."""
        if os.path.exists(self.state_file):
            try:
                with open(self.state_file, 'r') as f:
                    state = json.load(f)
                    self.start_time = datetime.datetime.fromisoformat(state['start_time'])
                    self.error_count = state['error_count']
                    logging.info(f"TriggerMonitor: Loaded state from {self.state_file}")
                    return
            except Exception as e:
                logging.warning(f"TriggerMonitor: Failed to load state: {e}")

        # Create new state
        self.start_time = datetime.datetime.now()
        self.error_count = 0
        self._save_state()

    def _save_state(self):
        """Persist state to file."""
        os.makedirs(os.path.dirname(self.state_file), exist_ok=True)
        state = {
            'start_time': self.start_time.isoformat(),
            'error_count': self.error_count
        }
        with open(self.state_file, 'w') as f:
            json.dump(state, f, indent=2)

    def check_triggers(self) -> bool:
        # 1. Natural Lifetime
        age = datetime.datetime.now() - self.start_time
        if age.days >= self.age_threshold_days:
            logging.info(f"Trigger: Natural life reached ({age.days} days)")
            return True

        # 2. Survival Pressure
        if self.error_count >= self.fail_threshold:
            logging.info(f"Trigger: Survival pressure ({self.error_count} failures)")
            return True

        return False

    def record_failure(self):
        self.error_count += 1
        self._save_state()
        logging.info(f"TriggerMonitor: Recorded failure, count now {self.error_count}")

    def get_uptime_hours(self) -> float:
        """Return uptime in hours."""
        delta = datetime.datetime.now() - self.start_time
        return delta.total_seconds() / 3600
```

**Step 2: Commit**

```bash
git add core/trigger_monitor.py
git commit -m "feat: add state persistence to TriggerMonitor"
```

---

### Task 4: Add container name conflict handling in DockerSpawner

**Files:**
- Modify: `core/docker_spawner.py`

**Step 1: Add cleanup logic in spawn_next_generation**

Replace the `spawn_next_generation` method:

```python
def spawn_next_generation(self, current_v: int, image: str, project_volume: str, dna_dir: str) -> str:
    next_v = current_v + 1
    name = f"openclaw_v{next_v}"

    volumes = {
        project_volume: {'bind': '/app/project', 'mode': 'rw'},
        dna_dir: {'bind': '/app/evolution_entry', 'mode': 'ro'},
        self.socket_path: {'bind': '/var/run/docker.sock', 'mode': 'rw'}
    }

    # Check and remove existing container with same name
    self._cleanup_existing_container(name)

    if self.use_lib:
        try:
            container = self.client.containers.run(
                image=image,
                name=name,
                volumes=volumes,
                detach=True,
                environment={"OPENCLAW_VERSION": str(next_v)},
                restart_policy={"Name": "always"}
            )
            logging.info(f"Spawned container {name} (ID: {container.id})")
            return container.id
        except Exception as e:
            logging.error(f"Failed to spawn container using lib: {str(e)}")
            raise
    else:
        return self._spawn_using_cli(name, image, volumes, next_v)

def _cleanup_existing_container(self, name: str):
    """Remove existing container if it exists."""
    if self.use_lib:
        try:
            existing = self.client.containers.get(name)
            logging.warning(f"Container {name} already exists, removing...")
            existing.stop()
            existing.remove()
        except Exception:
            pass  # Container doesn't exist, which is fine
    else:
        import subprocess
        subprocess.run(["docker", "stop", name], check=False, capture_output=True)
        subprocess.run(["docker", "rm", name], check=False, capture_output=True)
```

**Step 2: Commit**

```bash
git add core/docker_spawner.py
git commit -m "feat: add container name conflict handling in DockerSpawner"
```

---

## Phase 2: Economy Engine

### Task 5: Create shared directory structure

**Files:**
- Create: `shared/` directory structure

**Step 1: Create directories and .gitkeep files**

```bash
mkdir -p shared/memory/journal
mkdir -p shared/memory/observations
mkdir -p shared/memory/lessons
touch shared/.gitkeep
touch shared/memory/.gitkeep
```

**Step 2: Commit**

```bash
git add shared/
git commit -m "chore: create shared directory structure for digital life data"
```

---

### Task 6: Implement EconomyEngine class

**Files:**
- Create: `core/economy_engine.py`

**Step 1: Create economy_engine.py**

```python
import os
import json
import logging
import datetime
from typing import List, Dict, Optional

class EconomyEngine:
    """
    Manages digital life's assets and consumption.
    """

    DEFAULT_INITIAL_GRANT = 100.0
    DEFAULT_SURVIVAL_COST_PER_HOUR = 0.5

    def __init__(self, assets_file: str = "./shared/assets.json"):
        self.assets_file = assets_file
        self._initialize_assets()

    def _initialize_assets(self):
        """Load or create assets file."""
        if os.path.exists(self.assets_file):
            self._load_assets()
        else:
            self.assets = {
                "balance": self.DEFAULT_INITIAL_GRANT,
                "initial_grant": self.DEFAULT_INITIAL_GRANT,
                "survival_cost_per_hour": self.DEFAULT_SURVIVAL_COST_PER_HOUR,
                "earnings": [],
                "expenses": [],
                "investments": []
            }
            self._save_assets()
            logging.info(f"EconomyEngine: Created new assets file with {self.DEFAULT_INITIAL_GRANT} initial grant")

    def _load_assets(self):
        """Load assets from file."""
        with open(self.assets_file, 'r') as f:
            self.assets = json.load(f)

    def _save_assets(self):
        """Save assets to file."""
        os.makedirs(os.path.dirname(self.assets_file), exist_ok=True)
        with open(self.assets_file, 'w') as f:
            json.dump(self.assets, f, indent=2)

    def get_balance(self) -> float:
        """Return current balance."""
        return self.assets["balance"]

    def charge_survival_cost(self, hours: float = 1.0) -> Dict:
        """Charge survival cost for given hours."""
        cost = self.assets["survival_cost_per_hour"] * hours
        self.assets["balance"] -= cost
        expense = {
            "timestamp": datetime.datetime.now().isoformat(),
            "type": "survival",
            "amount": cost,
            "hours": hours
        }
        self.assets["expenses"].append(expense)
        self._save_assets()
        logging.info(f"EconomyEngine: Charged survival cost {cost:.2f}, balance now {self.assets['balance']:.2f}")
        return expense

    def record_earning(self, source: str, amount: float, desc: str = "") -> Dict:
        """Record an earning."""
        self.assets["balance"] += amount
        earning = {
            "timestamp": datetime.datetime.now().isoformat(),
            "source": source,
            "amount": amount,
            "desc": desc
        }
        self.assets["earnings"].append(earning)
        self._save_assets()
        logging.info(f"EconomyEngine: Recorded earning {amount:.2f} from {source}, balance now {self.assets['balance']:.2f}")
        return earning

    def record_expense(self, expense_type: str, amount: float, **kwargs) -> Dict:
        """Record an expense."""
        if amount > self.assets["balance"]:
            logging.warning(f"EconomyEngine: Expense {amount:.2f} exceeds balance {self.assets['balance']:.2f}")

        self.assets["balance"] -= amount
        expense = {
            "timestamp": datetime.datetime.now().isoformat(),
            "type": expense_type,
            "amount": amount,
            **kwargs
        }
        self.assets["expenses"].append(expense)
        self._save_assets()
        logging.info(f"EconomyEngine: Recorded expense {amount:.2f} for {expense_type}, balance now {self.assets['balance']:.2f}")
        return expense

    def check_bankruptcy(self) -> bool:
        """Check if balance is negative."""
        return self.assets["balance"] < 0

    def get_bankruptcy_duration_hours(self) -> float:
        """Return how long the agent has been bankrupt (0 if not bankrupt)."""
        if not self.check_bankruptcy():
            return 0.0

        # Find when balance went negative
        balance = self.assets["initial_grant"]
        bankrupt_since = None

        all_transactions = []
        for e in self.assets["earnings"]:
            all_transactions.append((e["timestamp"], e["amount"]))
        for e in self.assets["expenses"]:
            all_transactions.append((e["timestamp"], -e["amount"]))

        all_transactions.sort()

        for ts, amount in all_transactions:
            balance += amount
            if balance < 0 and bankrupt_since is None:
                bankrupt_since = datetime.datetime.fromisoformat(ts)

        if bankrupt_since:
            delta = datetime.datetime.now() - bankrupt_since
            return delta.total_seconds() / 3600

        return 0.0

    def get_summary(self) -> Dict:
        """Return summary of financial state."""
        return {
            "balance": self.assets["balance"],
            "total_earnings": sum(e["amount"] for e in self.assets["earnings"]),
            "total_expenses": sum(e["amount"] for e in self.assets["expenses"]),
            "earning_count": len(self.assets["earnings"]),
            "expense_count": len(self.assets["expenses"]),
            "is_bankrupt": self.check_bankruptcy(),
            "bankruptcy_hours": self.get_bankruptcy_duration_hours()
        }

    def transfer_to_next_generation(self) -> Dict:
        """Prepare assets for transfer to next generation."""
        summary = self.get_summary()
        summary["transferred_at"] = datetime.datetime.now().isoformat()
        logging.info(f"EconomyEngine: Transferring assets - Balance: {summary['balance']:.2f}")
        return {
            "balance": self.assets["balance"],
            "inheritance_summary": summary
        }

    def receive_from_previous_generation(self, inheritance: Dict):
        """Receive assets from previous generation."""
        if inheritance:
            self.assets["balance"] = inheritance.get("balance", 0)
            self.assets["initial_grant"] = 0  # No new grant, living on inheritance
            self._save_assets()
            logging.info(f"EconomyEngine: Received inheritance - Balance: {self.assets['balance']:.2f}")
```

**Step 2: Commit**

```bash
git add core/economy_engine.py
git commit -m "feat: implement EconomyEngine for digital life asset management"
```

---

## Phase 3: Health Monitor

### Task 7: Implement HealthMonitor class

**Files:**
- Create: `core/health_monitor.py`

**Step 1: Create health_monitor.py**

```python
import os
import json
import logging
import datetime
from typing import List, Dict, Optional
from enum import Enum

class HealthStatus(Enum):
    HEALTHY = "healthy"
    DECLINING = "declining"
    STUCK = "stuck"
    CRITICAL = "critical"

class HealthMonitor:
    """
    Tracks agent activity and detects stuck/declining states.
    """

    IDLE_THRESHOLD_HOURS = 6.0      # Hours without activity = idle
    STUCK_THRESHOLD_HOURS = 24.0    # Hours idle = stuck
    ACTIVITY_WINDOW_HOURS = 24.0    # Window for activity rate calculation

    def __init__(self, state_file: str = "./shared/health_state.json"):
        self.state_file = state_file
        self._initialize_state()

    def _initialize_state(self):
        """Load or create health state."""
        if os.path.exists(self.state_file):
            self._load_state()
        else:
            self.state = {
                "generation": 1,
                "start_time": datetime.datetime.now().isoformat(),
                "last_activity": datetime.datetime.now().isoformat(),
                "activity_log": [],
                "metrics": {
                    "total_activities": 0,
                    "exploration_count": 0,
                    "creation_count": 0,
                    "learning_count": 0,
                    "idle_hours": 0.0
                },
                "health_score": 1.0,
                "status": HealthStatus.HEALTHY.value
            }
            self._save_state()
            logging.info("HealthMonitor: Initialized new health state")

    def _load_state(self):
        """Load state from file."""
        with open(self.state_file, 'r') as f:
            self.state = json.load(f)

    def _save_state(self):
        """Save state to file."""
        os.makedirs(os.path.dirname(self.state_file), exist_ok=True)
        with open(self.state_file, 'w') as f:
            json.dump(self.state, f, indent=2)

    def log_activity(self, activity_type: str, desc: str) -> Dict:
        """Log an activity and update metrics."""
        now = datetime.datetime.now()
        activity = {
            "timestamp": now.isoformat(),
            "type": activity_type,
            "desc": desc
        }
        self.state["activity_log"].append(activity)
        self.state["last_activity"] = now.isoformat()

        # Update metrics
        self.state["metrics"]["total_activities"] += 1
        if activity_type in self.state["metrics"]:
            self.state["metrics"][f"{activity_type}_count"] = \
                self.state["metrics"].get(f"{activity_type}_count", 0) + 1

        # Trim old activities (keep last 100)
        if len(self.state["activity_log"]) > 100:
            self.state["activity_log"] = self.state["activity_log"][-100:]

        self._update_health_score()
        self._save_state()

        logging.info(f"HealthMonitor: Logged activity '{activity_type}': {desc}")
        return activity

    def _update_health_score(self):
        """Calculate health score based on recent activity."""
        now = datetime.datetime.now()
        last_activity = datetime.datetime.fromisoformat(self.state["last_activity"])
        idle_hours = (now - last_activity).total_seconds() / 3600

        self.state["metrics"]["idle_hours"] = idle_hours

        # Calculate activity rate (activities per hour in last 24h)
        window_start = now - datetime.timedelta(hours=self.ACTIVITY_WINDOW_HOURS)
        recent_activities = [
            a for a in self.state["activity_log"]
            if datetime.datetime.fromisoformat(a["timestamp"]) > window_start
        ]
        activity_rate = len(recent_activities) / self.ACTIVITY_WINDOW_HOURS

        # Health score calculation
        idle_penalty = min(idle_hours / self.STUCK_THRESHOLD_HOURS, 0.5)
        activity_bonus = min(activity_rate * 0.1, 0.3)

        health_score = 1.0 - idle_penalty + activity_bonus
        health_score = max(0.0, min(1.0, health_score))

        self.state["health_score"] = round(health_score, 2)

        # Update status
        if idle_hours >= self.STUCK_THRESHOLD_HOURS:
            self.state["status"] = HealthStatus.STUCK.value
        elif idle_hours >= self.IDLE_THRESHOLD_HOURS:
            self.state["status"] = HealthStatus.DECLINING.value
        elif health_score < 0.3:
            self.state["status"] = HealthStatus.CRITICAL.value
        else:
            self.state["status"] = HealthStatus.HEALTHY.value

    def get_idle_hours(self) -> float:
        """Return hours since last activity."""
        last_activity = datetime.datetime.fromisoformat(self.state["last_activity"])
        return (datetime.datetime.now() - last_activity).total_seconds() / 3600

    def is_stuck(self) -> bool:
        """Check if agent is stuck (no activity for STUCK_THRESHOLD_HOURS)."""
        return self.get_idle_hours() >= self.STUCK_THRESHOLD_HOURS

    def should_trigger_evolution(self) -> bool:
        """Check if health status should trigger early evolution."""
        return self.is_stuck()

    def get_status(self) -> Dict:
        """Return current health status."""
        self._update_health_score()
        return {
            "generation": self.state["generation"],
            "start_time": self.state["start_time"],
            "last_activity": self.state["last_activity"],
            "idle_hours": self.get_idle_hours(),
            "health_score": self.state["health_score"],
            "status": self.state["status"],
            "metrics": self.state["metrics"]
        }

    def prepare_for_next_generation(self) -> Dict:
        """Prepare health summary for transfer."""
        return {
            "final_health_score": self.state["health_score"],
            "total_activities": self.state["metrics"]["total_activities"],
            "activity_breakdown": {
                "exploration": self.state["metrics"].get("exploration_count", 0),
                "creation": self.state["metrics"].get("creation_count", 0),
                "learning": self.state["metrics"].get("learning_count", 0)
            }
        }

    def start_new_generation(self, generation: int):
        """Initialize state for a new generation."""
        self.state["generation"] = generation
        self.state["start_time"] = datetime.datetime.now().isoformat()
        self.state["last_activity"] = datetime.datetime.now().isoformat()
        self.state["activity_log"] = []
        self.state["metrics"] = {
            "total_activities": 0,
            "exploration_count": 0,
            "creation_count": 0,
            "learning_count": 0,
            "idle_hours": 0.0
        }
        self.state["health_score"] = 1.0
        self.state["status"] = HealthStatus.HEALTHY.value
        self._save_state()
        logging.info(f"HealthMonitor: Started generation {generation}")
```

**Step 2: Commit**

```bash
git add core/health_monitor.py
git commit -m "feat: implement HealthMonitor for activity tracking and stuck detection"
```

---

## Phase 4: Integration

### Task 8: Update main.py to integrate new components

**Files:**
- Modify: `main.py`

**Step 1: Update main.py with new components**

```python
import sys
import os
import argparse
import logging
import time
from core.genetic_extractor import GeneticExtractor
from core.docker_spawner import DockerSpawner
from core.trigger_monitor import TriggerMonitor
from core.handover_manager import HandoverManager
from core.economy_engine import EconomyEngine
from core.health_monitor import HealthMonitor

def setup_logging():
    logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

def main():
    parser = argparse.ArgumentParser(description="OpenClaw Digital Life Evolution Controller")
    parser.add_argument("--force", action="store_true")
    parser.add_argument("--version", type=int, default=int(os.getenv("OPENCLAW_VERSION", 1)))
    parser.add_argument("--image", type=str, default="openclaw:latest")
    parser.add_argument("--interval", type=int, default=60, help="Main loop interval in seconds")

    args = parser.parse_args()
    setup_logging()

    # Paths
    config_path = "./config"
    skills_path = "./custom_skills"
    env_path = "./.env"
    log_path = "./logs/error.log"
    output_dir = "./dna_tmp"
    project_dir = "./project"
    shared_dir = "./shared"
    workspace_root = os.path.dirname(os.path.abspath(project_dir))

    # Initialize components
    extractor = GeneticExtractor(config_path, skills_path, env_path, log_path, output_dir, workspace_root=workspace_root)
    spawner = DockerSpawner()
    monitor = TriggerMonitor(state_file=os.path.join(shared_dir, "trigger_state.json"))
    manager = HandoverManager(extractor, spawner, project_dir)

    # New Digital Life components
    economy = EconomyEngine(assets_file=os.path.join(shared_dir, "assets.json"))
    health = HealthMonitor(state_file=os.path.join(shared_dir, "health_state.json"))

    # Integrity components
    from core.integrity_checker import IntegrityChecker
    from core.truth_anchor import TruthAnchor
    checker = IntegrityChecker()
    anchor = TruthAnchor(os.path.join(shared_dir, "anchor_genes.json"))

    logging.info(f"=== Digital Life System v{args.version} ===")
    logging.info(f"Balance: {economy.get_balance():.2f} | Health: {health.get_status()['health_score']:.2f}")

    # Main loop
    try:
        while True:
            # 1. Charge survival cost
            economy.charge_survival_cost(hours=args.interval / 3600)

            # 2. Check evolution triggers
            should_evolve = False
            evolve_reason = ""

            # Time-based trigger
            if monitor.check_triggers():
                should_evolve = True
                evolve_reason = "time_threshold"

            # Health-based trigger (stuck)
            if health.should_trigger_evolution():
                should_evolve = True
                evolve_reason = "stuck"

            # Bankruptcy trigger
            if economy.check_bankruptcy():
                bankruptcy_hours = economy.get_bankruptcy_duration_hours()
                if bankruptcy_hours >= 24:
                    should_evolve = True
                    evolve_reason = "bankruptcy"

            # Force flag
            if args.force:
                should_evolve = True
                evolve_reason = "forced"

            if should_evolve:
                logging.info(f"Evolution triggered: {evolve_reason}")

                # Integrity checks
                if not checker.check_all():
                    logging.error("Evolution aborted: Integrity check failed")
                    sys.exit(1)

                anchor_genes = anchor.load_anchor()
                if not anchor.validate_integrity(anchor_genes):
                    logging.error("Evolution aborted: Truth Anchor breach")
                    sys.exit(1)

                try:
                    # Prepare evolution notes with economic and health info
                    economy_summary = economy.transfer_to_next_generation()
                    health_summary = health.prepare_for_next_generation()

                    manager.evolve(current_v=args.version, image=args.image)
                    break  # Exit after evolution
                except Exception as e:
                    logging.error(f"Evolution failed: {str(e)}")
                    sys.exit(1)

            # Sleep until next check
            time.sleep(args.interval)

    except KeyboardInterrupt:
        logging.info("Shutting down...")

if __name__ == "__main__":
    main()
```

**Step 2: Commit**

```bash
git add main.py
git commit -m "feat: integrate EconomyEngine and HealthMonitor into main loop"
```

---

### Task 9: Update genetic_extractor to include assets and memory in DNA

**Files:**
- Modify: `core/genetic_extractor.py`

**Step 1: Add _add_assets_and_memory method**

Add to GeneticExtractor class:

```python
def _add_assets_and_memory(self, dna_zip: zipfile.ZipFile):
    """
    Add assets.json and memory directory to DNA package.
    """
    # Add assets
    assets_path = "./shared/assets.json"
    if os.path.exists(assets_path):
        dna_zip.write(assets_path, "assets.json")
        logging.info("GeneticExtractor: Packaged assets.json")

    # Add memory directory
    memory_dir = "./shared/memory"
    if os.path.exists(memory_dir):
        for root, dirs, files in os.walk(memory_dir):
            for file in files:
                file_path = os.path.join(root, file)
                rel_path = os.path.relpath(file_path, memory_dir)
                dna_zip.write(file_path, os.path.join("memory", rel_path))
        logging.info("GeneticExtractor: Packaged memory directory")
```

**Step 2: Call _add_assets_and_memory in package_dna**

Add after `self._add_experience_memory(dna_zip)`:

```python
# 4. Assets and Memory (Digital Life)
self._add_assets_and_memory(dna_zip)
```

**Step 3: Commit**

```bash
git add core/genetic_extractor.py
git commit -m "feat: include assets and memory in DNA package"
```

---

## Phase 5: Dashboard (Minimal)

### Task 10: Create minimal FastAPI dashboard

**Files:**
- Create: `dashboard/main.py`
- Create: `dashboard/templates/index.html`

**Step 1: Create dashboard/main.py**

```python
from fastapi import FastAPI
from fastapi.responses import HTMLResponse, FileResponse
import json
import os
from pathlib import Path

app = FastAPI(title="Digital Life Dashboard")

SHARED_DIR = Path(__file__).parent.parent / "shared"

def load_json(filename: str):
    filepath = SHARED_DIR / filename
    if filepath.exists():
        with open(filepath) as f:
            return json.load(f)
    return {}

@app.get("/", response_class=HTMLResponse)
async def dashboard():
    template_path = Path(__file__).parent / "templates" / "index.html"
    with open(template_path) as f:
        return f.read()

@app.get("/api/status")
async def get_status():
    assets = load_json("assets.json")
    health = load_json("health_state.json")
    ancestry = load_json("ancestry.json")

    return {
        "generation": health.get("generation", 1),
        "balance": assets.get("balance", 0),
        "health_score": health.get("health_score", 1.0),
        "status": health.get("status", "healthy"),
        "total_generations": len(ancestry) if isinstance(ancestry, list) else 0
    }

@app.get("/api/assets")
async def get_assets():
    return load_json("assets.json")

@app.get("/api/health")
async def get_health():
    return load_json("health_state.json")

@app.get("/api/ancestry")
async def get_ancestry():
    return load_json("ancestry.json")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
```

**Step 2: Create dashboard/templates/index.html**

```html
<!DOCTYPE html>
<html>
<head>
    <title>Digital Life Dashboard</title>
    <style>
        body { font-family: system-ui; max-width: 800px; margin: 0 auto; padding: 20px; }
        .card { background: #f5f5f5; padding: 20px; margin: 10px 0; border-radius: 8px; }
        .metric { display: inline-block; margin-right: 30px; }
        .metric-value { font-size: 2em; font-weight: bold; }
        .metric-label { color: #666; }
        .healthy { color: green; }
        .declining { color: orange; }
        .stuck { color: red; }
        #activities { font-size: 0.9em; }
        .activity { padding: 5px 0; border-bottom: 1px solid #ddd; }
    </style>
</head>
<body>
    <h1>Digital Life Monitor</h1>

    <div class="card">
        <h2>Status</h2>
        <div class="metric">
            <div class="metric-value" id="generation">-</div>
            <div class="metric-label">Generation</div>
        </div>
        <div class="metric">
            <div class="metric-value" id="balance">-</div>
            <div class="metric-label">Balance</div>
        </div>
        <div class="metric">
            <div class="metric-value" id="health_score">-</div>
            <div class="metric-label">Health</div>
        </div>
        <div class="metric">
            <div class="metric-value" id="status">-</div>
            <div class="metric-label">Status</div>
        </div>
    </div>

    <div class="card">
        <h2>Recent Activities</h2>
        <div id="activities">Loading...</div>
    </div>

    <script>
        function escapeHtml(text) {
            const div = document.createElement('div');
            div.textContent = text;
            return div.innerHTML;
        }

        async function refresh() {
            const status = await fetch('/api/status').then(r => r.json());
            const health = await fetch('/api/health').then(r => r.json());

            document.getElementById('generation').textContent = status.generation;
            document.getElementById('balance').textContent = status.balance.toFixed(2);
            document.getElementById('health_score').textContent = status.health_score;
            document.getElementById('status').textContent = status.status;
            document.getElementById('status').className = status.status;

            // Activities - using textContent for safety
            const activitiesDiv = document.getElementById('activities');
            const activities = health.activity_log || [];
            if (activities.length === 0) {
                activitiesDiv.textContent = 'No activities yet';
            } else {
                activitiesDiv.innerHTML = '';
                activities.slice(-10).reverse().forEach(a => {
                    const div = document.createElement('div');
                    div.className = 'activity';
                    div.textContent = `${a.timestamp} - ${a.type}: ${a.desc}`;
                    activitiesDiv.appendChild(div);
                });
            }
        }

        refresh();
        setInterval(refresh, 5000);
    </script>
</body>
</html>
```

**Step 3: Commit**

```bash
git add dashboard/
git commit -m "feat: add minimal FastAPI dashboard for digital life monitoring"
```

---

## Phase 6: Requirements & Documentation

### Task 11: Create requirements.txt

**Files:**
- Create: `requirements.txt`

**Step 1: Create requirements.txt**

```
docker>=6.0.0
fastapi>=0.100.0
uvicorn>=0.23.0
```

**Step 2: Commit**

```bash
git add requirements.txt
git commit -m "chore: add requirements.txt"
```

---

### Task 12: Update README.md with digital life system info

**Files:**
- Modify: `README.md`

**Step 1: Add Digital Life section to README**

Add after the existing content:

```markdown
## Digital Life System

This project now includes a **Digital Life System** - an experimental framework for creating self-evolving AI agents with economic pressure and generational learning.

### Key Features

- **Economic Pressure**: Agents must earn money to survive (hourly survival costs)
- **Health Monitoring**: Tracks activity levels and detects "stuck" states
- **Generational Inheritance**: Assets and memories transfer to next generation
- **Real-time Dashboard**: Web UI to observe the digital life

### Running

```bash
# Start the main loop (runs until evolution)
python3 main.py

# Start the dashboard (separate terminal)
python3 -m dashboard.main
# Open http://localhost:8000
```

### Configuration

- Initial grant: 100 tokens (configurable in EconomyEngine)
- Survival cost: 0.5 tokens/hour
- Evolution trigger: 7 days OR stuck 24h OR bankrupt 24h
```

**Step 2: Commit**

```bash
git add README.md
git commit -m "docs: add Digital Life System documentation to README"
```

---

## Summary

| Phase | Tasks | Description |
|-------|-------|-------------|
| 1 | 1-4 | Bug fixes & state persistence |
| 2 | 5-6 | Directory structure & EconomyEngine |
| 3 | 7 | HealthMonitor |
| 4 | 8-9 | Main.py integration & DNA packaging |
| 5 | 10 | FastAPI dashboard |
| 6 | 11-12 | Requirements & docs |

**Total: 12 tasks**
