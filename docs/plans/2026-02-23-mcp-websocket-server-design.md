# MCP WebSocket 服务器与 OpenClaw Agent 自动对接设计

**日期**: 2026-02-23
**状态**: ✅ 已实现
**实现计划**: docs/plans/2026-02-23-mcp-websocket-server-implementation.md

---

## 背景与目标

### 背景
- `evolve-skill` 是 OpenClaw Agent 的自演化系统，运行在 Mac mini 上
- 需要通过 MCP (Model Context Protocol) 向云端 OpenClaw Agent 提供演化管理工具
- OpenClaw Agent 应该能够自主连接 MCP 服务器，无需人工干预

### 目标
1. 在 evolve-skill 中实现 MCP WebSocket 服务器
2. 通过 FRP 暴露 MCP 服务到公网
3. OpenClaw Agent 启动时自动连接 MCP 服务器
4. OpenClaw Agent 调用 MCP 工具管理演化

---

## 架构设计

```
┌─────────────────────────────────────────────────────────────┐
│                    OpenClaw Agent (云端)                   │
│                    - 自主运行 AI Agent                     │
│                    - 启动时读取环境变量 MCP_URL             │
│                    - 自动连接并注册工具                      │
└─────────────────────────────────────────────────────────────┘
                            │
                            │ WebSocket (wss://xxx.com:9001)
                            │ (通过 FRP 暴露)
┌─────────────────────────────────────────────────────────────┐
│              Mac mini: evolve-skill 容器                   │
│                                                             │
│  ┌──────────────────────────────────────────────────────┐  │
│  │         MCP WebSocket 服务器                          │  │
│  │         端口: 9001                                  │  │
│  │         协议: MCP JSON-RPC 2.0                       │  │
│  │         提供: tools, resources, prompts               │  │
│  └──────────────────────────────────────────────────────┘  │
│                                                             │
│  ┌──────────────────────────────────────────────────────┐  │
│  │         演化系统 (已实现)                            │  │
│  │         EconomyEngine, HealthMonitor, Dashboard...     │  │
│  └──────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────┘
```

---

## 模块设计

### 1. MCP WebSocket 服务器 (`core/mcp_server.py`)

#### 职责
- 实现 MCP 协议（JSON-RPC 2.0）
- 提供 WebSocket 接口
- 管理工具注册和调用
- 处理客户端连接

#### 核心组件

##### `MCPTool` 抽象基类
```python
class MCPTool(ABC):
    @abstractmethod
    def name(self) -> str: ...

    @abstractmethod
    def description(self) -> str: ...

    @abstractmethod
    def input_schema(self) -> Dict[str, Any]: ...

    @abstractmethod
    async def execute(self, **kwargs) -> Any: ...
```

##### `MCPServer` 类
```python
class MCPServer:
    - __init__(host, port)
    - register_tool(tool: MCPTool)
    - handle_client(websocket, path)  # WebSocket 处理
    - process_message(websocket, message)  # 消息路由
    - send_tools_list(websocket)  # 响应 tools/list
    - call_tool(websocket, params)  # 响应 tools/call
    - start()  # 启动服务器
```

#### 实现工具

##### `TriggerEvolutionTool`
- 调用演化系统触发进化
- 支持强制触发和自然触发

##### `GetHealthStatusTool`
- 获取当前健康状态
- 返回健康评分、余额、活动等

##### `GetAncestryTool`
- 获取代际历史
- 返回祖先列表

### 2. 启动脚本 (`scripts/start.sh`)

#### 修改内容
- 并行启动三个进程：
  1. Dashboard (端口 8000)
  2. MCP WebSocket Server (端口 9001)
  3. Main Loop (演化逻辑)
- 使用 `wait` 等待所有进程

### 3. Dockerfile 更新

#### 修改内容
- 添加 `websockets` 依赖
- 暴露端口 9001

### 4. FRP 配置

#### 新增配置
```ini
[evolve-skill-mcp]
type = tcp
local_ip = 127.0.0.1
local_port = 9001
remote_port = 9001
```

