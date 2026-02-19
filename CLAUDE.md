# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

The OpenClaw Evolutionary Skill (`evolve_skill`) implements self-managing lifecycle for OpenClaw Agents through evolutionary principles. This is now extended with a **Digital Life System** - an experimental framework where agents have economic pressure, health monitoring, and generational inheritance.

## Development Commands

```bash
# Install dependencies
uv sync

# Run with trigger checks (time/health/bankruptcy-based evolution)
uv run python main.py

# Force immediate evolution
uv run python main.py --force

# Specify custom version, image, and interval
uv run python main.py --force --version 2 --image my-openclaw:v2 --interval 60

# Start monitoring dashboard (separate terminal)
uv run python -m dashboard.main
# Open http://localhost:8000

# Test individual module imports
uv run python -c "from core.economy_engine import EconomyEngine; print('OK')"
```

## Architecture: RWP (Role-Workflow-Project) + Digital Life

The system separates concerns into three layers:
- **Role**: Agent identity and constraints (inherited via DNA)
- **Workflow**: Processes that can mutate across generations (inherited via DNA)
- **Project**: Persistent data on host volume that survives evolution

### Digital Life Extensions
- **EconomyEngine**: Asset management, survival costs, bankruptcy detection
- **HealthMonitor**: Activity tracking, stuck detection, health score
- **Dashboard**: Real-time web UI for observation

## Core Modules (`core/`)

| Module | Purpose |
|--------|---------|
| `economy_engine.py` | Manages assets: balance, earnings, expenses, survival costs, bankruptcy |
| `health_monitor.py` | Tracks activity, calculates health score, detects stuck state |
| `genetic_extractor.py` | Packages config, skills, assets, memory into DNA zip |
| `docker_spawner.py` | Creates new container instances with cleanup for name conflicts |
| `handover_manager.py` | Orchestrates parent-to-child transition with 5-minute observation |
| `trigger_monitor.py` | Monitors evolution triggers with persistent state |
| `integrity_checker.py` | Pre-evolution validation of required paths |
| `truth_anchor.py` | Preserves immutable mission/constraints |
| `gene_scout.py` | Fuzzy discovery of scattered RWP files |
| `context_metabolizer.py` | Prunes old DNA packages and rotates logs |

## Evolution Triggers

1. **Time threshold**: 7 days uptime
2. **Stuck detection**: No activity for 24 hours
3. **Bankruptcy**: Negative balance for 24 hours
4. **Force flag**: `--force` command line argument

## Evolution Flow

1. **Trigger Detection** → Time/stuck/bankruptcy/force
2. **Integrity Check** → `IntegrityChecker.check_all()` validates structure
3. **Truth Validation** → `TruthAnchor.validate_integrity()` ensures core mission intact
4. **DNA Packaging** → `GeneticExtractor.package_dna()` includes assets + memory
5. **Child Spawn** → `DockerSpawner.spawn_next_generation()` creates v{n+1} container
6. **Survival Circuit** → `HandoverManager._verify_survival_circuit()` monitors child for 5 minutes
7. **Parent Retirement** → If child healthy, parent stops and removes itself

## Key Files

- `main.py` - Entry point with main loop, integrates economy and health
- `dashboard/main.py` - FastAPI dashboard server
- `dashboard/templates/index.html` - Web UI
- `bootstrapper/bootstrapper.py` - Initializes new generations
- `shared/` - All persistent state (assets.json, health_state.json, ancestry.json, memory/)

## Data Flow Between Generations

**Inherited (via DNA zip):**
- `./config/` - Role definitions and configuration
- `./custom_skills/` - Python skill modules
- `.env` - Environment variables
- `history/` - task.md, walkthrough.md, implementation_plan.md
- `assets.json` - Balance and transaction history
- `memory/` - Journal, observations, lessons

**Persistent (via host volume):**
- `./shared/` - All state files survive evolution

## Digital Life Configuration

- Initial grant: 100 tokens
- Survival cost: 0.5 tokens/hour
- Stuck threshold: 24 hours idle
- Health status: healthy → declining → stuck → critical

## Environment Requirements

- Docker socket mounted at `/var/run/docker.sock`
- Python 3.12+ (managed via uv)
- Host volume for persistent project data

## Development Guidelines

- Use `uv` for all Python package management
- Maintain RWP separation when adding features
- New functionality must be packageable into DNA for inheritance
- Economic and health state must persist across container restarts
