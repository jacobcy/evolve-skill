# OpenClaw Integration Guide

本指南说明如何将 evolve-skill 与 OpenClaw Agent 集成使用。

## 架构概述

```
┌─────────────────────────────────────────────────────────────────┐
│                         Mac mini / Server                        │
├─────────────────────────────────────────────────────────────────┤
│                                                                  │
│  ┌──────────────────┐           ┌──────────────────┐            │
│  │   OpenClaw       │           │   evolve-skill   │            │
│  │   Container      │           │   Container      │            │
│  │                  │  Docker   │                  │            │
│  │  - Agent 运行    │◀───────▶│  - 健康监控       │            │
│  │  - 任务执行      │  Socket  │  - 经济系统       │            │
│  │  - MCP Client    │           │  - 进化触发       │            │
│  │                  │           │  - Dashboard      │            │
│  └──────────────────┘           └────────┬─────────┘            │
│                                          │                       │
│                                          ▼                       │
│                                  ┌──────────────┐               │
│                                  │  Dashboard   │               │
│                                  │  :8000       │               │
│                                  └──────────────┘               │
└─────────────────────────────────────────────────────────────────┘
```

## 前置要求

1. Docker 已安装并运行
2. OpenClaw 容器已部署
3. evolve-skill 镜像已构建

## 部署步骤

### 1. 构建 evolve-skill 镜像

```bash
cd /path/to/evolve-skill
docker build -t evolve-skill:latest .
```

### 2. 启动 evolve-skill 容器

**基础部署（无通知）：**

```bash
docker run -d \
  --name evolve-skill \
  --restart unless-stopped \
  -v /var/run/docker.sock:/var/run/docker.sock:ro \
  -v evolve_data:/app/shared \
  -p 8000:8000 \
  -e TARGET_CONTAINER=openclaw \
  evolve-skill:latest
```

**完整部署（带 Telegram 通知）：**

```bash
docker run -d \
  --name evolve-skill \
  --restart unless-stopped \
  -v /var/run/docker.sock:/var/run/docker.sock:ro \
  -v evolve_data:/app/shared \
  -p 8000:8000 \
  -e TARGET_CONTAINER=openclaw \
  -e NOTIFICATIONS_ENABLED=true \
  -e TELEGRAM_BOT_TOKEN=123456789:ABCdefGHIjklMNOpqrsTUVwxyz \
  -e TELEGRAM_CHAT_ID=123456789 \
  evolve-skill:latest
```

### 3. 验证部署

```bash
# 检查容器状态
docker ps --filter "name=evolve-skill"

# 查看日志
docker logs evolve-skill --tail 50

# 测试 API
curl http://localhost:8000/api/status
```

## 环境变量配置

| 变量 | 默认值 | 说明 |
|------|--------|------|
| `TARGET_CONTAINER` | `openclaw` | 要监控的 OpenClaw 容器名称 |
| `INITIAL_GRANT` | `100` | 初始代币赠款 |
| `SURVIVAL_COST_PER_HOUR` | `0.5` | 每小时生存成本 |
| `EVOLUTION_DAYS` | `7` | 时间触发进化的天数 |
| `EVOLUTION_ERROR_THRESHOLD` | `10` | 错误触发进化的阈值 |
| `NOTIFICATIONS_ENABLED` | `false` | 是否启用通知 |
| `WEBHOOK_URL` | - | Webhook 通知 URL |
| `WEBHOOK_SECRET` | - | Webhook 授权密钥 |
| `TELEGRAM_BOT_TOKEN` | - | Telegram Bot Token |
| `TELEGRAM_CHAT_ID` | - | Telegram Chat ID |

## 通知配置

### Telegram 设置（推荐）

1. **创建 Bot**
   - 在 Telegram 中搜索 `@BotFather`
   - 发送 `/newbot` 创建新 Bot
   - 记录返回的 Token

2. **获取 Chat ID**
   - 向你的 Bot 发送一条消息
   - 访问：`https://api.telegram.org/bot<YOUR_TOKEN>/getUpdates`
   - 在返回的 JSON 中找到 `chat.id`

3. **配置环境变量**
   ```bash
   TELEGRAM_BOT_TOKEN=123456789:ABCdefGHIjklMNOpqrsTUVwxyz
   TELEGRAM_CHAT_ID=123456789
   ```

### Webhook 设置

