# evolve_skill Deployment Design

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Deploy evolve_skill as an independent platform with notification capabilities, following Moltbook's deployment patterns.

**Architecture:** Sidecar mode - evolve_skill runs as an independent Docker container, observing target containers via Docker API, with a built-in notification system for health alerts and evolution events.

**Tech Stack:** Python 3.12, FastAPI, Docker SDK, YAML config, asyncio

---

## Overview

evolve_skill will be deployed as an **independent platform** (like Moltbook), not as an OpenClaw plugin. This provides:

- **Decoupled iteration** - evolve_skill and OpenClaw can evolve independently
- **Broad compatibility** - Can manage any Docker container, not just OpenClaw
- **Simple installation** - Single docker-compose up command
- **Production-ready** - Built-in notifications for operational awareness

## System Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                    evolve_skill Container                    │
├─────────────────────────────────────────────────────────────┤
│                                                              │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐         │
│  │   Health    │  │   Trigger   │  │   Economy   │         │
│  │   Monitor   │  │   Monitor   │  │   Engine    │         │
│  │ (core/)     │  │ (core/)     │  │ (core/)     │         │
│  └──────┬──────┘  └──────┬──────┘  └──────┬──────┘         │
│         │                │                │                 │
│         ▼                ▼                ▼                 │
│  ┌─────────────────────────────────────────────────────┐   │
│  │              Event Bus (core/events.py)              │   │
│  └──────────────────────────┬──────────────────────────┘   │
│                             │                               │
│         ┌───────────────────┼───────────────────┐          │
│         ▼                   ▼                   ▼          │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐        │
│  │  Notifier   │  │  Dashboard  │  │   Docker    │        │
│  │ (core/)     │  │ (FastAPI)   │  │   Spawner   │        │
│  └─────────────┘  │  :8000      │  │  (core/)    │        │
│                   └─────────────┘  └─────────────┘        │
│                                                             │
│  Volumes:                                                   │
│  - /var/run/docker.sock (Docker API access)                │
│  - ./shared:/app/shared (persistent state)                 │
│  - ./config:/app/config (user configuration)               │
│                                                             │
└─────────────────────────────────────────────────────────────┘
                              │
                    Docker API │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│                   Target Container (OpenClaw)                │
│                                                              │
│  - Observed via docker logs and stats                       │
│  - No modification required                                 │
│  - Can be any Docker container                              │
└─────────────────────────────────────────────────────────────┘
```

## Notification System

### Architecture

```
Event Sources          Event Bus              Notification Channels
─────────────         ──────────             ─────────────────────

Health Monitor  ──┐
                  │    ┌─────────────┐       ┌─────────────┐
Trigger Monitor ──┼───▶│ Event Bus   │──────▶│  Webhook    │
                  │    │ (asyncio)   │       ├─────────────┤
Economy Engine ───┤    │             │       │  Telegram   │
                  │    │ Events:     │──────▶├─────────────┤
Docker Spawner ───┘    │ - health_*  │       │   Email     │
                       │ - balance_* │──────▶├─────────────┤
                       │ - evolution_*│      │   Slack     │
                       │ - container_*│─────▶└─────────────┘
                       └─────────────┘
```

### Supported Events

| Event Type | Trigger Condition | Severity |
|-----------|-------------------|----------|
| `health_declining` | Health score < 0.7 | Warning |
| `health_stuck` | Status becomes stuck | Critical |
| `balance_low` | Balance < 10 | Warning |
| `balance_critical` | Balance < 1 | Critical |
| `evolution_triggered` | Evolution started | Info |
| `evolution_success` | Evolution completed | Success |
| `evolution_failed` | Evolution failed | Critical |
| `idle_too_long` | No activity > 12h | Warning |
| `container_down` | Target container stopped | Critical |

### Supported Channels

1. **Webhook** (Recommended)
   - Universal compatibility
   - Can integrate with n8n, Zapier, custom services
   - Supports enterprise chat bots (WeChat Work, DingTalk)

2. **Telegram Bot**
   - Easiest to set up
   - Free and reliable
   - Good for individual users

3. **Email**
   - Traditional but reliable
   - Good for critical alerts
   - SMTP-based

4. **Slack**
   - Team-oriented
   - Rich formatting
   - Webhook-based

### Rate Limiting

- Same event type: Max 1 notification per 5 minutes (configurable)
- Critical events: Bypass rate limit
- Aggregation: Summarize multiple events in single notification

## Deployment Methods

### Method 1: Docker Compose (Recommended)

```yaml
# docker-compose.yml
version: "3.8"

