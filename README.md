# OpenClaw Evolutionary Skill (evolve_skill)

> **"不破不立，败中求生。"**

`evolve_skill` 是 OpenClaw Agent 的核心生命周期管理模块。它打破了 Agent 长期运行导致的"状态腐败"与"认知停滞"，通过**代际更替**与**遗传加速**，实现 Agent 的持续优化与进化。

## 🪐 核心理念 (Philosophy)

- **代际更替**: 定期重构运行环境，保持系统纯净度，消除长期运行带来的冗余和噪声。
- **生存压力**: 将失败视为进化的唯一动力。通过提取错误日志进行分析，并在下一代中实现"突变"修正。
- **DNA 传承**: 遵循 RWP (Role-Workflow-Project) 架构，确保核心配置（DNA）跨代增长，而任务执行（Project）保持连续。

## 🛠️ 功能模块 (Technical Specs)

- **遗传提取 (DNA Packing)**: 自动压缩 `./config`, `./custom_skills` 与 `.env`。
- **演化笔记 (Evolution Notes)**: 调用 LLM 分析 `error.log`，生成针对下一代的避坑指南与策略调整。
- **实例克隆 (Docker Spawn)**: 访问宿主机 Docker Socket，派生 v{n+1} 实例。
- **优雅交替 (Handover)**: 子代 READY 信号回传后，父代安全退出并清理自身。

---

## MCP Server

evolve-skill includes an **MCP (Model Context Protocol) WebSocket server** that provides evolution management tools for OpenClaw Agent.

### Ports
- **Dashboard**: `8000` (HTTP)
- **MCP WebSocket**: `9001` (WebSocket)

### Available Tools

| Tool | Description |
|------|-------------|
| `trigger_evolution` | Trigger OpenClaw Agent evolution immediately |
| `get_health_status` | Get current health status including score and metrics |
| `get_ancestry` | Get complete ancestry history of all generations |

### Connecting OpenClaw Agent

OpenClaw Agent can connect to the MCP server using WebSocket:

```python
import websockets
import json

async def connect_to_mcp():
    async with websockets.connect("wss://your-domain.com:9001") as ws:
        # Initialize
        await ws.send(json.dumps({
            "jsonrpc": "2.0",
            "id": 1,
            "method": "initialize",
            "params": {
                "protocolVersion": "2024-11-05",
                "capabilities": {},
                "clientInfo": {"name": "openclaw-agent", "version": "1.0.0"}
            }
        }))

        # Get tools
        await ws.send(json.dumps({
            "jsonrpc": "2.0",
            "id": 2,
            "method": "tools/list"
        }))
```

### Environment Variables

Set the MCP URL in OpenClaw Agent:

```bash
export OPENCLAW_MCP_URL=wss://your-domain.com:9001
```

See [docs/mcp-protocol.md](docs/mcp-protocol.md) for complete protocol documentation.

---

## Digital Life System

This project includes a **Digital Life System** - an experimental framework for creating self-evolving AI agents with economic pressure and generational learning.

### Key Features

- **Economic Pressure**: Agents must earn money to survive (hourly survival costs)
- **Health Monitoring**: Tracks activity levels and detects "stuck" states
- **Generational Inheritance**: Assets and memories transfer to next generation
- **Real-time Dashboard**: Web UI to observe the digital life
- **Event-Driven Notifications**: Alerts for critical events via Webhook/Telegram/Email/Slack

### Quick Start (Docker - Recommended)

```bash
# 1. Clone repository
git clone https://github.com/openclaw/evolve-skill.git
cd evolve-skill

# 2. Configure environment
cp .env.example .env
# Edit .env with your settings

# 3. Start service
docker-compose up -d

# 4. Open dashboard
open http://localhost:8000
```

### Manual Installation

```bash
# Install dependencies
pip install -e .

# Start the main loop (runs until evolution)
python3 main.py

# Start the dashboard (separate terminal)
python3 -m dashboard.main
# Open http://localhost:8000
```

### Configuration

| Setting | Default | Description |
|---------|---------|-------------|
| `INITIAL_GRANT` | 100 | Initial token grant for new generation |
| `SURVIVAL_COST_PER_HOUR` | 0.5 | Cost per hour for survival |
| `EVOLUTION_DAYS` | 7 | Days before time-based evolution |
| `EVOLUTION_ERROR_THRESHOLD` | 10 | Error count for failure-based evolution |

---

## Notification System

The system can send alerts when important events occur.

### Supported Events

| Event | Trigger | Severity |
|-------|---------|----------|
| `health_stuck` | Agent idle > 24h | Critical |
| `health_declining` | Agent idle > 6h | Warning |
| `balance_critical` | Balance < 1 | Critical |
| `balance_low` | Balance < 10 | Warning |
| `evolution_triggered` | Evolution started | Info |

### Setup Telegram Notifications (Recommended)