```bash
WEBHOOK_URL=https://your-server.com/webhook
WEBHOOK_SECRET=your-secret-key
```

Webhook 接收的 JSON 格式：
```json
{
  "event_type": "health_stuck",
  "severity": "critical",
  "title": "Agent Stuck",
  "message": "Agent has been idle for 24.5 hours",
  "data": {"idle_hours": 24.5},
  "timestamp": "2024-01-15T10:30:00Z"
}
```

---

## OpenClaw MCP Server 配置

evolve-skill 提供了一个 MCP Server，允许 OpenClaw Agent 与数字生命系统交互。

### MCP Server 端点

evolve-skill 的 MCP Server 通过 Dashboard 的 API 暴露：

| 端点 | 方法 | 说明 |
|------|------|------|
| `/api/status` | GET | 获取当前状态 |
| `/api/health` | GET | 获取健康详情 |
| `/api/assets` | GET | 获取资产信息 |
| `/api/assets/transactions` | GET | 获取交易历史 |
| `/api/ancestry` | GET | 获取代际历史 |
| `/api/activity-log` | GET | 获取活动日志 |

### 在 OpenClaw 中配置

#### 方法 1: 使用 HTTP MCP Server

在 OpenClaw 的 MCP 配置文件中添加：

```json
{
  "mcpServers": {
    "evolve-skill": {
      "type": "http",
      "url": "http://evolve-skill:8000",
      "description": "Digital Life System MCP Server"
    }
  }
}
```

**注意**：需要确保 OpenClaw 和 evolve-skill 在同一个 Docker 网络中：

```bash
# 创建网络
docker network create openclaw-network

# 连接 OpenClaw 容器
docker network connect openclaw-network openclaw

# 连接 evolve-skill 容器
docker network connect openclaw-network evolve-skill
```

#### 方法 2: 使用自定义 MCP Server（高级）

创建一个 MCP Server 包装器，将 evolve-skill 的 API 转换为 MCP 协议：

**文件**: `mcp-evolve-skill.py`

```python
#!/usr/bin/env python3
"""
MCP Server for evolve-skill Digital Life System.
"""

import json
import httpx
from mcp.server import Server
from mcp.types import Tool, TextContent

server = Server("evolve-skill")

EVOLVE_SKILL_URL = "http://localhost:8000"

@server.list_tools()
async def list_tools():
    return [
        Tool(
            name="get_status",
            description="Get current digital life status including balance, health, and generation",
            inputSchema={"type": "object", "properties": {}}
        ),
        Tool(
            name="get_health",
            description="Get detailed health monitoring information",
            inputSchema={"type": "object", "properties": {}}
        ),
        Tool(
            name="get_assets",
            description="Get financial assets and transaction summary",
            inputSchema={"type": "object", "properties": {}}
        ),
        Tool(
            name="get_ancestry",
            description="Get generation history and evolution lineage",
            inputSchema={"type": "object", "properties": {}}
        ),
        Tool(
            name="log_activity",
            description="Log an activity to the health monitor",
            inputSchema={
                "type": "object",
                "properties": {
                    "activity_type": {
                        "type": "string",
                        "enum": ["exploration", "creation", "learning"],
                        "description": "Type of activity"
                    },
                    "description": {
                        "type": "string",
                        "description": "Description of the activity"
                    }
                },
                "required": ["activity_type", "description"]
            }
        ),
    ]

@server.call_tool()
async def call_tool(name: str, arguments: dict):
    async with httpx.AsyncClient() as client:
        if name == "get_status":
            resp = await client.get(f"{EVOLVE_SKILL_URL}/api/status")
            return [TextContent(type="text", text=json.dumps(resp.json(), indent=2))]

        elif name == "get_health":
            resp = await client.get(f"{EVOLVE_SKILL_URL}/api/health")
            return [TextContent(type="text", text=json.dumps(resp.json(), indent=2))]

        elif name == "get_assets":
            resp = await client.get(f"{EVOLVE_SKILL_URL}/api/assets")
            return [TextContent(type="text", text=json.dumps(resp.json(), indent=2))]

        elif name == "get_ancestry":
            resp = await client.get(f"{EVOLVE_SKILL_URL}/api/ancestry")
            return [TextContent(type="text", text=json.dumps(resp.json(), indent=2))]

        elif name == "log_activity":
            # This would require adding an API endpoint
            return [TextContent(type="text", text="Activity logging requires API implementation")]

    return [TextContent(type="text", text=f"Unknown tool: {name}")]

if __name__ == "__main__":
    server.run()
```