services:
  evolve-skill:
    image: ghcr.io/openclaw/evolve-skill:latest
    container_name: evolve-skill
    restart: unless-stopped

    volumes:
      - /var/run/docker.sock:/var/run/docker.sock:ro
      - evolve_data:/app/shared
      - ./config:/app/config:ro

    environment:
      # Target container to monitor
      - TARGET_CONTAINER=openclaw

      # Economy settings
      - INITIAL_GRANT=100
      - SURVIVAL_COST_PER_HOUR=0.5

      # Evolution triggers
      - EVOLUTION_DAYS=7
      - EVOLUTION_ERROR_THRESHOLD=10

      # Notifications
      - NOTIFICATIONS_ENABLED=true
      - WEBHOOK_URL=${WEBHOOK_URL}
      - WEBHOOK_SECRET=${WEBHOOK_SECRET}
      - TELEGRAM_BOT_TOKEN=${TELEGRAM_BOT_TOKEN}
      - TELEGRAM_CHAT_ID=${TELEGRAM_CHAT_ID}

    ports:
      - "8000:8000"  # Dashboard

    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:8000/api/status"]
      interval: 30s
      timeout: 10s
      retries: 3

volumes:
  evolve_data:
```

### Method 2: Standalone Docker

```bash
# Build
docker build -t evolve-skill .

# Run
docker run -d \
  --name evolve-skill \
  --restart unless-stopped \
  -v /var/run/docker.sock:/var/run/docker.sock:ro \
  -v evolve_data:/app/shared \
  -v $(pwd)/config:/app/config:ro \
  -p 8000:8000 \
  -e TARGET_CONTAINER=openclaw \
  -e NOTIFICATIONS_ENABLED=true \
  -e WEBHOOK_URL=https://your-webhook.com/evolve \
  evolve-skill
```

### Method 3: PM2 (Development)

```bash
# Install PM2
npm install -g pm2

# Start main loop
pm2 start "python3 main.py" --name evolve-main

# Start dashboard
pm2 start "python3 -m dashboard.main" --name evolve-dashboard

# Save configuration
pm2 save
pm2 startup
```

## Configuration

### Directory Structure

```
config/
├── notifications.yaml    # Notification channels and routing
├── evolution.yaml        # Evolution triggers and behavior
└── economy.yaml          # Economic parameters

shared/
├── assets.json           # Financial state
├── health_state.json     # Health metrics
├── ancestry.json         # Generation history
└── trigger_state.json    # Trigger tracking
```

### notifications.yaml

```yaml
notifications:
  enabled: true
  rate_limit_minutes: 5

  channels:
    webhook:
      enabled: true
      url: "${WEBHOOK_URL}"
      method: POST
      headers:
        Authorization: "Bearer ${WEBHOOK_SECRET}"
      timeout_seconds: 10

    telegram:
      enabled: true
      bot_token: "${TELEGRAM_BOT_TOKEN}"
      chat_id: "${TELEGRAM_CHAT_ID}"
      parse_mode: "Markdown"

    email:
      enabled: false
      smtp_host: "smtp.gmail.com"
      smtp_port: 587
      smtp_user: "${EMAIL_USER}"
      smtp_pass: "${EMAIL_PASS}"
      from: "evolve@example.com"
      to: ["admin@example.com"]

    slack:
      enabled: false
      webhook_url: "${SLACK_WEBHOOK_URL}"

  routing:
    health_stuck: [webhook, telegram, email]
    health_declining: [webhook, telegram]
    balance_critical: [webhook, telegram, email]
    balance_low: [telegram]
    evolution_triggered: [webhook, telegram]
    evolution_failed: [webhook, telegram, email]
    evolution_success: [webhook]
    container_down: [webhook, telegram, email]
    idle_too_long: [telegram]

  # Bypass rate limit for critical events
  bypass_rate_limit:
    - health_stuck
    - balance_critical
    - evolution_failed
    - container_down