1. **Create Bot**: Message [@BotFather](https://t.me/BotFather) with `/newbot`
2. **Get Chat ID**: Message your bot, then visit:
   ```
   https://api.telegram.org/bot<YOUR_TOKEN>/getUpdates
   ```
3. **Configure**:
   ```bash
   # In .env
   NOTIFICATIONS_ENABLED=true
   TELEGRAM_BOT_TOKEN=123456789:ABCdefGHIjklMNOpqrsTUVwxyz
   TELEGRAM_CHAT_ID=123456789
   ```

### Setup Webhook Notifications

```bash
# In .env
NOTIFICATIONS_ENABLED=true
WEBHOOK_URL=https://your-server.com/webhook
WEBHOOK_SECRET=your-secret-key
```

### Configuration File

For advanced configuration, use `config/notifications.yaml`:

```bash
cp config/notifications.yaml.example config/notifications.yaml
```

---

## Project Structure

```text
evolve_skill/
├── core/                    # Core logic modules
│   ├── events.py            # Event bus for pub/sub
│   ├── notifier.py          # Notification dispatcher
│   ├── notifiers/           # Notification channels
│   │   ├── webhook.py
│   │   └── telegram.py
│   ├── config.py            # Configuration loader
│   ├── health_monitor.py    # Health state tracking
│   ├── economy_engine.py    # Economic pressure
│   ├── trigger_monitor.py   # Evolution triggers
│   ├── genetic_extractor.py # DNA extraction
│   ├── docker_spawner.py    # Container spawning
│   └── handover_manager.py  # Generation handover
├── dashboard/               # Web dashboard
│   ├── main.py              # FastAPI server
│   └── templates/           # HTML templates
├── config/                  # Configuration files
│   ├── notifications.yaml.example
│   └── settings.yaml.example
├── shared/                  # Persistent state
│   ├── assets.json          # Financial state
│   ├── health_state.json    # Health metrics
│   └── ancestry.json        # Generation history
├── tests/                   # Test suite
├── Dockerfile
├── docker-compose.yml
├── main.py                  # Main entry point
└── pyproject.toml
```

---

## Docker Deployment

### Single Container

```bash
docker build -t evolve-skill .
docker run -d \
  --name evolve-skill \
  -v /var/run/docker.sock:/var/run/docker.sock:ro \
  -v evolve_data:/app/shared \
  -p 8000:8000 \
  -e TARGET_CONTAINER=openclaw \
  -e NOTIFICATIONS_ENABLED=true \
  -e TELEGRAM_BOT_TOKEN=${TELEGRAM_BOT_TOKEN} \
  -e TELEGRAM_CHAT_ID=${TELEGRAM_CHAT_ID} \
  evolve-skill
```

### Docker Compose (Recommended)

```yaml
version: "3.8"
services:
  evolve-skill:
    image: ghcr.io/openclaw/evolve-skill:latest
    volumes:
      - /var/run/docker.sock:/var/run/docker.sock:ro
      - evolve_data:/app/shared
    environment:
      - TARGET_CONTAINER=openclaw
      - NOTIFICATIONS_ENABLED=true
    ports:
      - "8000:8000"
    restart: unless-stopped
```

---

## Aliyun / Remote Server Deployment

For servers with limited network access (e.g., Aliyun in China), build locally and transfer:

```bash
# 1. Build locally (specify platform for Linux servers)
docker build --platform linux/amd64 -t evolve-skill:latest .

# 2. Save image to file
docker save evolve-skill:latest | gzip > evolve-skill.tar.gz

# 3. Transfer to server
scp evolve-skill.tar.gz user@server:~/

# 4. Load and run on server
ssh user@server "docker load -i ~/evolve-skill.tar.gz"
ssh user@server "docker run -d --name evolve-skill -p 8000:8000 ..."
```

---

## OpenClaw Integration

evolve-skill integrates with OpenClaw via **Skills** system.

### 1. Create Shared Network

```bash
docker network create openclaw-network
docker network connect openclaw-network openclaw-gateway
docker network connect openclaw-network evolve-skill
```

### 2. Deploy Skill

```bash
# Copy skill to OpenClaw container
docker cp ./skills/evolve-skill openclaw-gateway:/usr/local/lib/node_modules/openclaw/skills/
docker restart openclaw-gateway
```

### 3. Connect to OpenClaw

```bash
# Connect with token authentication
docker exec -it openclaw-gateway openclaw tui \
  --url ws://127.0.0.1:18789 \
  --token openclaw-evolve-token
```

### API Endpoints

evolve-skill exposes HTTP endpoints for monitoring:

| Endpoint | Description |
|----------|-------------|
| `/api/status` | Current status (balance, health, generation) |
| `/api/health` | Detailed health metrics |
| `/api/assets` | Financial state and transactions |
| `/api/ancestry` | Generation history |

---

## Documentation

- **[DEPLOYMENT.md](docs/DEPLOYMENT.md)** - Complete deployment guide
- **[NOTIFICATIONS.md](docs/NOTIFICATIONS.md)** - Notification system details
- **[architecture_design.md](docs/architecture_design.md)** - System architecture

---

## Development

### Running Tests

```bash
pip install -e ".[dev]"
pytest tests/ -v
```

### Code Style

- Python 3.12+
- Type hints required
- Follow PEP 8
- Immutable data structures preferred

---

## Security

- **Docker Socket**: Mount as read-only (`:ro`)
- **Secrets**: Use environment variables, never commit
- **Rate Limiting**: Built-in notification rate limiting
- **Input Validation**: All external inputs validated

---

## License

MIT License

---

*本项目遵循 Institutional Engineering (制度工程学) 哲学，将政治/组织机构视为可通过工程手段调试与优化的复杂软件系统。*