#### 方法 3: 直接 API 调用

OpenClaw Agent 可以通过 HTTP 直接调用 evolve-skill API：

```python
import httpx

# 获取状态
async with httpx.AsyncClient() as client:
    resp = await client.get("http://evolve-skill:8000/api/status")
    status = resp.json()
    print(f"Balance: {status['balance']}")
    print(f"Health: {status['health_score']}")
    print(f"Generation: {status['generation']}")
```

---

## 共享网络部署（推荐）

让 OpenClaw 和 evolve-skill 共享 Docker 网络：

### docker-compose.yml（联合部署）

```yaml
version: "3.8"

services:
  openclaw:
    image: openclaw:latest
    container_name: openclaw
    restart: unless-stopped
    volumes:
      - openclaw_data:/app/project
    networks:
      - openclaw-network

  evolve-skill:
    image: evolve-skill:latest
    container_name: evolve-skill
    restart: unless-stopped
    volumes:
      - /var/run/docker.sock:/var/run/docker.sock:ro
      - evolve_data:/app/shared
    environment:
      - TARGET_CONTAINER=openclaw
      - NOTIFICATIONS_ENABLED=${NOTIFICATIONS_ENABLED:-false}
      - TELEGRAM_BOT_TOKEN=${TELEGRAM_BOT_TOKEN:-}
      - TELEGRAM_CHAT_ID=${TELEGRAM_CHAT_ID:-}
    ports:
      - "8000:8000"
    networks:
      - openclaw-network
    depends_on:
      - openclaw

networks:
  openclaw-network:
    driver: bridge

volumes:
  openclaw_data:
  evolve_data:
```

### 启动联合部署

```bash
# 创建 .env 文件
cat > .env << EOF
NOTIFICATIONS_ENABLED=true
TELEGRAM_BOT_TOKEN=your_token
TELEGRAM_CHAT_ID=your_chat_id
EOF

# 启动
docker compose up -d
```

---

## 管理命令

```bash
# 查看容器状态
docker ps --filter "name=evolve-skill"

# 查看实时日志
docker logs evolve-skill -f

# 重启服务
docker restart evolve-skill

# 停止服务
docker stop evolve-skill

# 删除容器（保留数据）
docker rm -f evolve-skill

# 删除所有数据（重置）
docker volume rm evolve_data

# 进入容器调试
docker exec -it evolve-skill /bin/bash
```

---

## 故障排除

### 容器无法启动

```bash
# 查看详细日志
docker logs evolve-skill 2>&1

# 检查 Docker Socket 权限
docker exec evolve-skill ls -la /var/run/docker.sock
```

### 无法连接到 OpenClaw 容器

```bash
# 确认 OpenClaw 容器名称
docker ps --format "{{.Names}}"

# 更新 TARGET_CONTAINER
docker rm -f evolve-skill
docker run -d --name evolve-skill ... -e TARGET_CONTAINER=正确的容器名 ... evolve-skill:latest
```

### Dashboard 无法访问

```bash
# 检查端口映射
docker port evolve-skill

# 检查防火墙
# macOS
sudo lsof -i :8000

# Linux
sudo netstat -tlnp | grep 8000
```

### 通知不工作

1. 确认 `NOTIFICATIONS_ENABLED=true`
2. 检查 Telegram Token 和 Chat ID 是否正确
3. 查看日志中的错误信息

---

## 监控指标

evolve-skill 监控以下关键指标：

| 指标 | 触发条件 | 行为 |
|------|---------|------|
| 余额 < 10 | 低余额警告 | 发送 `balance_low` 通知 |
| 余额 < 1 | 严重低余额 | 发送 `balance_critical` 通知 |
| 空闲 > 6h | 健康下降 | 发送 `health_declining` 通知 |
| 空闲 > 24h | 卡住状态 | 发送 `health_stuck` 通知，可能触发进化 |
| 破产 > 24h | 经济崩溃 | 触发进化 |
| 运行 > 7天 | 时间到期 | 触发进化 |

---

## 更多资源

- [README.md](../README.md) - 项目概述
- [NOTIFICATIONS.md](./NOTIFICATIONS.md) - 通知系统详细文档
- [部署设计文档](./plans/2026-02-19-deployment-design.md) - 完整架构设计