---

## MCP 协议实现

### 支持的方法

| 方法 | 参数 | 返回值 |
|------|------|--------|
| `initialize` | protocolVersion, capabilities, clientInfo | name, version, capabilities |
| `tools/list` | 无 | tools[] |
| `tools/call` | name, arguments | content[] |
| `resources/list` | 无 | resources[] |
| `resources/read` | uri | contents[] |

### JSON-RPC 消息格式

#### 初始化请求
```json
{
  "jsonrpc": "2.0",
  "id": 1,
  "method": "initialize",
  "params": {
    "protocolVersion": "2024-11-05",
    "capabilities": {},
    "clientInfo": {
      "name": "openclaw-agent",
      "version": "1.0.0"
    }
  }
}
```

#### 工具列表响应
```json
{
  "jsonrpc": "2.0",
  "id": 2,
  "result": {
    "tools": [
      {
        "name": "trigger_evolution",
        "description": "Trigger OpenClaw evolution",
        "inputSchema": {...}
      }
    ]
  }
}
```

#### 工具调用请求
```json
{
  "jsonrpc": "2.0",
  "id": 3,
  "method": "tools/call",
  "params": {
    "name": "trigger_evolution",
    "arguments": {"force": true}
  }
}
```

---

## OpenClaw Agent 端实现

### 连接方式

```python
import os
import websockets

MCP_URL = os.getenv("OPENCLAW_MCP_URL")  # wss://xxx.com:9001

async def connect_to_mcp():
    async with websockets.connect(MCP_URL) as ws:
        # 初始化 → 获取工具 → 注册工具
        ...
```

### 环境变量配置

```bash
OPENCLAW_MCP_URL=wss://your-domain.com:9001
```

---

## 依赖管理

### Python 依赖

| 包名 | 版本 | 用途 |
|------|------|------|
| `websockets` | >=12.0 | WebSocket 支持 |
| `fastapi` | >=0.100.0 | API (已有) |
| `uvicorn` | >=0.23.0 | ASGI 服务器 (已有) |

### 安装命令

```bash
pip install websockets>=12.0
# 或在 Dockerfile 中添加
RUN pip install websockets>=12.0
```

---

## 部署流程

### 1. 开发阶段
```bash
# 在 wt-claude-refactor 中实现 MCP 服务器
# 测试本地连接
```

### 2. 构建镜像
```bash
docker build -t evolve-skill:latest .
```

### 3. 更新容器
```bash
docker stop evolve-skill
docker rm evolve-skill
docker run -d --name evolve-skill evolve-skill:latest
```

### 4. 配置 FRP
```bash
# 在 Mac mini 上的 frpc.ini 添加 MCP 端口配置
frpc reload
```

### 5. 配置 OpenClaw Agent
```bash
# 设置环境变量
export OPENCLAW_MCP_URL=wss://your-domain.com:9001

# OpenClaw Agent 会自动连接
```

---

## 错误处理

| 错误场景 | 处理方式 |
|---------|---------|
| WebSocket 连接失败 | 重试 3 次，记录错误 |
| 工具调用失败 | 返回错误信息，保持连接 |
| 客户端断开 | 清理连接记录 |
| 参数校验失败 | 返回 InvalidParams 错误 |

---

## 安全考虑

- 无需认证（内部网络使用）
- 通过 FRP 暴露时可配置访问控制
- 敏感操作（如强制演化）可添加额外校验

---

## 测试计划

### 单元测试
- MCP 工具执行
- JSON-RPC 消息解析
- 参数校验

### 集成测试
- WebSocket 连接建立
- 工具列表获取
- 工具调用和响应

### 端到端测试
- OpenClaw Agent 连接到 MCP
- 调用演化工具
- 验证演化触发

---

## 待确认问题

1. FRP 公网地址是什么？
2. OpenClaw Agent 是否需要安装 `websockets` 依赖？
3. 是否需要添加认证机制？
4. MCP 工具列表是否满足需求？