```

## User Installation Flow

```bash
# 1. Clone repository
git clone https://github.com/openclaw/evolve-skill.git
cd evolve-skill

# 2. Create configuration
cp config/notifications.yaml.example config/notifications.yaml
# Edit config/notifications.yaml

# 3. Set environment variables
cp .env.example .env
# Edit .env with your tokens

# 4. Start service
docker-compose up -d

# 5. Check status
curl http://localhost:8000/api/status

# 6. Open dashboard
open http://localhost:8000
```

## Implementation Tasks

### Task 1: Event System

**Files:**
- Create: `core/events.py`
- Test: `tests/test_events.py`

**Step 1: Write failing test**

```python
# tests/test_events.py
import pytest
from core.events import EventBus, Event

@pytest.mark.asyncio
async def test_emit_and_subscribe():
    bus = EventBus()
    received = []

    async def handler(event: Event):
        received.append(event)

    bus.subscribe("health_change", handler)
    await bus.emit(Event("health_change", {"status": "declining"}))

    assert len(received) == 1
    assert received[0].data["status"] == "declining"
```

**Step 2: Run test to verify it fails**

```bash
pytest tests/test_events.py -v
# Expected: FAIL - module not found
```

**Step 3: Implement EventBus**

```python
# core/events.py
from dataclasses import dataclass
from typing import Any, Callable, Dict, List
import asyncio

@dataclass
class Event:
    type: str
    data: Dict[str, Any]

class EventBus:
    def __init__(self):
        self._handlers: Dict[str, List[Callable]] = {}

    def subscribe(self, event_type: str, handler: Callable):
        if event_type not in self._handlers:
            self._handlers[event_type] = []
        self._handlers[event_type].append(handler)

    async def emit(self, event: Event):
        handlers = self._handlers.get(event.type, [])
        for handler in handlers:
            if asyncio.iscoroutinefunction(handler):
                await handler(event)
            else:
                handler(event)
```

### Task 2: Notification Dispatcher

**Files:**
- Create: `core/notifier.py`
- Create: `core/notifiers/base.py`
- Create: `core/notifiers/webhook.py`
- Create: `core/notifiers/telegram.py`
- Modify: `core/events.py`

### Task 3: Configuration Loading

**Files:**
- Create: `core/config.py`
- Create: `config/notifications.yaml.example`

### Task 4: Integrate with Existing Modules

**Files:**
- Modify: `core/health_monitor.py`
- Modify: `core/economy_engine.py`
- Modify: `core/trigger_monitor.py`

### Task 5: Docker Setup

**Files:**
- Create: `Dockerfile`
- Create: `docker-compose.yml`
- Create: `.env.example`

### Task 6: Documentation

**Files:**
- Update: `README.md`
- Create: `docs/NOTIFICATIONS.md`

---

## Testing Strategy

1. **Unit Tests**: Test each notifier in isolation with mocked HTTP
2. **Integration Tests**: Test event flow from emission to notification
3. **E2E Tests**: Test full daemon startup with test containers

## Security Considerations

1. **Secrets Management**: All tokens via environment variables
2. **Docker Socket**: Mount as read-only
3. **Rate Limiting**: Prevent notification abuse
4. **Input Validation**: Sanitize all external inputs

---

## Success Criteria

- [x] Daemon runs continuously without crashing
- [x] Notifications sent within 5 seconds of event
- [x] Rate limiting works correctly
- [x] All notification channels functional
- [x] Dashboard shows real-time status
- [x] Docker Compose one-command deployment
