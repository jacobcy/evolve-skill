# OpenClaw Integration Guide

本指南说明如何将 evolve-skill 与 OpenClaw Agent 集成使用。

## 架构概述

```
┌─────────────────────────────────────────────────────────────────┐
│                         阿里云服务器                             │
├─────────────────────────────────────────────────────────────────┤
│                                                                  │
│  ┌──────────────────┐           ┌──────────────────┐            │
│  │   openclaw-      │           │   evolve-skill   │            │
│  │   gateway        │  Docker   │                  │            │
│  │   Container      │   Network │   Container      │            │
│  │                  │◀─────────▶│                  │            │
│  │  - Agent 运行    │           │  - 健康监控       │            │
│  │  - 任务执行     │           │  - 经济系统       │            │
│  │  - Skills       │           │  - 进化触发       │            │
│  │                  │           │  - Dashboard     │            │
│  └────────┬─────────┘           └────────┬─────────┘            │
│           │                               │                      │
│           │                               │                      │
│           │        ┌──────────────┐       │                      │
│           └───────▶│  Dashboard   │◀──────┘                      │
│                    │  :8000       │                               │
│                    └──────────────┘                               │
└─────────────────────────────────────────────────────────────────┘
```

## 前置要求

1. Docker 已安装并运行
2. OpenClaw 容器已部署
3. evolve-skill 镜像已构建
4. 阿里云服务器（或任何运行 Docker 的服务器）

## 部署步骤

### 1. 构建 evolve-skill 镜像（本地构建，传输到服务器）

由于阿里云服务器网络问题，建议本地构建后传输：

```bash
# 本地构建（Mac 需要指定平台）
docker build --platform linux/amd64 -t evolve-skill:latest .

# 保存为文件
docker save evolve-skill:latest | gzip > evolve-skill.tar.gz

# 传输到服务器
scp evolve-skill.tar.gz user@aliyun:~/

# 在服务器上加载
ssh user@aliyun "docker load -i ~/evolve-skill.tar.gz"
```

### 2. 创建 Docker 网络

```bash
# 在服务器上创建共享网络
docker network create openclaw-network
```

### 3. 启动 evolve-skill 容器

```bash
docker run -d \
  --name evolve-skill \
  --restart unless-stopped \
  --network openclaw-network \
  -v /var/run/docker.sock:/var/run/docker.sock:ro \
  -v evolve_data:/app/shared \
  -p 8000:8000 \
  -e TARGET_CONTAINER=openclaw-gateway \
  -e INITIAL_GRANT=100 \
  -e SURVIVAL_COST_PER_HOUR=0.5 \
  -e EVOLUTION_DAYS=7 \
  -e NOTIFICATIONS_ENABLED=false \
  evolve-skill:latest
```

### 4. 将 OpenClaw 连接到同一网络

```bash
# 连接 OpenClaw 容器到共享网络
docker network connect openclaw-network openclaw-gateway
```

### 5. 部署 OpenClaw Skill

复制 skill 到 OpenClaw 容器：

```bash
# 复制 skill 目录到服务器
scp -r ./skills/evolve-skill user@aliyun:/tmp/

# 复制到 OpenClaw 容器
docker cp /tmp/evolve-skill openclaw-gateway:/usr/local/lib/node_modules/openclaw/skills/

# 重启 OpenClaw 使 skill 生效
docker restart openclaw-gateway
```

### 6. 验证部署

```bash
# 检查容器状态
docker ps --filter "name=evolve-skill"

# 查看日志
docker logs evolve-skill --tail 50

# 测试 API（从 OpenClaw 容器内）
docker exec openclaw-gateway curl -s http://evolve-skill:8000/api/status
```

## 环境变量配置

| 变量 | 默认值 | 说明 |
|------|--------|------|
| `TARGET_CONTAINER` | `openclaw-gateway` | 要监控的 OpenClaw 容器名称 |
| `INITIAL_GRANT` | `100` | 初始代币赠款 |
| `SURVIVAL_COST_PER_HOUR` | `0.5` | 每小时生存成本 |
| `EVOLUTION_DAYS` | `7` | 时间触发进化的天数 |
| `EVOLUTION_ERROR_THRESHOLD` | `10` | 错误触发进化的阈值 |
| `NOTIFICATIONS_ENABLED` | `false` | 是否启用通知 |
| `WEBHOOK_URL` | - | Webhook 通知 URL |
| `WEBHOOK_SECRET` | - | Webhook 授权密钥 |
| `TELEGRAM_BOT_TOKEN` | - | Telegram Bot Token |
| `TELEGRAM_CHAT_ID` | - | Telegram Chat ID |

## OpenClaw Skill 配置

evolve-skill 作为 OpenClaw Skill 部署，Agent 通过 curl 调用 API。

### API 端点

| 端点 | 方法 | 说明 |
|------|------|------|
| `/api/status` | GET | 获取当前状态 |
| `/api/health` | GET | 获取健康详情 |
| `/api/assets` | GET | 获取资产信息 |
| `/api/assets/transactions` | GET | 获取交易历史 |
| `/api/ancestry` | GET | 获取代际历史 |
| `/api/activity-log` | GET | 获取活动日志 |

### 使用方式

OpenClaw Agent 加载 skill 后，当用户询问时，会自动使用 curl 调用 API：

```bash
curl -s http://evolve-skill:8000/api/status
```

### Skill 文件结构

```
skills/evolve-skill/
└── SKILL.md
```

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

# 测试 API（从服务器本地）
curl http://localhost:8000/api/status

# 测试 API（从 OpenClaw 容器内）
docker exec openclaw-gateway curl -s http://evolve-skill:8000/api/status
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
# 确认网络连接
docker network inspect openclaw-network

# 确认容器在同一网络
docker inspect evolve-skill --format '{{range .NetworkSettings.Networks}}{{.IPAddress}}{{end}}'
docker inspect openclaw-gateway --format '{{range .NetworkSettings.Networks}}{{.IPAddress}}{{end}}'
```

### OpenClaw 无法访问 evolve-skill API

```bash
# 从 OpenClaw 容器测试
docker exec openclaw-gateway curl -s http://evolve-skill:8000/api/status

# 如果失败，检查 DNS
docker exec openclaw-gateway nslookup evolve-skill
```

### Dashboard 无法访问

```bash
# 检查端口映射
docker port evolve-skill

# 检查防火墙
ssh user@aliyun "sudo netstat -tlnp | grep 8000"
```

### Skill 未生效

```bash
# 确认 skill 已部署
docker exec openclaw-gateway ls -la /usr/local/lib/node_modules/openclaw/skills/ | grep evolve

# 重启 OpenClaw
docker restart openclaw-gateway
```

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
- [openclaw-integration.md](./openclaw-integration.md) - OpenClaw 集成详解
